"""Initialize synthetic metadata in an empty, dedicated hosted demo database."""
import os
import uuid
from datetime import datetime, timedelta, timezone

from barekat_genomics.core.database import SessionLocal
from barekat_genomics.core.security import hash_password, verify_password
from barekat_genomics.models import (
    GenomicReport, Organization, OrganizationMembership, Patient, PipelineJob,
    SequencingSample, User, Variant,
)

NS = uuid.UUID("34046210-1695-4ae4-8e96-e07b0cb64760")


def ident(name: str) -> uuid.UUID:
    return uuid.uuid5(NS, name)


def seed(db, email: str, password: str) -> None:
    if not email or not 12 <= len(password.encode()) <= 72:
        raise ValueError("Set a demo email and a 12–72 byte demo password")
    expected = {
        Organization: [ident("org")], User: [ident("user")],
        OrganizationMembership: [ident("membership")],
        Patient: [ident(f"patient-{i}") for i in range(3)],
        SequencingSample: [ident(f"sample-{i}") for i in range(3)],
        PipelineJob: [ident(f"job-{i}") for i in range(3)],
        GenomicReport: [ident(f"report-{i}") for i in range(2)],
        Variant: [],
    }
    # Refuse to seed an existing non-demo dataset.
    for model, ids in expected.items():
        query = db.query(model.id)
        if ids:
            query = query.filter(~model.id.in_(ids))
        if query.first():
            raise ValueError("Database contains non-demo records; use a dedicated database")
    existing = db.get(User, ident("user"))
    if existing:
        if (existing.email != email or existing.organization_id != ident("org")
                or not verify_password(password, existing.hashed_password)):
            raise ValueError("Existing demo account differs from configured credentials")
        return
    if db.get(Organization, ident("org")):
        raise ValueError("Incomplete demo database; review before seeding")
    now = datetime.now(timezone.utc)
    db.add(Organization(id=ident("org"), slug="mygen-hosted-demo", name="MYGEN Demo"))
    db.flush()
    db.add(User(id=ident("user"), email=email, hashed_password=hash_password(password),
                full_name="MYGEN Demo", role="admin", organization_id=ident("org")))
    db.flush()
    db.add(OrganizationMembership(id=ident("membership"), user_id=ident("user"),
                                  organization_id=ident("org"), org_role="owner"))
    for i in range(3):
        date = now - timedelta(days=i + 1)
        db.add(Patient(id=ident(f"patient-{i}"), organization_id=ident("org"),
                       external_id=f"DEMO-{i+1}", created_at=date))
        db.flush()
        db.add(SequencingSample(id=ident(f"sample-{i}"), patient_id=ident(f"patient-{i}"),
                                sample_id=f"DEMO-{i+1}", file_type="VCF",
                                storage_path="demo://no-file", created_at=date))
        db.flush()
        status = "completed" if i < 2 else "pending"
        db.add(PipelineJob(id=ident(f"job-{i}"), sample_id=ident(f"sample-{i}"),
                           status=status, stage="done" if i < 2 else "queued", created_at=date))
        db.flush()
        if i < 2:
            db.add(GenomicReport(
                id=ident(f"report-{i}"), patient_id=ident(f"patient-{i}"),
                pipeline_job_id=ident(f"job-{i}"), status="completed", created_at=date,
                summary="Synthetic demo metadata. No clinical findings.",
                clinical_content={"schema_version": "1.0", "executive_summary": [
                    "Synthetic demo metadata. No clinical findings."],
                    "run_provenance": {"run_id": str(ident(f"job-{i}")),
                                       "pipeline_mode": "simulated", "rules_version": "demo",
                                       "references": [{"name": "Synthetic fixture",
                                                       "version": "demo-v1", "verified": False}]}}
            ))
    db.commit()


def main() -> None:
    with SessionLocal() as db:
        try:
            seed(db, os.environ.get("DEMO_ADMIN_EMAIL", ""), os.environ.get("DEMO_ADMIN_PASSWORD", ""))
        except Exception:
            db.rollback()
            raise


if __name__ == "__main__":
    main()
