#!/usr/bin/env python3
"""Generate clearly-labelled synthetic examples for all three Barekat AI modules.

These records are software test fixtures, not biological truth and not suitable
for clinical training, diagnostic validation, or estimating clinical accuracy.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "genomics" / "synthetic"

RARE_GENES = ["CFTR", "PAH", "HBB", "GALT", "SMN1", "MECP2", "LDLR", "FBN1"]
CANCER_GENES = ["EGFR", "BRAF", "KRAS", "ERBB2", "BRCA1", "BRCA2", "PIK3CA", "TP53"]
PGX_GENES = ["CYP2C19", "CYP2D6", "CYP2C9", "DPYD", "TPMT", "NUDT15", "SLCO1B1"]

def build_cases(n: int, seed: int) -> list[dict]:
    rng = np.random.default_rng(seed)
    cases: list[dict] = []
    modules = (["rare_disease"] * (n // 3) + ["oncology"] * (n // 3) + ["pharmacogenomics"] * (n - 2 * (n // 3)))
    rng.shuffle(modules)
    for i, module in enumerate(modules):
        if module == "rare_disease":
            gene = str(rng.choice(RARE_GENES))
            terms = rng.choice(["HP:0001250", "HP:0001251", "HP:0001508", "HP:0001626"], size=int(rng.integers(1, 4)), replace=False).tolist()
            label = str(rng.choice(["synthetic_candidate", "synthetic_low_priority"], p=[0.35, 0.65]))
            features = {"inheritance_consistent": int(rng.integers(0, 2)), "phenotype_overlap": round(float(rng.uniform(0, 1)), 4), "population_af": round(float(10 ** rng.uniform(-6, -1)), 8), "consequence_score": round(float(rng.uniform(0, 1)), 4)}
        elif module == "oncology":
            gene = str(rng.choice(CANCER_GENES))
            terms = [str(rng.choice(["lung_adenocarcinoma", "breast_carcinoma", "colorectal_carcinoma", "melanoma"]))]
            label = str(rng.choice(["synthetic_actionable", "synthetic_uncertain", "synthetic_no_evidence"], p=[0.25, 0.35, 0.40]))
            features = {"tumor_type_match": int(rng.integers(0, 2)), "evidence_level": int(rng.integers(1, 5)), "somatic_status": str(rng.choice(["somatic", "unknown"])), "variant_allele_fraction": round(float(rng.uniform(0.01, 0.9)), 4)}
        else:
            gene = str(rng.choice(PGX_GENES))
            terms = [str(rng.choice(["normal_metabolizer", "intermediate_metabolizer", "poor_metabolizer", "rapid_metabolizer"]))]
            label = str(rng.choice(["synthetic_reference", "synthetic_altered_function", "synthetic_unknown"], p=[0.4, 0.4, 0.2]))
            features = {"star_allele_count": int(rng.integers(1, 4)), "function_score": round(float(rng.uniform(0, 2)), 4), "guideline_level": str(rng.choice(["A", "B", "C", "D"]))}
        cases.append({
            "case_id": f"SYN-{i+1:06d}", "module": module, "gene": gene,
            "phenotype_or_context": terms, "features": features, "synthetic_label": label,
            "data_origin": "synthetic", "clinical_use": False,
        })
    return cases

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-n", "--samples", type=int, default=900)
    parser.add_argument("--seed", type=int, default=20261214)
    args = parser.parse_args()
    if args.samples < 30:
        parser.error("--samples must be at least 30")
    OUT.mkdir(parents=True, exist_ok=True)
    cases = build_cases(args.samples, args.seed)
    target = OUT / "integrated_synthetic_cases.jsonl"
    with target.open("w", encoding="utf-8") as f:
        for case in cases:
            f.write(json.dumps(case, ensure_ascii=False) + "\n")
    summary = {
        "schema_version": "1.0", "seed": args.seed, "n_samples": len(cases),
        "counts_by_module": {m: sum(c["module"] == m for c in cases) for m in ("rare_disease", "oncology", "pharmacogenomics")},
        "labels_are_synthetic_only": True, "training_for_clinical_claims_allowed": False,
        "output": str(target.relative_to(ROOT)),
    }
    (OUT / "synthetic_manifest.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
