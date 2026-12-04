import asyncio
import io
from pathlib import Path
import pytest
from PIL import Image
from fastapi.testclient import TestClient
from backend.main import app
from backend.models import SourceDocument, ImageProcessingOptions
from backend.extraction import extract
from backend.provenance import valid_receipt


def test_region_rotation_retains_original_hash_and_coordinates(monkeypatch):
    from backend.extractors import ExtractionResult
    seen={}
    class Provider:
        provider_name='local_ocr'
        async def extract(self,source,data,fmt):
            image=Image.open(io.BytesIO(data));seen.update(size=image.size,fmt=fmt)
            return ExtractionResult(metadata={'provider':'local_ocr','extraction_kind':'local_ocr','source_coverage':'incomplete'})
    monkeypatch.setattr('backend.extraction.get_extractor',lambda *args:Provider())
    data=Path('datasets/vision/images/bottle-metformin-daily.png').read_bytes()
    source=SourceDocument(source_id='region')
    original=Image.open(io.BytesIO(data))
    result=asyncio.run(extract(source,data,'label.png',image_options=ImageProcessingOptions(region=[0,0,.8,1],rotation=90,segmentation=11)))
    expected=(original.height,int(.8*original.width))
    assert seen['size']==expected and seen['fmt']=='PNG'
    meta=result['source']['metadata'];assert meta['original_width']==original.width
    assert meta['original_image_sha256']!=meta['input_sha256']
    assert meta['image_transform']['rotation']==90 and meta['ocr_segmentation']==11
    assert valid_receipt(SourceDocument.model_validate(result['source']))


@pytest.mark.parametrize('region',[[-.1,0,.5,.5],[0,0,2,1],[0,0,0,.5],[float('nan'),0,1,1],[0,0,1]])
def test_invalid_regions_rejected(region):
    with pytest.raises(ValueError):ImageProcessingOptions(region=region)


def test_image_options_error_does_not_echo_input():
    response=TestClient(app).post('/api/extract',data={'text':'Metformin | 500 mg','image_options':'PRIVATE-INVALID-OPTIONS'})
    assert response.status_code==422
    assert 'PRIVATE-INVALID' not in response.text


def test_roi_must_not_silently_transform_a_pdf():
    from tests.test_upload_security import pdf_bytes
    with pytest.raises(ValueError,match='only to image'):
        asyncio.run(extract(SourceDocument(source_id='pdf'),pdf_bytes(),'a.pdf',image_options=ImageProcessingOptions(region=[0,0,1,1])))
