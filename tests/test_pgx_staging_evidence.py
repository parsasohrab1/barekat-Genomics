"""Regression tests for staging evidence validation."""

from copy import deepcopy

from scripts.validate_pgx_staging_evidence import validate_evidence


def valid_record():
    return {
        "schema_version": "1.0",
        "evidence_type": "engineering_smoke_test",
        "module": "pharmacogenomics",
        "result": "passed",
        "repository_commit": "a" * 40,
        "started_at_utc": "2026-01-01T00:00:00+00:00",
        "duration_seconds": 1.5,
        "environment": {
            "type": "isolated_staging_ci",
            "witnessed_acceptance": False,
            "container_image_ids": {
                name: "sha256:" + "a" * 64
                for name in ("api", "worker", "postgres", "redis", "minio")
            },
        },
        "input": {"data_origin": "synthetic", "sha256": "b" * 64, "sample_count": 1},
        "output": {
            "run_id": "00000000-0000-0000-0000-000000000001",
            "pipeline_mode": "simulated",
            "rules_version": "1",
            "report_count": 1,
            "references": [{"name": "dbSNP", "version": None}],
        },
        "checks": dict.fromkeys((
            "celery_worker_sample_to_report",
            "report_provenance_display",
            "legacy_report_display_with_fixture_response",
            "failed_job_display_with_fixture_response",
        ), "passed"),
    }


def test_valid_evidence():
    assert validate_evidence(valid_record()) == []


def test_rejects_missing_worker_image_and_failed_check():
    record = deepcopy(valid_record())
    del record["environment"]["container_image_ids"]["worker"]
    record["checks"]["report_provenance_display"] = "failed"
    errors = validate_evidence(record)
    assert "Invalid container image IDs" in errors
    assert "Check did not pass: report_provenance_display" in errors


def test_rejects_clinical_claim_and_invalid_identifiers():
    record = valid_record()
    record["environment"]["witnessed_acceptance"] = True
    record["repository_commit"] = "unknown"
    record["output"]["run_id"] = "unknown"
    errors = validate_evidence(record)
    assert "Unexpected witnessed acceptance" in errors
    assert "Invalid repository_commit" in errors
    assert "Invalid run_id" in errors

def test_rejects_malformed_sections_and_nonfinite_duration():
    for section in ("environment", "input", "output", "checks"):
        record = valid_record()
        record[section] = []
        assert "environment, input, output and checks must be objects" in validate_evidence(record)
    record = valid_record()
    record["duration_seconds"] = float("nan")
    assert "Invalid duration_seconds" in validate_evidence(record)
    assert validate_evidence(None) == ["Evidence must be a JSON object"]


def test_rejects_invalid_reference_metadata_and_boolean_counts():
    record = valid_record()
    record["output"]["references"] = [None, {"name": "", "version": 42}]
    record["output"]["report_count"] = True
    record["input"]["sample_count"] = True
    errors = validate_evidence(record)
    assert "Invalid reference entry" in errors
    assert "Invalid reference name" in errors
    assert "Invalid reference version" in errors
    assert "Expected one report" in errors
    assert "Expected one sample" in errors
