"""Spatial grouping expectations authored independently of fixture annotation lookup."""
import asyncio
from unittest.mock import AsyncMock
import pytest
from backend.ocr import OCRDocument, OCRLine, analyze_layout, medication_rows, recognize
from backend.extractors import LocalOCRMedicationExtractor
from backend.models import SourceDocument


def line(text,x=.1,y=.1,w=.3,h=.03,confidence=.96,page=1):
    return OCRLine(text,[x,y,w,h],confidence,page)


def document(*lines):
    return OCRDocument(list(lines),1000,1000,'a'*64)


def test_unique_known_cross_line_pair_retains_independent_spatial_quotes():
    name=line('Metformin',y=.1)
    strength=line('500 mg tablets',y=.16,w=.2)
    records,candidates,associations=analyze_layout(document(name,strength))
    assert not candidates and len(records)==1
    assert records[0]['drug_name_raw']==('Metformin',name)
    assert records[0]['strength_raw']==('500 mg',strength)
    assert records[0]['dose_form_raw'][0]=='tablets'
    assert associations[0]['association_status']=='unconfirmed_layout_proposal'
    assert associations[0]['field_quotes']=={'drug_name_raw':'Metformin','strength_raw':'500 mg tablets'}


def test_two_columns_use_geometry_not_ocr_output_order():
    # Output order interleaves two columns. Never take the next line blindly.
    records,candidates,_=analyze_layout(document(
        line('Metformin',x=.05,y=.1,w=.22),line('Aspirin',x=.6,y=.1,w=.2),
        line('81 mg',x=.6,y=.16,w=.15),line('500 mg',x=.05,y=.16,w=.15)))
    assert not candidates
    assert {(r['drug_name_raw'][0],r['strength_raw'][0]) for r in records}=={('Metformin','500 mg'),('Aspirin','81 mg')}


def test_multiple_spatially_plausible_partners_stay_candidates():
    records,candidates,_=analyze_layout(document(
        line('Metformin',y=.1),line('Aspirin',y=.16),
        line('500 mg',y=.22),line('81 mg',y=.28)))
    assert not records
    assert len(candidates)>=2
    assert all(c['association_status']=='needs_human_review' for c in candidates)
    assert all(c['field_regions']['drug_name_raw'] and c['field_regions']['strength_raw'] for c in candidates)


def test_unknown_medication_like_name_requires_manual_review_even_when_geometry_unique():
    records,candidates,_=analyze_layout(document(line('Xylomedicine'),line('0.25 mg',y=.16)))
    assert not records
    assert len(candidates)==1
    assert candidates[0]['drug_name_raw']=='Xylomedicine'
    assert candidates[0]['strength_raw']=='0.25 mg'
    assert 'Unknown' in candidates[0]['rationale']


@pytest.mark.parametrize('name,strength',[
    (line('Metformin',x=.05),line('500 mg',x=.7,y=.16,w=.15)),
    (line('Metformin',y=.05),line('500 mg',y=.6)),
    (line('Metformin',page=1),line('500 mg',y=.16,page=2)),
    (line('Metformin',confidence=.3),line('500 mg',y=.16)),
])
def test_separated_columns_pages_large_gaps_and_low_confidence_do_not_associate(name,strength):
    records,candidates,_=analyze_layout(document(name,strength))
    assert not records and not candidates


@pytest.mark.parametrize('header',['Patient','Healthcare','Name: Jane Doe','Instructions','Keep out of reach','For oral use'])
def test_headers_and_patient_label_are_not_cross_line_medication_names(header):
    records,candidates,_=analyze_layout(document(line(header),line('500 mg',y=.16)))
    assert not records and not candidates


def test_concentration_denominator_not_reduced_by_layout_grouping():
    records,_,_=analyze_layout(document(line('Metformin'),line('250 mg/5 mL solution',y=.16)))
    assert records[0]['strength_raw'][0]=='250 mg/5 mL'


def test_existing_inline_row_is_not_duplicated_by_layout_parser():
    records,candidates,associations=analyze_layout(document(line('Metformin 500 mg BID oral tablet')))
    assert len(records)==1 and not candidates and not associations


@pytest.mark.parametrize('psm',[0,1,2,4,5,7,12,True,'6',None,6.0,[],{}])
def test_segmentation_is_explicit_bounded_enum(psm):
    with pytest.raises(ValueError,match='segmentation'):
        asyncio.run(recognize(b'not-an-image',psm=psm))


def test_adapter_exposes_candidates_separately_from_observations(monkeypatch):
    doc=document(line('Xylomedicine'),line('0.25 mg',y=.16))
    mocked=AsyncMock(return_value=doc)
    monkeypatch.setattr('backend.ocr.recognize',mocked)
    result=asyncio.run(LocalOCRMedicationExtractor().extract(SourceDocument(source_id='new',metadata={'ocr_segmentation':11}),b'pixels','PNG'))
    assert not result.observations
    assert result.metadata['layout_candidates'][0]['strength_raw']=='0.25 mg'
    assert result.metadata['source_coverage']=='incomplete'
    mocked.assert_awaited_once_with(b'pixels',psm=11)


def test_adapter_layout_records_stay_unconfirmed_and_link_association_id(monkeypatch):
    doc=document(line('Metformin'),line('500 mg',y=.16))
    monkeypatch.setattr('backend.ocr.recognize',AsyncMock(return_value=doc))
    result=asyncio.run(LocalOCRMedicationExtractor().extract(SourceDocument(source_id='x'),b'pixels','PNG'))
    row=result.observations[0]
    assert not row.confirmed
    assert result.metadata['layout_associations'][0]['observation_id']==row.observation_id
    assert all(e.kind=='ocr' and e.bounding_box and e.original_text for e in row.evidence)
    assert row.frequency_raw is None and row.route_raw is None


@pytest.mark.skipif(__import__('shutil').which('tesseract') is None,reason='Optional local OCR engine not installed')
def test_layout_real_ocr_on_new_multiline_pixels_not_registry():
    import io
    from PIL import Image, ImageDraw, ImageFont
    image=Image.new('RGB',(1200,600),'white')
    draw=ImageDraw.Draw(image)
    try:font=ImageFont.truetype('DejaVuSans.ttf',44)
    except OSError:font=ImageFont.load_default(size=44)
    draw.text((60,110),'Metformin',font=font,fill='black')
    draw.text((60,180),'500 mg tablets',font=font,fill='black')
    output=io.BytesIO();image.save(output,format='PNG')
    result=asyncio.run(LocalOCRMedicationExtractor().extract(SourceDocument(source_id='fresh-layout'),output.getvalue(),'PNG'))
    assert len(result.observations)==1
    assert result.observations[0].drug_name_raw=='Metformin'
    assert result.observations[0].strength_raw=='500 mg'
    assert result.metadata['layout_associations'][0]['association_status']=='unconfirmed_layout_proposal'
