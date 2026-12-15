"""Validate the structure of a synthetic PGx engineering evidence artifact."""

import argparse
import json
import math
import re
from datetime import datetime
from pathlib import Path
from uuid import UUID


def validate_evidence(record: dict) -> list[str]:
    if not isinstance(record, dict):
        return ["Evidence must be a JSON object"]
    errors = []

    def require(condition, message):
        if not condition:
            errors.append(message)

    def is_digest(value):
        return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None

    require(record.get("schema_version") == "1.0", "Unsupported schema_version")
    require(record.get("evidence_type") == "engineering_smoke_test", "Invalid evidence_type")
    require(record.get("module") == "pharmacogenomics", "Invalid module")
    require(record.get("result") == "passed", "Result must be passed")
    commit = record.get("repository_commit")
    require(isinstance(commit, str) and re.fullmatch(r"[0-9a-f]{40}", commit) is not None,
            "Invalid repository_commit")
    try:
        timestamp = datetime.fromisoformat(record.get("started_at_utc", ""))
        require(timestamp.utcoffset() is not None and timestamp.utcoffset().total_seconds() == 0,
                "started_at_utc must be UTC")
    except (TypeError, ValueError):
        errors.append("Invalid started_at_utc")
    duration = record.get("duration_seconds")
    require((type(duration) is int or type(duration) is float and math.isfinite(duration))
            and duration >= 0, "Invalid duration_seconds")
    environment = record.get("environment")
    inputs = record.get("input")
    output = record.get("output")
    checks = record.get("checks")
    if not all(isinstance(item, dict) for item in (environment, inputs, output, checks)):
        return errors + ["environment, input, output and checks must be objects"]
    require(environment.get("type") == "isolated_staging_ci", "Invalid environment type")
    require(environment.get("witnessed_acceptance") is False, "Unexpected witnessed acceptance")
    images = environment.get("container_image_ids")
    require(isinstance(images, dict) and set(images) == {"api", "worker", "postgres", "redis", "minio"}
            and all(isinstance(value, str) and value.startswith("sha256:") and is_digest(value[7:])
                    for value in images.values()), "Invalid container image IDs")
    require(inputs.get("data_origin") == "synthetic", "Input must be synthetic")
    require(is_digest(inputs.get("sha256")), "Invalid input checksum")
    require(type(inputs.get("sample_count")) is int and inputs["sample_count"] == 1, "Expected one sample")
    run_id = output.get("run_id")
    try:
        if not isinstance(run_id, str):
            raise ValueError("Expected a UUID string")
        UUID(run_id)
    except ValueError:
        errors.append("Invalid run_id")
    require(output.get("pipeline_mode") == "simulated", "Expected simulated pipeline")
    require(isinstance(output.get("rules_version"), str) and bool(output["rules_version"].strip()),
            "Missing rules version")
    require(type(output.get("report_count")) is int and output["report_count"] == 1,
            "Expected one report")
    references = output.get("references")
    require(isinstance(references, list), "References must be a list")
    if isinstance(references, list):
        for reference in references:
            if not isinstance(reference, dict):
                errors.append("Invalid reference entry")
                continue
            name = reference.get("name")
            version = reference.get("version")
            require(isinstance(name, str) and bool(name.strip()), "Invalid reference name")
            require(version is None or isinstance(version, str) and bool(version.strip()),
                    "Invalid reference version")
    for check in (
        "celery_worker_sample_to_report",
        "report_provenance_display",
        "legacy_report_display_with_fixture_response",
        "failed_job_display_with_fixture_response",
    ):
        require(checks.get(check) == "passed", f"Check did not pass: {check}")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    try:
        record = json.loads(args.path.read_text(encoding="utf-8"))
        if not isinstance(record, dict):
            raise ValueError("Evidence must be a JSON object")
        errors = validate_evidence(record)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Cannot read evidence: {exc}\n")
    if errors:
        parser.exit(1, "\n".join(errors) + "\n")
    print("PGx staging evidence is valid")


if __name__ == "__main__":
    main()
