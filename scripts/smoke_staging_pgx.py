"""Exercise the simulated staging stack from the dashboard."""

import os
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright


def run_smoke_test(page):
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
        "buffer": b"@synthetic-read\nACGT\n+\nIIII\n",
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
    report_card.get_by_role("link", name="View").click()
    expect(page.get_by_role("heading", name="Report pharmacogenomic", exact=True)).to_be_visible()
    expect(page.get_by_text("Executive summary", exact=True)).to_be_visible()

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


if __name__ == "__main__":
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=os.getenv("STAGING_SMOKE_BROWSER_CHANNEL") or None)
        page = browser.new_page(base_url=os.getenv("STAGING_SMOKE_URL", "http://localhost:8000"))
        run_smoke_test(page)
        browser.close()
