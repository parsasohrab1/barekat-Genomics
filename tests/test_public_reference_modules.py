"""Connection tests for the pinned public reference excerpts.

The committed metric file is an analytical concordance run. It is not a
laboratory sign-off and it is not a diagnostic-performance claim.
"""

import json
from pathlib import Path

from barekat_genomics.knowledge.public_refs import (
    assess_rare,
    iter_clinvar_expert,
    load_allele_catalog,
    load_civic,
    load_clingen,
    load_clinpgx_annotations,
    load_hpo_terms,
    resolve_pgx,
)
from barekat_genomics.modules.reference_evaluation import (
    evaluate_oncology,
    evaluate_pharmacogenomics,
    evaluate_rare_disease,
)

ROOT = Path(__file__).resolve().parents[1]
EXCERPTS = ROOT / "data" / "reference" / "excerpts"
EVIDENCE = ROOT / "data" / "validation" / "public_reference_run.json"


def test_six_sources_are_connected_in_the_evidence_record():
    payload = json.loads(EVIDENCE.read_text(encoding="utf-8"))
    ids = {record["id"] for record in payload["sources"]}
    assert ids == {"clinvar", "clingen", "hpo", "civic", "clinpgx", "allele_catalog"}
    assert payload["trl5_attained"] is False
    assert payload["laboratory_owner_acceptance"]["status"] == "not_signed"
    modules = {item["module"] for item in payload["modules"]}
    assert modules == {"rare_disease", "oncology", "pharmacogenomics"}
    for item in payload["modules"]:
        for value in item["metrics"].values():
            assert value is None or 0.0 <= value <= 1.0


def test_rare_disease_module_uses_clingen_and_hpo_against_clinvar():
    clingen = load_clingen(EXCERPTS / "clingen_gene_validity.csv")
    hpo_by_gene, _by_hpo = load_hpo_terms(EXCERPTS / "hpo_phenotype_to_genes.excerpt.txt")
    rows = list(iter_clinvar_expert(EXCERPTS / "clinvar_expert_grch38.tsv"))
    result = evaluate_rare_disease(rows, clingen, hpo_by_gene)
    assert result["sources"] == ["ClinVar", "ClinGen", "HPO"]
    assert result["counts"]["tp"] + result["counts"]["fn"] > 0
    gene = rows[0]["GeneSymbol"]
    assessment = assess_rare(gene, clingen, hpo_by_gene)
    assert assessment.gene == gene
    assert isinstance(assessment.clingen_supported, bool)


def test_oncology_module_reads_civic_release():
    records = load_civic(EXCERPTS / "01-Dec-2026-ClinicalEvidenceSummaries.tsv")
    assert any(row.gene == "JAK2" and row.evidence_id == "1" for row in records)
    result = evaluate_oncology(records)
    assert result["sources"] == ["CIViC"]
    assert result["counts"]["heldout_items"] > 0
    assert result["metrics"]["heldout_profile_coverage"] is not None


def test_pharmacogenomics_module_joins_catalog_and_clinpgx():
    catalog = load_allele_catalog(EXCERPTS / "alleles")
    annotations = load_clinpgx_annotations(EXCERPTS / "clinpgx_clinical_annotations.zip")
    assert "*2" in catalog["CYP2C19"]["alleles"]
    resolution = resolve_pgx("CYP2C19", "*2", catalog, annotations)
    assert resolution.in_allele_catalog is True
    result = evaluate_pharmacogenomics(annotations, catalog)
    assert result["metrics"]["allele_resolution_rate"] is not None
    assert result["counts"]["alleles_resolved"] > 0
