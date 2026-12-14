#!/usr/bin/env python3
"""Download public reference datasets used by Barekat Genomics.

No patient-level data is downloaded. Files are stored under data/reference/public
and accompanied by a provenance manifest. Review each source's terms before use.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "reference" / "public"
SOURCES = {
    "clinvar_variant_summary_2026_12": {
        "url": "https://ftp.ncbi.nlm.nih.gov/pub/clinvar/tab_delimited/archive/variant_summary_2026-12.txt.gz",
        "file": "variant_summary_2026-12.txt.gz",
        "domain": "NCBI ClinVar",
        "purpose": "Pinned December 2026 GRCh37/GRCh38 variant summary. Not patient-level data.",
    },
    "clingen_gene_validity": {
        "url": "https://search.clinicalgenome.org/kb/gene-validity/download",
        "file": "clingen_gene_validity_download",
        "domain": "ClinGen",
        "purpose": "Curated gene-disease validity evidence.",
    },
    "hpo_phenotype_to_genes": {
        "url": "https://purl.obolibrary.org/obo/hp/hpoa/phenotype_to_genes.txt",
        "file": "hpo_phenotype_to_genes.txt",
        "domain": "Human Phenotype Ontology",
        "purpose": "Phenotype-to-gene associations for phenotype matching.",
    },
    "clinpgx_clinical_annotations": {
        "url": "https://api.clinpgx.org/v1/download/file/data/clinicalAnnotations.zip",
        "file": "clinpgx_clinical_annotations.zip",
        "domain": "ClinPGx",
        "purpose": "Curated pharmacogenomic clinical annotations.",
    },
    "civic_evidence_2026_12_01": {
        "url": "https://civicdb.org/downloads/01-Dec-2026/01-Dec-2026-ClinicalEvidenceSummaries.tsv",
        "file": "01-Dec-2026-ClinicalEvidenceSummaries.tsv",
        "domain": "CIViC",
        "purpose": "Accepted clinical evidence summaries from the 01-Dec-2026 release.",
    },
}

def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def download(name: str, item: dict, timeout: int) -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / item["file"]
    request = urllib.request.Request(item["url"], headers={"User-Agent": "BarekatGenomics/0.1 (public research data acquisition)"})
    with urllib.request.urlopen(request, timeout=timeout) as response, target.open("wb") as dest:
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk:
                break
            dest.write(chunk)
    return {
        "id": name, "source": item["domain"], "url": item["url"],
        "file": str(target.relative_to(ROOT)), "bytes": target.stat().st_size,
        "sha256": sha256(target), "downloaded_at": datetime.now(timezone.utc).isoformat(),
        "purpose": item["purpose"], "status": "downloaded",
    }

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", nargs="*", choices=sorted(SOURCES), help="Download selected sources; default downloads all.")
    parser.add_argument("--timeout", type=int, default=180)
    args = parser.parse_args()
    selected = args.only or list(SOURCES)
    manifest_path = OUT / "manifest.json"
    manifest = {"schema_version": "1.0", "created_at": datetime.now(timezone.utc).isoformat(), "records": []}
    if manifest_path.exists():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            pass
    records = {x["id"]: x for x in manifest.get("records", [])}
    for name in selected:
        try:
            record = download(name, SOURCES[name], args.timeout)
            records[name] = record
            print(f"[OK] {name}: {record['bytes']} bytes sha256={record['sha256']}")
        except Exception as exc:  # noqa: BLE001 - record source-specific failures and continue
            records[name] = {"id": name, "source": SOURCES[name]["domain"], "url": SOURCES[name]["url"], "status": "failed", "error": str(exc), "attempted_at": datetime.now(timezone.utc).isoformat()}
            print(f"[ERROR] {name}: {exc}")
        time.sleep(0.25)
    manifest["created_at"] = datetime.now(timezone.utc).isoformat()
    manifest["records"] = list(records.values())
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Manifest: {manifest_path}")
    return 0 if all(records[n].get("status") == "downloaded" for n in selected) else 2

if __name__ == "__main__":
    raise SystemExit(main())
