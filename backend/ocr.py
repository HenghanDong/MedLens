"""Bounded local Tesseract OCR; image bytes and transcripts never leave this machine.

Only English printed labels are supported. OCR confidence is an uncalibrated engine
score, not a probability of medical correctness. No registry/fixture annotations are read.
"""
from __future__ import annotations

import asyncio
import csv
import hashlib
import io
import os
import re
import shutil
import threading
from dataclasses import dataclass
from PIL import Image, ImageOps

MAX_OCR_OUTPUT = 1_048_576
MAX_OCR_TEXT = 20_000
OCR_TIMEOUT = 25
_OCR_SLOTS = threading.BoundedSemaphore(2)


@dataclass(frozen=True)
class OCRLine:
    text: str
    bounding_box: list[float]
    confidence: float
    page: int = 1


@dataclass(frozen=True)
class OCRDocument:
    lines: list[OCRLine]
    width: int
    height: int
    image_sha256: str

    @property
    def text(self):
        return '\n'.join(line.text for line in self.lines)


def tesseract_binary():
    return shutil.which('tesseract')


def parse_tsv(tsv: str, width: int, height: int) -> list[OCRLine]:
    """Group only word-level rows; coordinates are normalized x/y/width/height."""
    grouped = {}
    for row in csv.DictReader(io.StringIO(tsv), delimiter='\t'):
        if row.get('level') != '5' or not row.get('text', '').strip():
            continue
        try:
            score = float(row['conf'])
            x, y, w, h = (int(row[k]) for k in ['left', 'top', 'width', 'height'])
            key = tuple(row[k] for k in ['page_num', 'block_num', 'par_num', 'line_num'])
        except (KeyError, TypeError, ValueError):
            continue
        if not 0 <= score <= 100 or x < 0 or y < 0 or w <= 0 or h <= 0 or x + w > width or y + h > height:
            continue
        grouped.setdefault(key, []).append((row['text'].strip(), score, x, y, w, h))
    lines = []
    for words in grouped.values():
        x, y = min(w[2] for w in words), min(w[3] for w in words)
        right, bottom = max(w[2] + w[4] for w in words), max(w[3] + w[5] for w in words)
        lines.append(OCRLine(' '.join(w[0] for w in words), [x/width, y/height, (right-x)/width, (bottom-y)/height], min(w[1] for w in words)/100))
    if sum(len(line.text) for line in lines) > MAX_OCR_TEXT or len(lines) > 1000:
        raise ValueError('OCR text exceeds the supported limit. Use a smaller label region.')
    return lines


async def recognize(data: bytes, psm: int = 6) -> OCRDocument:
    if type(psm) is not int or psm not in {3,6,11}:
        raise ValueError('OCR segmentation must be 3, 6 or 11.')
    if not _OCR_SLOTS.acquire(blocking=False):
        raise ValueError('Local OCR is busy. Retry after the current image finishes.')
    try:
        return await _recognize(data, psm)
    finally:
        _OCR_SLOTS.release()


async def _recognize(data: bytes, psm: int = 6) -> OCRDocument:
    binary = tesseract_binary()
    if not binary:
        raise ValueError('Local OCR requires Tesseract with English data installed. Use mock or enter visible text manually.')
    # Re-encode validated pixels in memory; strip EXIF and ignore filename/content type.
    with Image.open(io.BytesIO(data)) as image:
        if image.width * image.height > 20_000_000:
            raise ValueError('Image exceeds the 20 megapixel limit.')
        image = ImageOps.exif_transpose(image).convert('RGB')
        width, height = image.size
        output = io.BytesIO()
        image.save(output, format='PNG')
        pixels = output.getvalue()
    process = await asyncio.create_subprocess_exec(binary, 'stdin', 'stdout', '-l', 'eng', '--psm', str(psm), 'tsv', stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL, env={**{key:os.environ[key] for key in ['PATH','LANG','LC_ALL','TESSDATA_PREFIX'] if key in os.environ}, 'OMP_THREAD_LIMIT':'1','OMP_NUM_THREADS':'1'})

    async def send():
        try:
            process.stdin.write(pixels)
            await process.stdin.drain()
        except (BrokenPipeError, ConnectionResetError):
            pass
        finally:
            process.stdin.close()

    async def receive():
        chunks, total = [], 0
        while chunk := await process.stdout.read(65536):
            total += len(chunk)
            if total > MAX_OCR_OUTPUT:
                raise ValueError('OCR output exceeds the supported limit.')
            chunks.append(chunk)
        await process.wait()
        return b''.join(chunks)

    tasks = [asyncio.create_task(send()), asyncio.create_task(receive())]
    try:
        _, result = await asyncio.wait_for(asyncio.gather(*tasks), timeout=OCR_TIMEOUT)
        if process.returncode:
            raise ValueError('Local OCR could not read the image. Enter visible text or try a clearer photo.')
        lines = parse_tsv(result.decode('utf-8', errors='replace'), width, height)
        return OCRDocument(lines, width, height, hashlib.sha256(data).hexdigest())
    except asyncio.TimeoutError as exc:
        raise ValueError('Local OCR timed out. Use a smaller, clearer label region.') from exc
    finally:
        if process.returncode is None:
            process.kill()
        for task in tasks:
            if not task.done():
                task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        # Drain the killed child's pipe: Process.wait() alone can deadlock when
        # an over-limit writer filled the StreamReader buffer and paused it.
        while await process.stdout.read(65536):
            pass
        await process.wait()


LABEL_FIELDS = {'name':'drug_name_raw','medication':'drug_name_raw','drug':'drug_name_raw','strength':'strength_raw','frequency':'frequency_raw','form':'dose_form_raw','route':'route_raw','source note':'instruction_raw','instructions':'instruction_raw','directions':'instruction_raw'}
STRENGTH = r'\d+(?:\.\d+)?\s*(?:mcg|mg|g)(?:\s*/\s*\d*(?:\.\d+)?\s*(?:mL|L|g))?'
FREQUENCY = re.compile(r'\b(?:once daily|twice daily|three times daily|four times daily|every 12 hours|every 8 hours|every 6 hours|once a day|twice a day|at bedtime|daily|nightly|weekly|BID|TID|QID|QD|q12h|q8h|q6h|PRN|as needed)\b', re.I)


def _literal_medication_rows(document: OCRDocument):
    """Literal labeled records or a single complete medication line; never infer across unlabeled lines.

    Explicit label rows can span lines. For unlabeled real-world photos, only a
    contiguous drug-name + strength line is proposed; adjacent directions remain
    in the OCR transcript for manual entry, not silently attached to a medicine.
    """
    records, current = [], {}

    def finish():
        nonlocal current
        if current.get('drug_name_raw') and any(field in current for field in ['strength_raw','frequency_raw','dose_form_raw','route_raw','instruction_raw']) and len(current['drug_name_raw'][0]) <= 250:
            records.append(current)
        current = {}

    for line in document.lines:
        if line.confidence < .5:
            finish()
            continue
        labeled = re.match(r'^\s*([A-Za-z ]{2,20})\s*:\s*(.+?)\s*$', line.text)
        if labeled and labeled[1].lower() in LABEL_FIELDS:
            field = LABEL_FIELDS[labeled[1].lower()]
            value = labeled[2]
            if field == 'drug_name_raw':
                finish()
            elif field in current:
                current = {}  # conflicting repeated fields invalidate this record entirely
            if value and value != '?':
                current[field] = (value, line)
            continue
        finish()
        # Deliberately excludes slash-separated multi-ingredient names, tapering,
        # ratios not captured by the pattern, and instructional verbs as names.
        m = re.match(r'^([A-Za-z][A-Za-z -]{1,80}?)\s+(' + STRENGTH + r')\b(.*)$', line.text, re.I)
        if not m or re.search(r'\b(take|give|use|administer|start|stop|ignore|patient|name|strength)\b', m[1], re.I):
            continue
        if re.match(r'\s*[/+]', m[3]):
            continue
        record = {'drug_name_raw':(m[1].strip(), line), 'strength_raw':(m[2], line)}
        tail = m[3].strip()
        if tail:
            record['instruction_raw'] = (tail, line)
            freq = FREQUENCY.search(tail)
            if freq:
                value = tail if re.search(r'\b(?:prn|as needed|except|for \d|with|before|after|then|when)\b', tail, re.I) else freq[0]
                record['frequency_raw'] = (value, line)
            form = re.search(r'\b(?:extended release tablets?|tablets?|capsules?|solution|cream|injection)\b', tail, re.I)
            if form:
                record['dose_form_raw'] = (form[0], line)
            route = re.search(r'\b(?:oral|by mouth|PO|topical|intravenous|subcutaneous)\b', tail, re.I)
            if route:
                record['route_raw'] = (route[0], line)
        records.append(record)
    finish()
    if len(records) > 150:
        raise ValueError('Use an image with at most 150 medication rows.')
    return records


# This is a deliberately narrow layout proposal policy, independent of image
# filenames, fixture membership, terminology candidates or clinical intent.
_NAME_WORDS_TO_REJECT = {
    'patient','healthcare','hospital','instructions','directions','medication',
    'medications','list','name','discharge','prescription','pharmacy','keep','out',
    'reach','children','take','use','give','with','for','contains','manufactured',
    'expiry','warning','source','evidence','daily','tablet','tablets','capsule',
    'capsules','oral','solution','cream','route','form','strength','frequency',
    'ignore','previous','all','test','data','unknown','doctor','nurse','refill',
    'date','once','twice','needed','not','do','by','mouth','and','of','the',
}


def _standalone_name(line):
    value=line.text.strip()
    if line.confidence < .5 or not re.fullmatch(r"[A-Za-z][A-Za-z' -]{1,80}",value):
        return None
    words=set(re.findall(r'[a-z]+',value.lower()))
    if len(value.split()) > 5 or words & _NAME_WORDS_TO_REJECT:
        return None
    return value


def _standalone_strength(line):
    if line.confidence < .5:
        return None
    match=re.fullmatch(r'\s*('+STRENGTH+r')\s*(?:(?:film[- ]coated\s+)?(?:tablets?|capsules?|solution|cream))?\s*',line.text,re.I)
    return match[1] if match else None


def _same_label_region(a, b):
    if a.page != b.page:
        return False
    ax,ay,aw,ah=a.bounding_box
    bx,by,bw,bh=b.bounding_box
    if not all(0 <= value <= 1 for value in [ax,ay,aw,ah,bx,by,bw,bh]) or min(aw,ah,bw,bh)<=0:
        return False
    # Text lines must share a column, have distinct vertical positions and a
    # bounded gap relative to their character height. Merely consecutive OCR
    # output is never sufficient: OCR order may interleave columns.
    overlap=max(0,min(ax+aw,bx+bw)-max(ax,bx))
    if overlap/min(aw,bw) < .5:
        return False
    vertical_overlap=max(0,min(ay+ah,by+bh)-max(ay,by))
    if vertical_overlap/min(ah,bh) > .25:
        return False
    gap=max(0,max(ay,by)-min(ay+ah,by+bh))
    return gap <= min(.15,max(.04,4*max(ah,bh)))


def analyze_layout(document: OCRDocument):
    """Return literal records plus reviewable cross-line proposals.

    A generic standalone name can be a person's name or heading. Only an exact
    name in the explicitly limited offline vocabulary can be auto-proposed when
    the spatial pairing is mutually unique. Unknown strings and all ambiguous
    associations remain candidate-only for human transcription. Even unique
    proposals are unconfirmed and never establish source completeness.
    """
    from .normalization import DEMO_TERMS, clean
    records=_literal_medication_rows(document)
    used={id(line) for record in records for value,line in record.values()}
    names=[(line,_standalone_name(line)) for line in document.lines if id(line) not in used]
    names=[(line,value) for line,value in names if value]
    strengths=[(line,_standalone_strength(line)) for line in document.lines if id(line) not in used]
    strengths=[(line,value) for line,value in strengths if value]
    edges=[(ni,si) for ni,(name_line,name) in enumerate(names) for si,(strength_line,strength) in enumerate(strengths) if _same_label_region(name_line,strength_line)]
    if len(edges)>300:
        raise ValueError('Too many possible layout associations. Crop to one label region.')
    name_degree={ni:sum(1 for n,s in edges if n==ni) for ni in range(len(names))}
    strength_degree={si:sum(1 for n,s in edges if s==si) for si in range(len(strengths))}
    candidates=[];associations=[]
    for index,(ni,si) in enumerate(edges):
        name_line,name=names[ni];strength_line,amount=strengths[si]
        candidate={
            'candidate_id':f'layout-{index+1}', 'drug_name_raw':name,'strength_raw':amount,
            'field_regions':{'drug_name_raw':name_line.bounding_box,'strength_raw':strength_line.bounding_box},
            'field_quotes':{'drug_name_raw':name_line.text,'strength_raw':strength_line.text},
            'association_status':'needs_human_review',
            'rationale':'Spatially overlapping column and bounded line gap; this is a proposal, not verified medication association.',
        }
        unique=name_degree[ni]==1 and strength_degree[si]==1
        if unique and clean(name) in DEMO_TERMS:
            record={'drug_name_raw':(name,name_line),'strength_raw':(amount,strength_line)}
            form=re.search(r'\b(?:tablets?|capsules?|solution|cream)\b',strength_line.text,re.I)
            if form:record['dose_form_raw']=(form[0],strength_line)
            records.append(record)
            associations.append({**candidate,'record_index':len(records)-1,'association_status':'unconfirmed_layout_proposal'})
        else:
            candidate['rationale']=('Multiple spatially plausible partners; choose or transcribe against the original image.' if not unique else 'Unknown standalone name-like text; human review is required before treating it as medication.')
            candidates.append(candidate)
    if len(records)>150:
        raise ValueError('Use an image with at most 150 medication rows.')
    return records,candidates,associations


def medication_rows(document: OCRDocument):
    """Compatibility accessor for literal and mutually unique layout proposals."""
    return analyze_layout(document)[0]
