import io
import re
from uuid import uuid4
from PIL import Image, ImageFilter, ImageStat, UnidentifiedImageError
from pypdf import PdfReader
from .models import SourceDocument, MedicationObservation, Evidence
from .extractors import get_extractor, OpenAIMedicationExtractor

MAX_BYTES=8*1024*1024
MAX_PIXELS=20_000_000
Image.MAX_IMAGE_PIXELS=MAX_PIXELS
FIELDS=['drug_name_raw','strength_raw','dose_form_raw','route_raw','instruction_raw','frequency_raw']

FREQ_PATTERN=r'\b(?:once daily|twice daily|three times daily|four times daily|once a day|twice a day|every 12 hours|every 8 hours|every 6 hours|as needed|at bedtime|daily|nightly|weekly|BID|TID|QID|QD|q12h|q8h|q6h|PRN)\b'

def text_observations(source):
    rows=[]
    for line in source.text.splitlines():
        line=line.strip()
        if not line:continue
        # Explicit structured input: name | strength | frequency | form | route.
        parts=[p.strip() for p in line.split('|')]
        if len(parts)>=2:
            if len(parts)>5: continue
            values=dict(zip(['drug_name_raw','strength_raw','frequency_raw','dose_form_raw','route_raw'],parts))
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
        values={k:v if v and v!='?' else None for k,v in values.items()}
        if not values.get('drug_name_raw'): continue
        ev=[Evidence(source_id=source.source_id,field=k,original_text=line,confidence=1) for k,v in values.items() if v]
        rows.append(MedicationObservation(source_id=source.source_id,evidence=ev,**values))
    return rows

async def extract(source:SourceDocument,data:bytes|None=None,filename:str|None=None):
    issues=[];rows=[];mode='manual';quality='PASS'
    if data:
        source.metadata['evidence_origin']='uploaded_document_or_image'
        source.metadata['source_coverage']='incomplete'
        if len(data)>MAX_BYTES: raise ValueError('Upload exceeds the 8 MB limit.')
        if filename and filename.lower().endswith('.txt'):
            try: source.text=data.decode('utf-8-sig')
            except UnicodeDecodeError: raise ValueError('Text files must use UTF-8 encoding.')
            if len(source.text)>20000: raise ValueError('Document text exceeds the supported limit.')
            mode='text_file'
            source.metadata['evidence_origin']='uploaded_text'
        elif data.startswith(b'%PDF'):
            reader=PdfReader(io.BytesIO(data))
            if reader.is_encrypted: raise ValueError('Encrypted documents cannot be read.')
            if len(reader.pages)>10: raise ValueError('Use a document of at most 10 pages.')
            source.text='\n'.join((p.extract_text() or '') for p in reader.pages)
            if len(source.text)>20000: raise ValueError('Document text exceeds the supported limit.')
            mode='pdf_text'
            if not source.text.strip(): quality='NEEDS_REVIEW';issues.append('This scanned PDF has no readable text layer. Upload a clear page photo or enter the visible text.')
        else:
            provider=get_extractor()
            source.metadata.update({'provider':getattr(provider,'provider_name','unknown'),'extractor_provider':getattr(provider,'provider_name','unknown'),'extraction_kind':'quality_gate','mock':getattr(provider,'provider_name','unknown')=='mock'})
            mode=getattr(provider,'provider_name','unknown')+'_quality_gate'
            try:
                im=Image.open(io.BytesIO(data)); im.load()
                if im.width*im.height>MAX_PIXELS:raise ValueError('Image exceeds the 20 megapixel limit.')
                gray=im.convert('L');preview=gray.copy();preview.thumbnail((512,512))
                contrast=ImageStat.Stat(preview).stddev[0]
                edge_image=preview.filter(ImageFilter.FIND_EDGES).crop((2,2,preview.width-2,preview.height-2))
                edge_stats=ImageStat.Stat(edge_image)
                edges=edge_stats.mean[0]
                edge_std=edge_stats.stddev[0]
                hist=preview.histogram();bright=sum(hist[250:])/sum(hist)
                if min(im.size)<400:issues.append('Image resolution is too low for reliable label reading.')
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
        source.metadata['source_coverage']='complete' if rows else 'incomplete'
        if not rows:quality='NEEDS_REVIEW';issues.append('No supported medication rows found. Use name | strength | frequency | form | route, one medication per line.')
    if len(rows)>150:raise ValueError('Use at most 150 medication rows.')
    return {'source':source.model_dump(mode='json'),'observations':[o.model_dump() for o in rows],'quality':{'status':quality,'issues':issues},'status':'NEEDS_CONFIRMATION' if rows else quality,'notes':['Extraction mode: '+mode+'.','Fields are extracted from supplied evidence; missing fields remain unknown. Confirm the observations before comparing.']}

async def vision_extract(source,data,fmt):
    """Compatibility entry point; the model adapter still requires explicit paid opt-in."""
    return (await OpenAIMedicationExtractor().extract(source,data,fmt)).observations
