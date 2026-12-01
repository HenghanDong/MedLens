"""Integrity receipts bind image evidence to this server's extraction response.

Receipts attest transport integrity, not OCR accuracy or medication authenticity.
The ephemeral key is never persisted; restarting requires image re-extraction.
"""
import hashlib
import hmac
import json
import secrets

_KEY = secrets.token_bytes(32)
_FIELDS = ('provider','extractor_provider','extraction_kind','evidence_origin',
           'input_sha256','fixture_id','source_coverage','ocr_text','ocr_lines',
           'bbox_format','image_width','image_height','extraction_observations')

def _payload(source):
    return json.dumps({'source_id':source.source_id,'text':source.text,
                       'metadata':{k:source.metadata[k] for k in _FIELDS if k in source.metadata}},
                      sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()

def seal_source(source):
    source.metadata['evidence_receipt'] = hmac.new(_KEY, _payload(source), hashlib.sha256).hexdigest()

def valid_receipt(source):
    receipt=source.metadata.get('evidence_receipt')
    return isinstance(receipt,str) and hmac.compare_digest(receipt,hmac.new(_KEY,_payload(source),hashlib.sha256).hexdigest())
