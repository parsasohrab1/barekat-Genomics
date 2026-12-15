"""Reference-file integrity and operator-supplied release metadata."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit


class ProvenanceError(ValueError):
    """A reference manifest cannot establish the expected file identity."""


def file_digest(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_manifest(directory: Path, files: dict[str, str], *, required: bool) -> dict[str, dict]:
    """Verify every present registered file against a versioned manifest.

    Only fixed, application-owned filenames are accepted. Missing metadata is
    represented explicitly in development; production rejects it.
    """
    manifest_path = directory / "source-manifest.json"
    if not manifest_path.is_file():
        if required:
            raise ProvenanceError("Reference source-manifest.json is required")
        manifest = {"schema_version": 1, "sources": {}}
    else:
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise ProvenanceError("Invalid reference manifest") from exc
    if not isinstance(manifest, dict) or manifest.get("schema_version") != 1:
        raise ProvenanceError("Unsupported reference manifest schema")
    entries = manifest.get("sources")
    if not isinstance(entries, dict) or set(entries) - set(files):
        raise ProvenanceError("Invalid reference sources")
    if required and not entries:
        raise ProvenanceError("Production reference manifest must contain sources")
    result = {}
    for source, filename in files.items():
        path = directory / filename
        entry = entries.get(source)
        if not path.is_file():
            if entry is not None:
                raise ProvenanceError(f"Declared reference is missing: {source}")
            continue
        if path.is_symlink() or path.resolve().parent != directory.resolve():
            raise ProvenanceError(f"Reference must be a regular local file: {source}")
        digest = file_digest(path)
        if entry is None:
            if required:
                raise ProvenanceError(f"Missing reference metadata: {source}")
            result[source] = {"sha256": digest, "verified": False}
            continue
        if not isinstance(entry, dict) or entry.get("file") != filename:
            raise ProvenanceError(f"Invalid reference filename: {source}")
        if entry.get("sha256") != digest:
            raise ProvenanceError(f"Reference checksum mismatch: {source}")
        for field in ("release", "source_url", "retrieved_at", "license"):
            if not isinstance(entry.get(field), str) or not entry[field].strip():
                raise ProvenanceError(f"Missing {field}: {source}")
        if source in {"dbSNP", "ClinVar", "gnomAD", "CADD/SIFT/PolyPhen"}:
            if not isinstance(entry.get("genome_build"), str) or not entry["genome_build"].strip():
                raise ProvenanceError(f"Missing genome_build: {source}")
        elif entry.get("genome_build") is not None and not isinstance(entry["genome_build"], str):
            raise ProvenanceError(f"Invalid genome_build: {source}")
        url = urlsplit(entry["source_url"])
        if url.scheme != "https" or not url.hostname or url.username or url.password or url.query:
            raise ProvenanceError(f"Invalid source URL: {source}")
        try:
            retrieved = datetime.fromisoformat(entry["retrieved_at"].replace("Z", "+00:00"))
        except ValueError as exc:
            raise ProvenanceError(f"Invalid retrieval time: {source}") from exc
        if retrieved.tzinfo is None:
            raise ProvenanceError(f"Retrieval time must include timezone: {source}")
        result[source] = {
            "sha256": digest, "verified": True, "release": entry["release"],
            "source_url": entry["source_url"], "retrieved_at": entry["retrieved_at"],
            "license": entry["license"], "genome_build": entry.get("genome_build"),
        }
    return result
