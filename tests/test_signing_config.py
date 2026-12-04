import importlib
import pytest
from backend.models import SourceDocument
from backend import provenance


def test_shared_key_survives_process_key_replacement(monkeypatch):
    monkeypatch.setenv('MEDLENS_EVIDENCE_SIGNING_KEY','test-only-shared-signing-material-32-bytes')
    source=SourceDocument(source_id='test',text='fictional')
    provenance.seal_source(source)
    monkeypatch.setattr(provenance,'_KEY',b'changed-ephemeral-process-key')
    assert provenance.valid_receipt(source)
    assert provenance.signing_mode()=='configured'


def test_rotation_invalidates_previous_receipts(monkeypatch):
    monkeypatch.setenv('MEDLENS_EVIDENCE_SIGNING_KEY','test-only-old-signing-material-32bytes')
    source=SourceDocument(source_id='test')
    provenance.seal_source(source)
    monkeypatch.setenv('MEDLENS_EVIDENCE_SIGNING_KEY','test-only-new-signing-material-32bytes')
    assert not provenance.valid_receipt(source)


def test_short_key_never_silently_falls_back(monkeypatch):
    monkeypatch.setenv('MEDLENS_EVIDENCE_SIGNING_KEY','too-short')
    with pytest.raises(ValueError,match='at least 32'):
        provenance.seal_source(SourceDocument(source_id='test'))


def test_default_is_ephemeral(monkeypatch):
    monkeypatch.delenv('MEDLENS_EVIDENCE_SIGNING_KEY',raising=False)
    assert provenance.signing_mode()=='ephemeral'


def test_shared_receipt_roundtrips_across_independent_processes(monkeypatch):
    import os
    import secrets
    import subprocess
    import sys
    environment={**os.environ,'MEDLENS_EVIDENCE_SIGNING_KEY':secrets.token_hex(32)}
    producer="from backend.models import SourceDocument; from backend.provenance import seal_source; s=SourceDocument(source_id='cross-process',text='fictional'); seal_source(s); print(s.model_dump_json())"
    consumer="import sys; from backend.models import SourceDocument; from backend.provenance import valid_receipt; s=SourceDocument.model_validate_json(sys.stdin.read()); sys.exit(0 if valid_receipt(s) else 1)"
    receipt=subprocess.check_output([sys.executable,'-c',producer],env=environment,timeout=10)
    assert subprocess.run([sys.executable,'-c',consumer],input=receipt,env=environment,timeout=10).returncode==0
    environment['MEDLENS_EVIDENCE_SIGNING_KEY']=secrets.token_hex(32)
    assert subprocess.run([sys.executable,'-c',consumer],input=receipt,env=environment,timeout=10).returncode==1
