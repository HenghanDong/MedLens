import os
from pathlib import Path
from uuid import uuid4
import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Request
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from .models import SourceDocument, ReconcileRequest
from .extraction import extract, text_observations, MAX_BYTES
from .reconciliation import reconcile
from .extractors import extractor_capabilities, MANIFEST
import json

load_dotenv(Path(__file__).resolve().parent.parent/'.env', override=False)

app=FastAPI(telemetry={'auto_configure':False},title='MedLens',version='0.1.0',description='Evidence-grounded medication-source comparison. Synthetic demo; no treatment decisions.')

@app.middleware('http')
async def security(request:Request,call_next):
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
    return response

@app.get('/api/health')
async def health():
    return {'status':'ok','version':'0.1.0',**extractor_capabilities(),'storage':'stateless','demo_terminology':'curated synthetic-demo vocabulary; live RxNorm is optional'}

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
async def extract_api(source_id:str=Form(default=''),source_type:str=Form(default='manual'),label:str=Form(default='Medication source'),text:str=Form(default=''),file:UploadFile|None=File(default=None)):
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
    try:return await extract(source,data,file.filename if file else None)
    except ValueError as exc:raise HTTPException(422,str(exc)) from exc
    except httpx.HTTPError as exc:raise HTTPException(503,'The extraction service is unavailable. Enter the visible source text or retry later.') from exc
    except Exception as exc:raise HTTPException(422,'The document could not be safely read. Upload a clear photo or enter source text.') from exc

@app.post('/api/reconcile')
async def reconcile_api(request:ReconcileRequest):return await reconcile(request)

FRONTEND=Path(__file__).resolve().parent.parent/'frontend'
if FRONTEND.exists():app.mount('/',StaticFiles(directory=FRONTEND,html=True),name='frontend')
