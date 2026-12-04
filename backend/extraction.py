import io
import re
import asyncio
import json
import subprocess
import sys
import hashlib
from pathlib import Path
from uuid import uuid4
from PIL import Image, ImageOps, ImageFilter, ImageStat, UnidentifiedImageError
from .models import SourceDocument, MedicationObservation, Evidence, ImageProcessingOptions
from .extractors import get_extractor, OpenAIMedicationExtractor
from .regimen import instruction_fragments
from .provenance import seal_source

MAX_BYTES=8*1024*1024
MAX_PIXELS=20_000_000
Image.MAX_IMAGE_PIXELS=MAX_PIXELS
FIELDS=['drug_name_raw','strength_raw','dose_form_raw','route_raw','instruction_raw','frequency_raw','dose_raw','duration_raw','regimen_raw']

FREQ_PATTERN=r'\b(?:once daily|twice daily|three times daily|four times daily|once a day|twice a day|every 12 hours|every 8 hours|every 6 hours|as needed|at bedtime|daily|nightly|weekly|BID|TID|QID|QD|q12h|q8h|q6h|PRN)\b'

def read_pdf(data):
    try:
        child=subprocess.run([sys.executable,'-m','backend.pdf_worker'],input=data,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=10,cwd=Path(__file__).resolve().parent.parent,check=False)
        payload=json.loads(child.stdout[:200000])
    except (subprocess.TimeoutExpired,ValueError,OSError):
        raise ValueError('PDF parsing exceeded safe limits. Enter visible text or upload a clear page image.') from None
    if child.returncode or 'error' in payload:raise ValueError('The PDF could not be safely read within the document limits.')
    return payload['pages']

def text_observations(source):
    rows=[]; nonempty=0; parsed=0
    for line in source.text.splitlines():
        line=line.strip()
        if not line:continue
        nonempty+=1
        # Explicit structured input: name | strength | frequency | form | route.
        parts=[p.strip() for p in line.split('|')]
        if len(parts)>=2:
            if len(parts)>9: continue
            values=dict(zip(['drug_name_raw','strength_raw','frequency_raw','dose_form_raw','route_raw','dose_raw','duration_raw','regimen_raw','instruction_raw'],parts))
        else:
            # Conservative line parser, never a general-purpose document interpreter.
            m=re.match(r'^([A-Za-z][A-Za-z -]{1,80}?)\s+(\d+(?:\.\d+)?\s*(?:mcg|mg|g))\b(.*)$',line,re.I)
            if not m: continue
            name,amount,tail=m.groups()
            # Preserve a concentration denominator; strength normalization will abstain.
            concentration=re.match(r'^\s*(/\s*\d*(?:\.\d+)?\s*(?:mL|ml|L|l|g)\b)',tail)
            if concentration:
                amount += concentration[0]
                tail=tail[concentration.end():]
            freq=re.search(FREQ_PATTERN,tail,re.I)
            form=re.search(r'\b(tablets?|capsules?|solution|cream|injection)\b',tail,re.I)
            route=re.search(r'\b(oral|by mouth|PO|topical|intravenous|subcutaneous)\b',tail,re.I)
            frequency_text=freq[0] if freq else None
            if freq and re.search(r'\b(?:prn|as needed|except|for \d|with|before|after|then|when)\b',tail,re.I):
                frequency_text=tail.strip()
            values={'drug_name_raw':name.strip(),'strength_raw':amount,'frequency_raw':frequency_text,'dose_form_raw':form[0] if form else None,'route_raw':route[0] if route else None,'instruction_raw':tail.strip() or None}
            values.update(instruction_fragments(tail))
        values={k:v if v and v!='?' else None for k,v in values.items()}
        if not values.get('drug_name_raw'): continue
        parsed+=1
        ev=[Evidence(source_id=source.source_id,field=k,original_text=line,confidence=1) for k,v in values.items() if v]
        rows.append(MedicationObservation(source_id=source.source_id,evidence=ev,**values))
    source.metadata['source_coverage']='complete' if parsed and parsed==nonempty else 'incomplete'
    source.metadata['unparsed_line_count']=nonempty-parsed
    return rows

async def extract(source:SourceDocument,data:bytes|None=None,filename:str|None=None,provider_name:str|None=None,image_options:ImageProcessingOptions|None=None):
    issues=[];rows=[];mode='manual';quality='PASS'
    if image_options and not data:raise ValueError('Image options require an image upload.')
    if data:
        source.metadata['evidence_origin']='uploaded_document_or_image'
        source.metadata['source_coverage']='incomplete'
        if len(data)>MAX_BYTES: raise ValueError('Upload exceeds the 8 MB limit.')
        suffix=Path(filename or '').suffix.lower()
        if suffix and suffix not in {'.txt','.pdf','.png','.jpg','.jpeg','.webp'}:
            raise ValueError('Only PNG, JPEG, WEBP, PDF and UTF-8 text files are supported.')
        if filename and filename.lower().endswith('.txt'):
            if image_options:raise ValueError('Image options require an image upload, not a text file.')
            try: source.text=data.decode('utf-8-sig')
            except UnicodeDecodeError: raise ValueError('Text files must use UTF-8 encoding.')
            if any(ord(c)<32 and c not in '\n\r\t' for c in source.text):raise ValueError('Text files must contain readable text, not binary data.')
            if len(source.text)>20000: raise ValueError('Document text exceeds the supported limit.')
            mode='text_file'
            source.metadata['evidence_origin']='uploaded_text'
        elif data.startswith(b'%PDF'):
            if image_options:raise ValueError('Image regions apply only to image uploads, not PDFs.')
            pages=await asyncio.to_thread(read_pdf,data)
            source.text='\n'.join(pages)
            source.metadata['pdf_pages']=pages
            if len(source.text)>20000: raise ValueError('Document text exceeds the supported limit.')
            mode='pdf_text'
            if not source.text.strip(): quality='NEEDS_REVIEW';issues.append('This scanned PDF has no readable text layer. Upload a clear page photo or enter the visible text.')
        else:
            provider=get_extractor(provider_name) if provider_name is not None else get_extractor()
            source.metadata.update({'provider':getattr(provider,'provider_name','unknown'),'extractor_provider':getattr(provider,'provider_name','unknown'),'extraction_kind':'quality_gate','mock':getattr(provider,'provider_name','unknown')=='mock'})
            mode=getattr(provider,'provider_name','unknown')+'_quality_gate'
            try:
                im=Image.open(io.BytesIO(data))
                if im.format not in {'PNG','JPEG','WEBP'}:raise ValueError('Only PNG, JPEG and WEBP image contents are supported.')
                if im.width*im.height>MAX_PIXELS:raise ValueError('Image exceeds the 20 megapixel limit.')
                source.metadata.update({'image_width':im.width,'image_height':im.height,'bbox_format':'pixels_xywh','input_sha256':hashlib.sha256(data).hexdigest()})
                im.load()
                if image_options:
                    original=ImageOps.exif_transpose(im).convert('RGB')
                    source.metadata.update({'original_image_sha256':hashlib.sha256(data).hexdigest(),'original_width':original.width,'original_height':original.height,'image_transform':image_options.model_dump(),'ocr_segmentation':image_options.segmentation})
                    region=image_options.region
                    if region:
                        x,y,w,h=region
                        left,top=int(x*original.width),int(y*original.height)
                        right,bottom=min(original.width,int((x+w)*original.width)),min(original.height,int((y+h)*original.height))
                        if right-left<20 or bottom-top<20:raise ValueError('Choose a region at least 20 pixels wide and tall.')
                        original=original.crop((left,top,right,bottom))
                    if image_options.rotation:original=original.rotate(-image_options.rotation,expand=True)
                    buffer=io.BytesIO();original.save(buffer,format='PNG');data=buffer.getvalue()
                    im=original;im.format='PNG'
                    source.metadata.update({'image_width':im.width,'image_height':im.height,'input_sha256':hashlib.sha256(data).hexdigest()})
                gray=im.convert('L');preview=gray.copy();preview.thumbnail((512,512))
                contrast=ImageStat.Stat(preview).stddev[0]
                edge_image=preview.filter(ImageFilter.FIND_EDGES).crop((2,2,preview.width-2,preview.height-2))
                edge_stats=ImageStat.Stat(edge_image)
                edges=edge_stats.mean[0]
                edge_std=edge_stats.stddev[0]
                hist=preview.histogram();bright=sum(hist[250:])/sum(hist)
                if min(im.size)<(100 if image_options and image_options.region else 400):issues.append('Image resolution is too low for reliable label reading.')
                if contrast<12 or edges<2:issues.append('The image appears blurred or lacks readable contrast.')
                if bright>.65 and contrast<30 and edge_std<8:issues.append('Strong brightness with little contrast may hide label text.')
                if issues:quality='RETAKE'
                else:
                    quality='NEEDS_REVIEW'
                    issues.append('Automated image checks cannot establish readability, crop completeness or perspective. Confirm every extracted field.')
                    result=await provider.extract(source,data,im.format or 'JPEG')
                    rows=result.observations;mode=result.mode
                    issues.extend(result.issues);source.metadata.update(result.metadata)
            except (UnidentifiedImageError,Image.DecompressionBombError,OSError):raise ValueError('Upload a valid PNG, JPEG, WEBP image or PDF.')
    if source.text.strip():
        if data and mode not in {'text_file','pdf_text'}:
            fixture_id=source.metadata.pop('fixture_id',None)
            if fixture_id:source.metadata['uploaded_fixture_id']=fixture_id
            source.metadata.update({'provider':'deterministic_text','extractor_provider':'deterministic_text','extraction_kind':'supplied_text','mock':False,'evidence_origin':'supplied_text'})
            mode='manual_text_with_upload'
        rows=text_observations(source)
        if mode=='pdf_text':
            source.metadata['source_coverage']='incomplete'
            issues.append('PDF text layers may omit visible content. Absence cannot be established from PDF extraction alone.')
            for row in rows:
                for evidence in row.evidence:
                    pages=source.metadata.get('pdf_pages',[])
                    matches=[i+1 for i,page in enumerate(pages) if evidence.original_text in page]
                    if len(matches)==1:evidence.page=matches[0]
        if source.metadata.get('unparsed_line_count'):
            issues.append('Some nonempty lines were not parsed. Coverage is incomplete; no absence claims can be made from this source.')
        if not rows:quality='NEEDS_REVIEW';issues.append('No supported medication rows found. Use name | strength | frequency | form | route, one medication per line.')
    if len(rows)>150:raise ValueError('Use at most 150 medication rows.')
    # Retain original parser output for text/PDF corrections as well as images.
    source.metadata['extraction_observations']=[o.model_dump() for o in rows]
    seal_source(source)
    return {'source':source.model_dump(mode='json'),'observations':[o.model_dump() for o in rows],'quality':{'status':quality,'issues':issues},'status':'NEEDS_CONFIRMATION' if rows else quality,'notes':['Extraction mode: '+mode+'.','Fields are extracted from supplied evidence; missing fields remain unknown. Confirm the observations before comparing.']}

async def vision_extract(source,data,fmt):
    """Compatibility entry point; the model adapter still requires explicit paid opt-in."""
    return (await OpenAIMedicationExtractor().extract(source,data,fmt)).observations
