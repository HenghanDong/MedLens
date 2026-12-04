"""Integrity receipts bind image evidence to this server's extraction response.

Receipts attest transport integrity, not OCR accuracy or medication authenticity.
The default ephemeral key is never persisted; restarting requires image
re-extraction. A configured deployment key can preserve receipts across workers.
"""
import hashlib
import hmac
import json
import secrets
import os
import math

_KEY = secrets.token_bytes(32)
_FIELDS = ('provider','extractor_provider','extraction_kind','evidence_origin',
           'input_sha256','fixture_id','source_coverage','ocr_text','ocr_lines',
           'bbox_format','image_width','image_height','extraction_observations','review_history','reviewed_observations',
           'original_image_sha256','image_transform','original_width','original_height',
           'ocr_segmentation','layout_candidates','layout_associations')

def signing_mode():
    return 'configured' if os.environ.get('MEDLENS_EVIDENCE_SIGNING_KEY') else 'ephemeral'

def _signing_key():
    value=os.environ.get('MEDLENS_EVIDENCE_SIGNING_KEY')
    if value is None or value == '':
        return _KEY
    encoded=value.encode('utf-8')
    if len(encoded)<32:
        raise ValueError('Configured evidence signing key must contain at least 32 UTF-8 bytes.')
    return encoded

def _canonical(value):
    # Browser JSON.stringify writes 1.0 as 1. Bind numeric values, not that
    # incidental representation, while keeping changed values detectable.
    if isinstance(value,float):
        if not math.isfinite(value):raise ValueError('Nonfinite evidence metadata is not supported.')
        return int(value) if value.is_integer() else value
    if isinstance(value,list):return [_canonical(item) for item in value]
    if isinstance(value,dict):return {key:_canonical(item) for key,item in value.items()}
    return value

def _payload(source):
    payload={'source_id':source.source_id,'text':source.text,
             'metadata':{k:source.metadata[k] for k in _FIELDS if k in source.metadata}}
    return json.dumps(_canonical(payload),sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()

def seal_source(source):
    source.metadata['evidence_receipt'] = hmac.new(_signing_key(), _payload(source), hashlib.sha256).hexdigest()

def valid_receipt(source):
    receipt=source.metadata.get('evidence_receipt')
    try:return isinstance(receipt,str) and hmac.compare_digest(receipt,hmac.new(_signing_key(),_payload(source),hashlib.sha256).hexdigest())
    except (ValueError,TypeError):return False
