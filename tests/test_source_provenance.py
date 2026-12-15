"""Integrity checks use temporary, non-clinical files."""
import hashlib
import json

import pytest

from barekat_genomics.core.config import Settings
from barekat_genomics.knowledge.provenance import ProvenanceError, verify_manifest

FILES = {"Example": "example.tsv"}


@pytest.fixture
def bundle(tmp_path):
    payload = b"example\tvalue\n"
    (tmp_path / "example.tsv").write_bytes(payload)
    entry = {
        "file": "example.tsv",
        "sha256": hashlib.sha256(payload).hexdigest(),
        "release": "test-release-1",
        "source_url": "https://example.org/reference",
        "retrieved_at": "2026-01-01T00:00:00Z",
        "license": "test-only",
    }
    manifest = {"schema_version": 1, "sources": {"Example": entry}}
    (tmp_path / "source-manifest.json").write_text(json.dumps(manifest))
    return tmp_path, manifest


def test_verified_and_tamper_detected(bundle):
    directory, _ = bundle
    metadata = verify_manifest(directory, FILES, required=True)
    assert metadata["Example"]["verified"] is True
    assert metadata["Example"]["release"] == "test-release-1"
    (directory / "example.tsv").write_bytes(b"modified")
    with pytest.raises(ProvenanceError, match="checksum mismatch"):
        verify_manifest(directory, FILES, required=True)


@pytest.mark.parametrize("field,value", [
    ("file", "../example.tsv"), ("release", ""), ("source_url", "http://example.org"),
    ("source_url", "https://user:pass@example.org"), ("retrieved_at", "2026-01-01"),
    ("license", None),
])
def test_invalid_metadata_rejected(bundle, field, value):
    directory, manifest = bundle
    manifest["sources"]["Example"][field] = value
    (directory / "source-manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(ProvenanceError):
        verify_manifest(directory, FILES, required=True)


def test_missing_manifest_and_files(bundle):
    directory, _ = bundle
    (directory / "source-manifest.json").unlink()
    with pytest.raises(ProvenanceError):
        verify_manifest(directory, FILES, required=True)
    assert verify_manifest(directory, FILES, required=False)["Example"]["verified"] is False
    (directory / "source-manifest.json").write_text('{"schema_version":1,"sources":{}}')
    with pytest.raises(ProvenanceError):
        verify_manifest(directory, FILES, required=True)


def test_missing_declared_file_and_symlink(bundle):
    directory, _ = bundle
    path = directory / "example.tsv"
    path.unlink()
    with pytest.raises(ProvenanceError, match="missing"):
        verify_manifest(directory, FILES, required=True)
    target = directory / "other.tsv"
    target.write_bytes(b"example\tvalue\n")
    path.symlink_to(target)
    with pytest.raises(ProvenanceError, match="regular local file"):
        verify_manifest(directory, FILES, required=True)


def test_production_security_requires_safe_settings():
    with pytest.raises(ValueError):
        Settings(app_env="production").validate_production_security()
    Settings(app_env="production", auth_enabled=True, audit_log_enabled=True, secret_key="a" * 40,
             encryption_key="b" * 40).validate_production_security()
    with pytest.raises(ValueError):
        Settings(app_env="production", secret_key="a" * 40,
                 encryption_key="b" * 40, auth_enabled=False).validate_production_security()


def test_cache_isolation_and_reference_fingerprint(monkeypatch):
    from barekat_genomics.core.config import get_settings
    from barekat_genomics.pipeline.variant_calling import CalledVariant
    from barekat_genomics.services.annotation_cache_service import (
        AnnotationCacheService, build_cache_key,
    )

    settings = get_settings()
    monkeypatch.setattr(settings, "multi_tenant_enabled", True)
    monkeypatch.setattr(settings, "annotation_cache_enabled", True)
    assert not AnnotationCacheService().enabled
    variant = CalledVariant("chr1", 1, "A", "G", "SNP", 1.0, 1, "rs1")
    assert build_cache_key(variant, reference_fingerprint="a" * 64) != \
        build_cache_key(variant, reference_fingerprint="b" * 64)
