import os
from pathlib import Path
from uuid import uuid4
import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Request
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from .models import SourceDocument, ReconcileRequest, ImageProcessingOptions, HumanReviewRequest
from .review import save_review
from .version import __version__
from .provenance import signing_mode
from .extraction import extract, text_observations, MAX_BYTES
from .reconciliation import reconcile
from .extractors import extractor_capabilities, MANIFEST
import json
import time
import threading
from urllib.parse import urlsplit
from fastapi.exceptions import RequestValidationError

load_dotenv(Path(__file__).resolve().parent.parent/'.env', override=False)

app=FastAPI(docs_url=None,redoc_url=None,telemetry={'auto_configure':False},title='MedLens',version=__version__,description='Local-first evidence-grounded medication-source comparison. Research prototype; no treatment decisions.')
_capacity=threading.BoundedSemaphore(2)
_rate_lock=threading.Lock()
_rate={}

@app.exception_handler(RequestValidationError)
async def invalid_input(request,exc):
    return JSONResponse(status_code=422,content={'detail':[{'loc':list(e['loc']),'msg':e['msg'],'type':e['type']} for e in exc.errors()]})

@app.middleware('http')
async def security(request:Request,call_next):
    heavy=request.url.path in {'/api/extract','/api/reconcile','/api/review'} and request.method=='POST'
    origin=request.headers.get('origin')
    if request.method in {'POST','PUT','PATCH'} and origin:
        try:
            same_origin=urlsplit(origin).netloc==request.headers.get('host') and urlsplit(origin).scheme==request.url.scheme
        except ValueError:
            same_origin=False
        if not same_origin:return JSONResponse(status_code=403,content={'detail':'Cross-origin uploads are disabled.'})
    if heavy:
        now=time.monotonic();client=request.client.host if request.client else 'unknown'
        with _rate_lock:
            for key in list(_rate):
                if now-_rate[key][0]>60:_rate.pop(key,None)
            start,count=_rate.get(client,(now,0))
            if count>=120 or (client not in _rate and len(_rate)>=1000):
                return JSONResponse(status_code=429,content={'detail':'Request limit reached. Retry in a minute.'},headers={'Retry-After':'60'})
            _rate[client]=(start,count+1)
        if not _capacity.acquire(blocking=False):
            return JSONResponse(status_code=429,content={'detail':'Two document requests are already running. Retry shortly.'},headers={'Retry-After':'5'})
    try:
        return await protected_response(request,call_next)
    finally:
        if heavy:_capacity.release()

async def protected_response(request,call_next):
    length=request.headers.get('content-length')
    if length and (not length.isdigit() or int(length)>MAX_BYTES+65536):
        return JSONResponse(status_code=413,content={'detail':'Request exceeds the upload limit.'})
    if request.method in {'POST','PUT','PATCH'}:
        chunks=[]; total=0
        async for chunk in request.stream():
            total+=len(chunk)
            if total>MAX_BYTES+65536:
                return JSONResponse(status_code=413,content={'detail':'Request exceeds the upload limit.'})
            chunks.append(chunk)
        request._body=b''.join(chunks)
    response=await call_next(request)
    response.headers['Cache-Control']='no-store'
    response.headers['X-Content-Type-Options']='nosniff'
    response.headers['Referrer-Policy']='no-referrer'
    response.headers['Content-Security-Policy']="default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
    response.headers['Permissions-Policy']='camera=(), microphone=(), geolocation=()'
    response.headers['X-Frame-Options']='DENY'
    return response

@app.get('/api/health')
async def health():
    return {'status':'ok','version':__version__,**extractor_capabilities(),'storage':'stateless','runtime':'python','comparison_features':['dose','duration','complex_regimen','signed_image_evidence','human_transcription','region_ocr','layout_candidates'],'privacy':{'external_inference':'explicit_server_opt_in_only','browser_storage':'memory_only','source_receipts':signing_mode()},'demo_terminology':'curated synthetic-demo vocabulary; live RxNorm is optional'}

def fixture_entries():
    try:
        entries=json.loads(MANIFEST.read_text()).get('fixtures',[])
    except (FileNotFoundError,json.JSONDecodeError):
        entries=[]
    return entries

@app.get('/api/fixtures')
async def fixtures():
    rows=[]
    for f in fixture_entries():
        fid=f['fixture_id']
        rows.append({'fixture_id':fid,'label':f.get('label',fid),'source_type':f.get('source_type','bottle'),'file_url':f'/api/fixtures/{fid}/image','filename':Path(f.get('image_path',fid+'.png')).name,'description':f.get('description','Synthetic fixture: offline annotation replay, not image reading.'),'quality_expected':f.get('quality_expected'),'mock_readable':f.get('mock_readable',False)})
    return {'provider':'mock','extraction_kind':'fixture_replay','fixtures':rows}

@app.get('/api/fixtures/{fixture_id}/image')
async def fixture_image(fixture_id:str):
    matches=[f for f in fixture_entries() if f.get('fixture_id')==fixture_id]
    if len(matches)!=1:raise HTTPException(404,'Unknown synthetic fixture.')
    candidate=Path(matches[0].get('image_path',''))
    base=MANIFEST.parent.resolve()
    path=(candidate if candidate.is_absolute() else base/candidate).resolve()
    if not path.is_relative_to(base) or not path.is_file():raise HTTPException(404,'Synthetic fixture image unavailable.')
    return FileResponse(path,media_type='image/png',headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'})

@app.get('/api/demo')
async def demo():
    sources=[SourceDocument(source_id='discharge',source_type='discharge',label='Discharge list · fictional demo',source_date='2026-10-10',text='Metformin | 500 mg | twice daily | tablet | oral\nAtorvastatin | 20 mg | daily | tablet | oral\nLisinopril | 10 mg | daily | tablet | oral'),SourceDocument(source_id='bottles',source_type='bottle',label='Home labels · fictional demo',text='Glucophage | 500 mg | once daily | tablet | oral\nAtorvastatin | 20 mg | once daily | tablet | oral\nMetfornin | 500 mg | ? | tablet | oral')]
    return {'title':'Fictional discharge-to-home comparison','synthetic':True,'sources':[s.model_dump(mode='json') for s in sources],'observations':[o.model_dump() for s in sources for o in text_observations(s)],'terminology_mode':'demo'}

@app.post('/api/extract')
async def extract_api(source_id:str=Form(default=''),source_type:str=Form(default='manual'),label:str=Form(default='Medication source'),text:str=Form(default=''),file:UploadFile|None=File(default=None),extractor_provider:str|None=Form(default=None),image_options:str=Form(default='')):
    if extractor_provider is not None and extractor_provider not in {'mock','local_ocr'}:raise HTTPException(422,'Browser requests may select only mock or local_ocr; external inference cannot be enabled by a form.')
    if source_type not in ['discharge','bottle','manual','document']:raise HTTPException(422,'Unsupported source type.')
    if len(source_id)>100 or len(label)>250:raise HTTPException(422,'Source ID or label is too long.')
    if len(text)>20000:raise HTTPException(413,'Text exceeds the 20,000 character limit.')
    source=SourceDocument(source_id=source_id or str(uuid4()),source_type=source_type,label=label,text=text)
    data=None
    if file:
        try:data=await file.read(MAX_BYTES+1)
        finally:await file.close()
        if len(data)>MAX_BYTES:raise HTTPException(413,'Upload exceeds the 8 MB limit.')
        if not data:raise HTTPException(422,'The uploaded file is empty.')
    if not text.strip() and not data:raise HTTPException(422,'Supply source text or a file.')
    try:options=ImageProcessingOptions.model_validate_json(image_options) if image_options else None
    except ValueError:raise HTTPException(422,'Invalid image options. Choose a valid region, rotation and text layout.') from None
    try:
        return await extract(source,data,file.filename if file else None,provider_name=extractor_provider,image_options=options)
    except ValueError as exc:raise HTTPException(422,str(exc)) from exc
    except httpx.HTTPError as exc:raise HTTPException(503,'The extraction service is unavailable. Enter the visible source text or retry later.') from exc
    except Exception as exc:raise HTTPException(422,'The document could not be safely read. Upload a clear photo or enter source text.') from exc

@app.post('/api/reconcile')
async def reconcile_api(request:ReconcileRequest):return await reconcile(request)

@app.post('/api/review')
async def human_review(request:HumanReviewRequest):
    try:return save_review(request)
    except ValueError as exc:raise HTTPException(422,str(exc)) from exc

FRONTEND=Path(__file__).resolve().parent.parent/'frontend'
@app.get('/docs',include_in_schema=False)
async def api_reference():
    return FileResponse(FRONTEND/'api-reference.html',media_type='text/html')

if FRONTEND.exists():app.mount('/',StaticFiles(directory=FRONTEND,html=True),name='frontend')
