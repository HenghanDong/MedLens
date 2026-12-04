from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4
from pydantic import BaseModel, Field, ConfigDict, model_validator

class Model(BaseModel):
    model_config = ConfigDict(extra='forbid', str_max_length=20000)

class SourceDocument(Model):
    source_id: str = Field(min_length=1,max_length=100)
    source_type: Literal['discharge','bottle','manual','document'] = 'manual'
    label: str = 'Medication source'
    captured_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    source_date: str | None = None
    metadata: dict = Field(default_factory=dict)
    text: str = ''

class Evidence(Model):
    source_id: str
    original_text: str
    field: str
    confidence: float = Field(default=1,ge=0,le=1)
    page: int | None = None
    image_reference: str | None = None
    bounding_box: list[float] | None = None
    kind: Literal['source_text','ocr','fixture','model','manual'] = 'source_text'

    @model_validator(mode='after')
    def validate_box(self):
        if self.bounding_box is not None:
            import math
            if len(self.bounding_box) != 4 or any(not math.isfinite(x) or x < 0 for x in self.bounding_box) or self.bounding_box[2] <= 0 or self.bounding_box[3] <= 0:
                raise ValueError('Evidence boxes require finite nonnegative x/y and positive width/height.')
        return self

class MedicationObservation(Model):
    observation_id: str = Field(default_factory=lambda: str(uuid4()),max_length=100)
    source_id: str
    drug_name_raw: str = Field(min_length=1,max_length=250)
    strength_raw: str | None = None
    dose_form_raw: str | None = None
    route_raw: str | None = None
    instruction_raw: str | None = None
    frequency_raw: str | None = None
    dose_raw: str | None = None
    duration_raw: str | None = None
    regimen_raw: str | None = None
    confidence: float = Field(default=1,ge=0,le=1)
    confirmed: bool = False
    review_status: Literal['machine','human_transcribed'] = 'machine'
    evidence: list[Evidence] = Field(default_factory=list,max_length=30)

class ImageProcessingOptions(Model):
    region: list[float] | None = None
    rotation: Literal[0,90,180,270] = 0
    segmentation: Literal[3,6,11] = 6
    parent_source_id: str | None = Field(default=None,max_length=100)

    @model_validator(mode='after')
    def valid_region(self):
        import math
        if self.region is not None:
            if len(self.region)!=4 or any(not math.isfinite(x) for x in self.region):raise ValueError('Choose a finite x/y/width/height region.')
            x,y,w,h=self.region
            if x<0 or y<0 or w<=0 or h<=0 or x+w>1.000001 or y+h>1.000001:raise ValueError('Image region must fit within the original image.')
        return self

class HumanReviewRequest(Model):
    source: SourceDocument
    observation: MedicationObservation
    reviewer_label: str = Field(min_length=1,max_length=100)
    reason: str = Field(min_length=1,max_length=1000)
    field_regions: dict[str,list[float]] = Field(default_factory=dict)

    @model_validator(mode='after')
    def nonempty_labels(self):
        if not self.reviewer_label.strip() or not self.reason.strip():raise ValueError('Enter a reviewer label and a review reason.')
        return self

class NormalizedMedication(Model):
    observation_id: str
    canonical_name: str | None = None
    ingredient: str | None = None
    rxcui: str | None = None
    strength: str | None = None
    unit: str | None = None
    dose_form: str | None = None
    route: str | None = None
    normalized_frequency: str | None = None
    dose_quantity: str | None = None
    dose_unit: str | None = None
    duration: str | None = None
    complex_regimen: bool = False
    concentration: str | None = None
    normalization_method: str = 'unresolved'
    normalization_confidence: float = 0
    ambiguity_status: str = 'unresolved'
    candidates: list[dict] = Field(default_factory=list)

class ReconcileRequest(Model):
    sources: list[SourceDocument] = Field(min_length=2,max_length=12)
    observations: list[MedicationObservation] = Field(max_length=150)
    terminology_mode: Literal['demo','live'] = 'demo'
    @model_validator(mode='after')
    def validate_references(self):
        ids = [s.source_id for s in self.sources]
        if len(set(ids)) != len(ids): raise ValueError('Source IDs must be unique.')
        oids = [o.observation_id for o in self.observations]
        if len(set(oids)) != len(oids): raise ValueError('Observation IDs must be unique.')
        for o in self.observations:
            if o.source_id not in ids: raise ValueError('Observation has an unknown source.')
            if not o.confirmed: raise ValueError('Confirm all extracted observations before comparison.')
            if any(e.source_id != o.source_id for e in o.evidence): raise ValueError('Evidence must belong to its observation source.')
        return self
