"""Self-reported human transcription, distinct from OCR verification and identity."""
from datetime import datetime, timezone
from uuid import uuid4
from .models import Evidence, HumanReviewRequest, ImageProcessingOptions
from .provenance import seal_source, valid_receipt

RAW_FIELDS=('drug_name_raw','strength_raw','dose_raw','frequency_raw','dose_form_raw',
            'route_raw','duration_raw','regimen_raw','instruction_raw')

def save_review(request: HumanReviewRequest):
    source=request.source.model_copy(deep=True)
    row=request.observation.model_copy(deep=True)
    if row.source_id!=source.source_id:raise ValueError('The reviewed observation must belong to this source.')
    image=bool(source.metadata.get('image_width'))
    # An image/review receipt may not be replaced with arbitrary client metadata.
    sealed_context=image or any(key in source.metadata for key in ('evidence_receipt','extraction_observations','reviewed_observations','review_history'))
    if sealed_context and not valid_receipt(source):
        raise ValueError('Source evidence changed or the signing key expired. Re-extract the source before reviewing.')
    history=source.metadata.get('review_history',[])
    if len(history)>=100:raise ValueError('This source has reached the 100-review limit. Export it and start a new comparison.')
    original=next((item for item in source.metadata.get('extraction_observations',[]) if item.get('observation_id')==row.observation_id),None)
    prior=next((item for item in source.metadata.get('reviewed_observations',[]) if item.get('observation_id')==row.observation_id),None)
    regions={}
    evidence=[]
    if any(field not in RAW_FIELDS for field in request.field_regions):raise ValueError('Unsupported review field.')
    for field in RAW_FIELDS:
        value=getattr(row,field)
        if not value:continue
        box=request.field_regions.get(field)
        if image:
            if box is None:raise ValueError('Select an image region for every transcribed field.')
            ImageProcessingOptions(region=box)
            regions[field]=box
        evidence.append(Evidence(source_id=source.source_id,field=field,original_text=value,
                                 kind='manual',image_reference=source.source_id if image else None,
                                 bounding_box=box,confidence=1))
    row.evidence=evidence
    row.review_status='human_transcribed'
    row.confirmed=True
    row.confidence=1  # Assertion bookkeeping; never a calibrated clinical probability.
    event={'event_id':str(uuid4()),'recorded_at':datetime.now(timezone.utc).isoformat(),
           'reviewer_label':request.reviewer_label.strip(),'reviewer_identity':'self_reported_not_authenticated',
           'reason':request.reason.strip(),'observation_id':row.observation_id,
           'kind':'human_correction' if original or prior else 'human_transcription',
           'previous_event_id':history[-1]['event_id'] if history else None,
           'original_fields':{field:original.get(field) for field in RAW_FIELDS} if original else None,
           'previous_fields':{field:prior.get(field) for field in RAW_FIELDS} if prior else None,
           'reviewed_fields':{field:getattr(row,field) for field in RAW_FIELDS},'field_regions':regions}
    source.metadata['review_history']=[*history,event]
    source.metadata['reviewed_observations']=[item for item in source.metadata.get('reviewed_observations',[]) if item.get('observation_id')!=row.observation_id]+[row.model_dump()]
    if len(source.metadata['reviewed_observations'])>150:raise ValueError('Use at most 150 reviewed medication rows per source.')
    # Human annotation cannot establish whole-document completeness.
    source.metadata['source_coverage']='incomplete'
    seal_source(source)
    return {'source':source.model_dump(mode='json'),'observation':row.model_dump(),'event':event,
            'notice':'Human-transcribed evidence is a self-reported assertion. It is not OCR accuracy, identity verification or clinical approval.'}
