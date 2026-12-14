"""Module-specific metrics on public reference releases.

The numbers are cross-source analytical concordance. They are not clinical
sensitivity, not IVD performance, and not evidence that TRL 5 has been reached.
"""

from __future__ import annotations

from collections import defaultdict

from barekat_genomics.knowledge.public_refs import (
    CivicEvidence,
    assess_rare,
    civic_index,
    clinvar_class,
    resolve_pgx,
    star_mentions,
)


def _safe_div(numerator: int, denominator: int) -> float | None:
    if denominator == 0:
        return None
    return round(numerator / denominator, 4)


def evaluate_rare_disease(clinvar_rows, clingen: dict[str, str], hpo_by_gene: dict[str, set[str]]) -> dict:
    """ClinVar expert labels are the reference. ClinGen and HPO are the module inputs."""
    tp = fp = tn = fn = 0
    pathogenic_genes: set[str] = set()
    hpo_covered = 0
    for row in clinvar_rows:
        label = clinvar_class(row.get("ClinicalSignificance") or "")
        if label is None:
            continue
        gene = row["GeneSymbol"]
        assessment = assess_rare(gene, clingen, hpo_by_gene)
        predicted = assessment.clingen_supported
        if label == "pathogenic":
            pathogenic_genes.add(gene)
            if predicted:
                tp += 1
            else:
                fn += 1
        else:
            if predicted:
                fp += 1
            else:
                tn += 1
    for gene in pathogenic_genes:
        if hpo_by_gene.get(gene):
            hpo_covered += 1
    precision = _safe_div(tp, tp + fp)
    recall = _safe_div(tp, tp + fn)
    f1 = None
    if precision is not None and recall is not None and (precision + recall) > 0:
        f1 = round(2 * precision * recall / (precision + recall), 4)
    return {
        "module": "rare_disease",
        "task": "clinvar_expert_panel_vs_clingen_support",
        "claim_boundary": "analytical_concordance_not_diagnostic_performance",
        "sources": ["ClinVar", "ClinGen", "HPO"],
        "counts": {"tp": tp, "fp": fp, "tn": tn, "fn": fn, "pathogenic_genes": len(pathogenic_genes)},
        "metrics": {
            "precision": precision,
            "recall": recall,
            "f1": f1,
            "hpo_term_coverage": _safe_div(hpo_covered, len(pathogenic_genes)),
        },
    }


def _held_out(evidence_id: str) -> bool:
    try:
        return int(evidence_id) % 10 < 3
    except ValueError:
        return False


def evaluate_oncology(records: list[CivicEvidence]) -> dict:
    """Held-out CIViC evidence items scored against the complementary release slice."""
    train = [row for row in records if not _held_out(row.evidence_id)]
    held = [row for row in records if _held_out(row.evidence_id)]
    index = civic_index(train)
    covered = 0
    comparable = 0
    agreed = 0
    for row in held:
        indexed = index.get((row.gene, row.molecular_profile))
        if not indexed:
            continue
        covered += 1
        therapies = {part.strip() for part in row.therapies.split(";") if part.strip()}
        if not therapies:
            continue
        for previous in indexed:
            previous_therapies = {part.strip() for part in previous.therapies.split(";") if part.strip()}
            if therapies & previous_therapies:
                comparable += 1
                if previous.evidence_direction == row.evidence_direction:
                    agreed += 1
                break
    return {
        "module": "oncology",
        "task": "civic_heldout_direction_agreement",
        "claim_boundary": "evidence_consistency_not_treatment_recommendation",
        "sources": ["CIViC"],
        "split": "evidence_id % 10 < 3 held out; fixed before scoring",
        "counts": {
            "train_items": len(train),
            "heldout_items": len(held),
            "profiles_covered": covered,
            "therapy_comparisons": comparable,
            "direction_agreements": agreed,
        },
        "metrics": {
            "heldout_profile_coverage": _safe_div(covered, len(held)),
            "therapy_direction_agreement": _safe_div(agreed, comparable),
        },
    }


def evaluate_pharmacogenomics(annotations: list[dict[str, str]], catalog: dict[str, dict]) -> dict:
    """ClinPGx star-allele mentions checked against the versioned allele catalog."""
    mentions = star_mentions(annotations)
    in_catalog_gene = 0
    resolved = 0
    cited = 0
    seen: set[tuple[str, str]] = set()
    for gene, allele in mentions:
        key = (gene, allele)
        if key in seen:
            continue
        seen.add(key)
        if gene not in catalog:
            continue
        in_catalog_gene += 1
        resolution = resolve_pgx(gene, allele, catalog, annotations)
        if resolution.in_allele_catalog:
            resolved += 1
        if resolution.annotation_ids:
            cited += 1
    return {
        "module": "pharmacogenomics",
        "task": "clinpgx_star_allele_vs_allele_catalog",
        "claim_boundary": "catalog_concordance_not_prescribing_accuracy",
        "sources": ["ClinPGx", "ClinPGx/PharmCAT allele catalog"],
        "pharmvar_direct_download": "pharmvar.org get-download-file returned HTTP 500 on 2026-12-14; allele names come from the versioned PharmCAT/ClinPGx translation files",
        "counts": {
            "unique_star_mentions": len(seen),
            "mentions_for_catalog_genes": in_catalog_gene,
            "alleles_resolved": resolved,
            "annotations_cited": cited,
        },
        "metrics": {
            "allele_resolution_rate": _safe_div(resolved, in_catalog_gene),
            "annotation_citation_rate": _safe_div(cited, in_catalog_gene),
        },
    }
