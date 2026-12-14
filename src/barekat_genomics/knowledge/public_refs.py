"""Parsers for pinned public reference releases.

These loaders read files that were downloaded from ClinVar, ClinGen, HPO,
CIViC, ClinPGx, and the ClinPGx/PharmCAT allele catalog. They do not assign
a diagnostic label. Callers must keep the source release and checksum with
every result.
"""

from __future__ import annotations

import csv
import gzip
import json
import re
import zipfile
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

CLINGEN_SUPPORT = {"definitive", "strong", "moderate"}
STAR_TOKEN = re.compile(r"([A-Za-z][A-Za-z0-9-]*)?\*(\d+[A-Z]?)")
GENE_TOKEN = re.compile(r"^[A-Z][A-Z0-9-]{1,14}$")


@dataclass
class RareAssessment:
    gene: str
    clingen_classification: str | None
    clingen_supported: bool
    hpo_term_count: int
    sources: list[str] = field(default_factory=lambda: ["ClinGen", "HPO"])


@dataclass
class CivicEvidence:
    evidence_id: str
    molecular_profile: str
    gene: str
    disease: str
    therapies: str
    evidence_direction: str
    evidence_level: str
    evidence_type: str


@dataclass
class PgxResolution:
    gene: str
    allele: str
    in_allele_catalog: bool
    catalog_version: str | None
    annotation_ids: list[str]
    evidence_levels: list[str]
    sources: list[str]


def _open_text(path: Path):
    if str(path).endswith(".gz"):
        return gzip.open(path, "rt", encoding="utf-8", errors="replace", newline="")
    return path.open("r", encoding="utf-8", errors="replace", newline="")


def load_clingen(path: Path) -> dict[str, str]:
    """Gene symbol -> strongest ClinGen validity classification in the file."""
    rank = {
        "definitive": 6,
        "strong": 5,
        "moderate": 4,
        "limited": 3,
        "disputed": 2,
        "refuted": 1,
        "no known disease relationship": 0,
    }
    best: dict[str, str] = {}
    best_rank: dict[str, int] = {}
    with path.open("r", encoding="utf-8", errors="replace", newline="") as handle:
        rows = csv.reader(handle)
        header = None
        for row in rows:
            if not row or not row[0] or row[0].startswith("+"):
                continue
            if row[0].strip('"') in {"CLINGEN GENE DISEASE VALIDITY CURATIONS", "FILE CREATED: 2026-12-14"} or row[0].startswith("FILE CREATED") or row[0].startswith("WEBPAGE"):
                continue
            if header is None:
                if row[0].strip().upper() == "GENE SYMBOL":
                    header = [cell.strip() for cell in row]
                continue
            record = dict(zip(header, row))
            gene = record.get("GENE SYMBOL", "").strip()
            label = record.get("CLASSIFICATION", "").strip()
            if not gene or not label:
                continue
            score = rank.get(label.lower(), -1)
            if score >= best_rank.get(gene, -1):
                best[gene] = label
                best_rank[gene] = score
    return best


def clingen_version(path: Path) -> str | None:
    with path.open("r", encoding="utf-8", errors="replace") as handle:
        for _ in range(6):
            line = handle.readline()
            if "FILE CREATED" in line:
                return line.split("FILE CREATED:", 1)[-1].strip().strip('"').strip(",")
    return None


def load_hpo_terms(path: Path) -> tuple[dict[str, set[str]], dict[str, set[str]]]:
    """Return (gene -> HPO ids, HPO id -> genes)."""
    by_gene: dict[str, set[str]] = defaultdict(set)
    by_hpo: dict[str, set[str]] = defaultdict(set)
    with _open_text(path) as handle:
        header = handle.readline().rstrip("\n").split("\t")
        idx = {name: i for i, name in enumerate(header)}
        for line in handle:
            if not line.strip() or line.startswith("#"):
                continue
            parts = line.rstrip("\n").split("\t")
            if len(parts) <= max(idx.get("hpo_id", 0), idx.get("gene_symbol", 3)):
                continue
            hpo_id = parts[idx["hpo_id"]]
            gene = parts[idx["gene_symbol"]]
            if not gene or gene == "-":
                continue
            by_gene[gene].add(hpo_id)
            by_hpo[hpo_id].add(gene)
    return by_gene, by_hpo


def iter_clinvar_expert(path: Path):
    """Yield GRCh38 expert-panel or practice-guideline rows as dicts."""
    with _open_text(path) as handle:
        header = None
        for line in handle:
            if not line.strip():
                continue
            parts = line.rstrip("\n").split("\t")
            if header is None:
                if "ClinicalSignificance" in parts and "ReviewStatus" in parts:
                    header = parts
                continue
            if len(parts) < len(header):
                continue
            row = dict(zip(header, parts))
            if row.get("Assembly") != "GRCh38":
                continue
            review = (row.get("ReviewStatus") or "").lower()
            if "expert panel" not in review and "practice guideline" not in review:
                continue
            gene = (row.get("GeneSymbol") or "").strip()
            if not gene or gene == "-":
                continue
            yield row


def clinvar_class(significance: str) -> str | None:
    label = (significance or "").strip().lower()
    if label in {"pathogenic", "likely pathogenic", "pathogenic/likely pathogenic"}:
        return "pathogenic"
    if label in {"benign", "likely benign", "benign/likely benign"}:
        return "benign"
    return None


def profile_gene(molecular_profile: str) -> str | None:
    token = (molecular_profile or "").split()
    if not token:
        return None
    gene = token[0].strip()
    if GENE_TOKEN.match(gene):
        return gene
    return None


def load_civic(path: Path) -> list[CivicEvidence]:
    records: list[CivicEvidence] = []
    with path.open("r", encoding="utf-8", errors="replace", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        for row in reader:
            profile = row.get("molecular_profile") or ""
            gene = profile_gene(profile)
            if not gene:
                continue
            records.append(
                CivicEvidence(
                    evidence_id=str(row.get("evidence_id") or ""),
                    molecular_profile=profile,
                    gene=gene,
                    disease=row.get("disease") or "",
                    therapies=row.get("therapies") or "",
                    evidence_direction=row.get("evidence_direction") or "",
                    evidence_level=row.get("evidence_level") or "",
                    evidence_type=row.get("evidence_type") or "",
                )
            )
    return records


def load_clinpgx_annotations(path: Path) -> list[dict[str, str]]:
    if path.suffix == ".zip":
        with zipfile.ZipFile(path) as archive:
            text = archive.read("clinical_annotations.tsv").decode("utf-8", errors="replace")
        rows = list(csv.DictReader(text.splitlines(), delimiter="\t"))
        return rows
    with path.open("r", encoding="utf-8", errors="replace", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def clinpgx_created(path: Path) -> str | None:
    if path.suffix != ".zip":
        return None
    with zipfile.ZipFile(path) as archive:
        for name in archive.namelist():
            if name.startswith("CREATED_"):
                return archive.read(name).decode("utf-8", errors="replace").strip()
    return None


def load_allele_catalog(directory: Path) -> dict[str, dict]:
    """Gene -> {version, alleles: set of star names} from PharmCAT/ClinPGx JSON."""
    catalog: dict[str, dict] = {}
    for path in sorted(directory.glob("*_translation.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        gene = payload.get("gene") or path.name.split("_", 1)[0]
        names = {item.get("name") for item in payload.get("namedAlleles") or [] if item.get("name")}
        catalog[gene] = {
            "version": payload.get("version"),
            "source": payload.get("source"),
            "genome_build": payload.get("genomeBuild"),
            "alleles": names,
            "file": path.name,
        }
    return catalog


def assess_rare(gene: str, clingen: dict[str, str], hpo_by_gene: dict[str, set[str]]) -> RareAssessment:
    label = clingen.get(gene)
    return RareAssessment(
        gene=gene,
        clingen_classification=label,
        clingen_supported=bool(label and label.lower() in CLINGEN_SUPPORT),
        hpo_term_count=len(hpo_by_gene.get(gene, ())),
    )


def civic_index(records: list[CivicEvidence]) -> dict[tuple[str, str], list[CivicEvidence]]:
    index: dict[tuple[str, str], list[CivicEvidence]] = defaultdict(list)
    for record in records:
        index[(record.gene, record.molecular_profile)].append(record)
    return index


def resolve_pgx(
    gene: str,
    allele: str,
    catalog: dict[str, dict],
    annotations: list[dict[str, str]],
) -> PgxResolution:
    entry = catalog.get(gene)
    known = bool(entry and allele in entry["alleles"])
    ids: list[str] = []
    levels: list[str] = []
    needle = f"{gene}{allele}" if allele.startswith("*") else allele
    for row in annotations:
        if (row.get("Gene") or "") != gene:
            continue
        haplotypes = row.get("Variant/Haplotypes") or ""
        if needle in haplotypes or allele in haplotypes.split(","):
            ids.append(row.get("Clinical Annotation ID") or "")
            levels.append(row.get("Level of Evidence") or "")
    return PgxResolution(
        gene=gene,
        allele=allele,
        in_allele_catalog=known,
        catalog_version=None if entry is None else entry.get("version"),
        annotation_ids=ids,
        evidence_levels=levels,
        sources=["ClinPGx", "PharmCAT allele catalog"],
    )


def star_mentions(annotations: list[dict[str, str]]) -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    for row in annotations:
        gene = (row.get("Gene") or "").strip()
        text = row.get("Variant/Haplotypes") or ""
        for match in STAR_TOKEN.finditer(text):
            named_gene = match.group(1) or gene
            allele = f"*{match.group(2)}"
            if named_gene:
                found.append((named_gene, allele))
    return found
