"""Organization-scoped access to patient-linked resources."""

import uuid

from fastapi import HTTPException
from sqlalchemy.orm import Session

from barekat_genomics.api.deps import CurrentUser, assert_patient_access
from barekat_genomics.models.patient import Patient
from barekat_genomics.models.pipeline import PipelineJob
from barekat_genomics.models.report import GenomicReport
from barekat_genomics.models.sample import SequencingSample
from barekat_genomics.models.variant import Variant


def organization_id(user: CurrentUser) -> uuid.UUID:
    if user.organization_id is None:
        raise HTTPException(status_code=403, detail="Organization required")
    return user.organization_id


def patient_scope(query, user: CurrentUser):
    return query.filter(Patient.organization_id == organization_id(user))


def _accessible(patient: Patient | None, user: CurrentUser) -> None:
    if patient is None or patient.organization_id != organization_id(user):
        raise HTTPException(status_code=404, detail="Resource not found")
    assert_patient_access(user, patient)


def require_sample(db: Session, user: CurrentUser, sample_id: uuid.UUID) -> SequencingSample:
    row = (
        patient_scope(
            db.query(SequencingSample, Patient).join(Patient, SequencingSample.patient_id == Patient.id),
            user,
        )
        .filter(SequencingSample.id == sample_id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Sample not found")
    sample, patient = row
    _accessible(patient, user)
    return sample


def require_report(db: Session, user: CurrentUser, report_id: uuid.UUID) -> GenomicReport:
    row = (
        patient_scope(
            db.query(GenomicReport, Patient).join(Patient, GenomicReport.patient_id == Patient.id),
            user,
        )
        .filter(GenomicReport.id == report_id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Report not found")
    report, patient = row
    _accessible(patient, user)
    if report.pipeline_job_id:
        job = require_job(db, user, report.pipeline_job_id)
        sample = require_sample(db, user, job.sample_id)
        if sample.patient_id != report.patient_id:
            raise HTTPException(status_code=404, detail="Report not found")
    return report


def consistent_reports(db: Session, user: CurrentUser, reports: list) -> list:
    """Hide legacy reports with inconsistent job or paired-sample ownership."""
    visible = []
    for report in reports:
        try:
            require_report(db, user, report.id)
        except HTTPException as exc:
            if exc.status_code not in (403, 404):
                raise
        else:
            visible.append(report)
    return visible


def require_job(db: Session, user: CurrentUser, job_id: uuid.UUID) -> PipelineJob:
    row = (
        patient_scope(
            db.query(PipelineJob, Patient)
            .join(SequencingSample, PipelineJob.sample_id == SequencingSample.id)
            .join(Patient, SequencingSample.patient_id == Patient.id),
            user,
        )
        .filter(PipelineJob.id == job_id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Job not found")
    job, patient = row
    _accessible(patient, user)
    if job.paired_sample_id:
        require_sample(db, user, job.paired_sample_id)
    return job


def require_variant(db: Session, user: CurrentUser, variant_id: uuid.UUID) -> Variant:
    row = (
        patient_scope(
            db.query(Variant, Patient)
            .join(SequencingSample, Variant.sample_id == SequencingSample.id)
            .join(Patient, SequencingSample.patient_id == Patient.id),
            user,
        )
        .filter(Variant.id == variant_id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Variant not found")
    variant, patient = row
    _accessible(patient, user)
    return variant
