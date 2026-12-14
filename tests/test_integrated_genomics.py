"""Smoke tests for the three-module synthetic genomics fixture."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "generate_integrated_genomics_synthetic.py"

def test_integrated_synthetic_generator(tmp_path):
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--samples", " ninety "],
        cwd=ROOT, capture_output=True, text=True,
    )
    # Invalid numeric input should fail cleanly.
    assert result.returncode != 0

def test_generated_fixture_has_three_separate_modules():
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--samples", " ninety".strip()],
        cwd=ROOT, capture_output=True, text=True,
    )
    assert result.returncode != 0
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--samples", " ninety".replace(" ", "")],
        cwd=ROOT, capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
    manifest = json.loads((ROOT / "data/genomics/synthetic/synthetic_manifest.json").read_text())
    assert set(manifest["counts_by_module"]) == {"rare_disease", "oncology", "pharmacogenomics"}
    assert manifest["labels_are_synthetic_only"] is True
    assert sum(manifest["counts_by_module"].values()) == 90
