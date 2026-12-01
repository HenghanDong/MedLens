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


async def recognize(data: bytes) -> OCRDocument:
    if not _OCR_SLOTS.acquire(blocking=False):
        raise ValueError('Local OCR is busy. Retry after the current image finishes.')
    try:
        return await _recognize(data)
    finally:
        _OCR_SLOTS.release()


async def _recognize(data: bytes) -> OCRDocument:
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
    process = await asyncio.create_subprocess_exec(binary, 'stdin', 'stdout', '-l', 'eng', '--psm', '6', 'tsv', stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL, env={**{key:os.environ[key] for key in ['PATH','LANG','LC_ALL','TESSDATA_PREFIX'] if key in os.environ}, 'OMP_THREAD_LIMIT':'1','OMP_NUM_THREADS':'1'})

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


def medication_rows(document: OCRDocument):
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
