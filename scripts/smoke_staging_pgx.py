"""Exercise the simulated staging stack from the dashboard."""

import json
import os
import re
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from time import monotonic
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright


SYNTHETIC_FASTQ = b"@synthetic-read\nACGT\n+\nIIII\n"


def run_smoke_test(page, *, evidence_path=None):
    start = monotonic()
    started_at = datetime.now(timezone.utc)
    suffix = uuid4().hex[:12]
    patient_id = f"PGX-SMOKE-P-{suffix}"
    sample_id = f"PGX-SMOKE-S-{suffix}"

    page.goto("/patients")
    page.get_by_placeholder("user@barekat.local").fill(os.environ["STAGING_SMOKE_EMAIL"])
    page.locator('input[type="password"]').fill(os.environ["STAGING_SMOKE_PASSWORD"])
    page.get_by_role("button", name="Sign in", exact=True).click()

    page.get_by_role("button", name="New patient").click()
    page.locator("form input[required]").fill(patient_id)
    page.get_by_role("button", name="Register patient").click()
    expect(page.get_by_role("cell", name=patient_id, exact=True)).to_be_visible()

    page.goto("/samples")
    page.get_by_role("button", name="Upload sample").click()
    page.locator("form select[required]").select_option(label=patient_id)
    page.get_by_placeholder("S-2024-0001").fill(sample_id)
    page.locator('input[type="file"]').set_input_files({
        "name": "synthetic.fastq",
        "mimeType": "text/plain",
        "buffer": SYNTHETIC_FASTQ,
    })
    page.get_by_role("button", name="Upload", exact=True).click()
    expect(page.get_by_role("cell", name=sample_id, exact=True)).to_be_visible()

    page.goto("/pipeline")
    page.get_by_role("button", name="Run pipeline").click()
    page.get_by_role("combobox").filter(
        has=page.locator('option[value="pharmacogenomics"]'),
    ).select_option("pharmacogenomics")
    page.get_by_role("combobox").filter(
        has=page.locator("option").filter(has_text=sample_id),
    ).select_option(label=f"{sample_id} ({patient_id})")
    expect(page.get_by_role("checkbox", name="Run through the Celery queue")).to_be_checked()

    with page.expect_response("**/api/v1/pipeline/run?sync=false") as submitted:
        page.get_by_role("button", name="Start processing").click()
    response = submitted.value
    assert response.status == 202, response.text()
    job = response.json()
    assert job["backend"] == "celery", job
    assert job["celery_queue"] == "default", job

    job_card = page.locator(".stat-card").filter(has_text=f"Sample: {sample_id}")
    terminal_status = job_card.get_by_text("Completed", exact=True).or_(
        job_card.get_by_text("Error", exact=True),
    )
    expect(terminal_status).to_be_visible(timeout=90_000)
    assert terminal_status.inner_text() == "Completed", job_card.inner_text()

    page.goto("/reports")
    report_card = page.locator(".stat-card").filter(has_text=f"Patient: {patient_id}")
    with page.expect_response(re.compile(r"/api/v1/reports/[0-9a-f-]+$")) as opened:
        report_card.get_by_role("link", name="View").click()
    response = opened.value
    assert response.ok, response.text()
    report = response.json()
    provenance = report["clinical_content"]["run_provenance"]
    assert provenance["run_id"] == job["id"], provenance
    assert provenance["pipeline_mode"] == "simulated", provenance
    rules_version = provenance["rules_version"]
    assert rules_version, provenance
    fixture = os.getenv("STAGING_SMOKE_REFERENCE_FILE")
    if fixture:
        digest = sha256(Path(fixture).read_bytes()).hexdigest()
        assert {"name": "dbSNP", "version": f"sha256:{digest}"} in provenance["references"]
    expect(page.get_by_role("heading", name="Report pharmacogenomic", exact=True)).to_be_visible()
    expect(page.get_by_text("Executive summary", exact=True)).to_be_visible()

    panel = page.get_by_role("region", name="Report provenance")
    expect(panel.get_by_text(job["id"], exact=True)).to_be_visible()
    expect(panel.get_by_text("Simulated", exact=True)).to_be_visible()
    expect(panel.get_by_text(rules_version, exact=True)).to_be_visible()
    if fixture:
        expect(panel.get_by_text(f"dbSNP · sha256:{digest}", exact=True)).to_be_visible()
    expect(page.get_by_text(
        "Awaiting geneticist review", exact=True,
    ).or_(page.get_by_text("Ready for final approval", exact=True))).to_be_visible()

    # Emulate the payload of a report created before provenance was introduced.
    legacy_report = {
        **report,
        "clinical_content": {
            key: value for key, value in report["clinical_content"].items()
            if key != "run_provenance"
        },
    }
    page.route(f"**/api/v1/reports/{report['id']}", lambda route: route.fulfill(json=legacy_report))
    page.reload()
    expect(page.get_by_text("Executive summary", exact=True)).to_be_visible()
    expect(panel.get_by_text("Not recorded", exact=True)).to_have_count(4)

    # Supply a failed response to verify the error UI regardless of simulated QC.
    def show_failed_job(route):
        route.fulfill(json=[{
            **job,
            "sample_label": sample_id,
            "status": "failed",
            "error_message": "Synthetic smoke test: processing failed",
        }])

    page.route("**/api/v1/pipeline/jobs", show_failed_job)
    page.goto("/pipeline")
    expect(job_card.get_by_text("Error", exact=True)).to_be_visible()
    expect(job_card.get_by_text("Synthetic smoke test: processing failed")).to_be_visible()

    if evidence_path is not None:
        images = dict(
            entry.split("=", 1)
            for entry in os.environ["STAGING_SMOKE_CONTAINER_IMAGES"].splitlines()
        )
        evidence = {
            "schema_version": "1.0",
            "evidence_type": "engineering_smoke_test",
            "module": "pharmacogenomics",
            "result": "passed",
            "started_at_utc": started_at.isoformat(),
            "duration_seconds": round(monotonic() - start, 3),
            "repository_commit": os.environ["STAGING_SMOKE_COMMIT"],
            "workflow_run_id": os.getenv("GITHUB_RUN_ID"),
            "environment": {
                "type": "isolated_staging_ci",
                "container_image_ids": images,
                "witnessed_acceptance": False,
            },
            "input": {
                "dataset_id": "pgx-staging-single-synthetic-fastq",
                "data_origin": "synthetic",
                "sha256": sha256(SYNTHETIC_FASTQ).hexdigest(),
                "sample_count": 1,
            },
            "output": {
                "run_id": provenance["run_id"],
                "pipeline_mode": provenance["pipeline_mode"],
                "rules_version": rules_version,
                "references": provenance["references"],
                "genome_build": (report["clinical_content"].get("metadata") or {}).get("genome_build"),
                "review_status": report["status"],
                "report_count": 1,
            },
            "checks": {
                "celery_worker_sample_to_report": "passed",
                "report_provenance_display": "passed",
                "legacy_report_display_with_fixture_response": "passed",
                "failed_job_display_with_fixture_response": "passed",
            },
        }
        evidence_path.parent.mkdir(parents=True, exist_ok=True)
        evidence_path.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=os.getenv("STAGING_SMOKE_BROWSER_CHANNEL") or None)
        page = browser.new_page(base_url=os.getenv("STAGING_SMOKE_URL", "http://localhost:8000"))
        output = os.getenv("STAGING_SMOKE_EVIDENCE_FILE")
        run_smoke_test(page, evidence_path=Path(output) if output else None)
        browser.close()
