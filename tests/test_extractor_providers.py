"""Offline provider contract: no ambient credential may opt the user into paid inference."""
import asyncio
import hashlib
import io
import json
from pathlib import Path
import httpx
import pytest
from PIL import Image, ImageDraw
from fastapi.testclient import TestClient
from backend.main import app
from backend.models import SourceDocument
from backend.extraction import extract, vision_extract
from backend.extractors import MockMedicationExtractor, get_extractor, extractor_capabilities

@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.delenv('EXTRACTOR_PROVIDER',raising=False)
    monkeypatch.delenv('MEDLENS_ALLOW_PAID_INFERENCE',raising=False)
    monkeypatch.setenv('OPENAI_API_KEY','offline-test-placeholder')
    def no_client(*args,**kwargs):raise AssertionError('Network client must not be constructed by offline image extraction')
    monkeypatch.setattr(httpx,'AsyncClient',no_client)

def image_bytes():
    im=Image.new('RGB',(600,600),'white');d=ImageDraw.Draw(im)
    for y in range(20,580,25):d.text((20,y),'SYNTHETIC IMAGE UNKNOWN 1234567890',fill='black')
    buf=io.BytesIO();im.save(buf,format='PNG');return buf.getvalue()

def test_default_mock_even_with_key():
    assert isinstance(get_extractor(),MockMedicationExtractor)
    health=TestClient(app).get('/api/health').json()
    assert health['extractor_provider']=='mock'
    assert not health['paid_inference_enabled'] and not health['vision_configured']

def test_unknown_image_abstains_with_key():
    r=asyncio.run(extract(SourceDocument(source_id='a'),image_bytes(),'anything.png'))
    assert not r['observations']
    assert r['quality']['status'] in {'NEEDS_REVIEW','RETAKE'}
    assert all('openai' not in note.lower() for note in r['notes'])

def test_unknown_image_api_never_pays():
    r=TestClient(app).post('/api/extract',files={'file':('clear-label.png',image_bytes(),'image/png')})
    assert r.status_code==200
    assert r.json()['observations']==[]

def test_unknown_provider_fails_closed(monkeypatch):
    monkeypatch.setenv('EXTRACTOR_PROVIDER','typo')
    r=TestClient(app).post('/api/extract',files={'file':('x.png',image_bytes(),'image/png')})
    assert r.status_code==422
    assert 'Unsupported extraction provider' in r.json()['detail']

def test_openai_requires_explicit_paid_switch(monkeypatch):
    monkeypatch.setenv('EXTRACTOR_PROVIDER','openai')
    with pytest.raises(ValueError,match='opt-in'):get_extractor()
    with pytest.raises(ValueError,match='disabled'):asyncio.run(vision_extract(SourceDocument(source_id='x'),image_bytes(),'PNG'))

def test_text_independent_of_provider(monkeypatch):
    monkeypatch.setenv('EXTRACTOR_PROVIDER','unknown')
    r=asyncio.run(extract(SourceDocument(source_id='t',text='Metformin | 500 mg | BID | tablet | oral')))
    assert len(r['observations'])==1

def fixture_manifest(tmp_path,data):
    row={'drug_name_raw':'Metformin','strength_raw':'500 mg','frequency_raw':None,'dose_form_raw':None,'route_raw':None,'instruction_raw':None,'confidence':1,'evidence':[{'field':'drug_name_raw','original_text':'Metformin 500 mg','image_reference':'datasets/vision/test.png#label','bounding_box':[10,10,100,20]},{'field':'strength_raw','original_text':'Metformin 500 mg','image_reference':'datasets/vision/test.png#label','bounding_box':[10,10,100,20]}]}
    manifest=tmp_path/'manifest.json';manifest.write_text(json.dumps({'version':1,'fixtures':[{'fixture_id':'test','sha256':hashlib.sha256(data).hexdigest(),'mock_readable':True,'observations':[row]}]}));return manifest

def test_exact_hash_fixture_replay_is_labeled(tmp_path):
    data=image_bytes();p=fixture_manifest(tmp_path,data)
    r=asyncio.run(MockMedicationExtractor(p).extract(SourceDocument(source_id='s'),data,'PNG'))
    assert len(r.observations)==1
    assert r.mode=='mock_fixture_replay' and r.metadata['fixture_id']=='test'
    assert r.metadata['extraction_kind']=='fixture_replay' and r.metadata['mock']
    o=r.observations[0];assert not o.confirmed and o.frequency_raw is None
    assert all(e.source_id=='s' and e.bounding_box and e.image_reference for e in o.evidence)

def test_changed_bytes_never_match_fixture(tmp_path):
    data=image_bytes();p=fixture_manifest(tmp_path,data)
    r=asyncio.run(MockMedicationExtractor(p).extract(SourceDocument(source_id='s'),data+b'changed','PNG'))
    assert not r.observations and 'fixture_id' not in r.metadata

def test_quality_gate_runs_before_mock_replay(monkeypatch):
    class Forbidden:
        async def extract(self,*args):raise AssertionError('Quality gate must stop provider')
    monkeypatch.setattr('backend.extraction.get_extractor',lambda:Forbidden())
    buf=io.BytesIO();Image.new('RGB',(100,100),'white').save(buf,format='PNG')
    r=asyncio.run(extract(SourceDocument(source_id='s'),buf.getvalue(),'x.png'))
    assert r['quality']['status']=='RETAKE' and not r['observations']

def test_fixture_listing_and_path_guard(monkeypatch):
    monkeypatch.setattr('backend.main.fixture_entries',lambda:[{'fixture_id':'bad','image_path':'../../etc/passwd'}])
    client=TestClient(app)
    listing=client.get('/api/fixtures').json();assert listing['provider']=='mock'
    assert client.get('/api/fixtures/bad/image').status_code==404
    assert client.get('/api/fixtures/unknown/image').status_code==404

def test_unreadable_upload_never_implies_medication_absence():
    from backend.models import ReconcileRequest
    from backend.reconciliation import reconcile
    from backend.extraction import text_observations
    bad=asyncio.run(extract(SourceDocument(source_id='unreadable'),image_bytes(),'unknown.png'))
    assert bad['source']['metadata']['source_coverage']=='incomplete'
    good=SourceDocument(source_id='good',text='Metformin | 500 mg | BID | tablet | oral')
    observations=text_observations(good)
    for o in observations:o.confirmed=True
    req=ReconcileRequest(sources=[good,SourceDocument.model_validate(bad['source'])],observations=observations)
    r=asyncio.run(reconcile(req))
    assert {f['type'] for f in r['discrepancies']}=={'UNCERTAIN'}

def test_clear_discharge_fixture_passes_quality_gate():
    path=Path('datasets/vision/images/discharge-list.png')
    r=asyncio.run(extract(SourceDocument(source_id='s'),path.read_bytes(),path.name))
    assert r['quality']['status']=='NEEDS_REVIEW'
    assert r['source']['metadata']['extraction_kind']=='fixture_replay'
    assert len(r['observations'])>0

def test_strong_blur_fixture_rejected_before_replay():
    path=Path('datasets/vision/images/bottle-metformin-daily-blurred.png')
    r=asyncio.run(extract(SourceDocument(source_id='s'),path.read_bytes(),path.name))
    assert r['quality']['status']=='RETAKE' and not r['observations']

def test_supplied_text_does_not_inherit_fixture_replay_provenance():
    path=Path('datasets/vision/images/bottle-metformin-daily.png')
    r=asyncio.run(extract(SourceDocument(source_id='s',text='Aspirin | 81 mg | daily | tablet | oral'),path.read_bytes(),path.name))
    assert r['observations'][0]['drug_name_raw']=='Aspirin'
    assert r['source']['metadata']['extraction_kind']=='supplied_text'
    assert 'fixture_id' not in r['source']['metadata']
    assert r['source']['metadata']['uploaded_fixture_id']=='bottle-metformin-daily'
