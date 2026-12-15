"""Time-bounded, organization-scoped dashboard analytics."""
from datetime import datetime, time, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from barekat_genomics.api.access import organization_id
from barekat_genomics.api.deps import CurrentUser, require_permission
from barekat_genomics.core.database import get_db
from barekat_genomics.core.rbac import Permission, has_permission, is_physician_role
from barekat_genomics.models.patient import Patient
from barekat_genomics.models.pipeline import PipelineJob
from barekat_genomics.models.report import GenomicReport
from barekat_genomics.models.sample import SequencingSample
from barekat_genomics.models.variant import Variant

router = APIRouter(prefix="/dashboard")


@router.get("/analytics")
def dashboard_analytics(
    days: Literal["7", "30", "90"] = "30",
    search: str = Query(default="", max_length=100),
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_permission(Permission.DASHBOARD_READ)),
) -> dict:
    today = datetime.now(timezone.utc).date()
    first = today - timedelta(days=int(days) - 1)
    start = datetime.combine(first, time.min, timezone.utc)
    end = datetime.combine(today + timedelta(days=1), time.min, timezone.utc)
    patients = db.query(Patient.id).filter(Patient.organization_id == organization_id(user))
    if is_physician_role(user.role):
        patients = patients.filter(Patient.assigned_clinician_id == user.id)
    samples = db.query(SequencingSample.id).filter(SequencingSample.patient_id.in_(patients))
    reports = db.query(GenomicReport).filter(GenomicReport.patient_id.in_(patients))
    if is_physician_role(user.role):
        reports = reports.filter(GenomicReport.status == "completed")
    jobs = db.query(PipelineJob).filter(PipelineJob.sample_id.in_(samples))
    variants = db.query(Variant).filter(Variant.sample_id.in_(samples))

    def window(query, column):
        return query.filter(column >= start, column < end)

    patients_in = window(db.query(Patient).filter(Patient.id.in_(patients)), Patient.created_at)
    samples_in = window(db.query(SequencingSample).filter(SequencingSample.id.in_(samples)), SequencingSample.created_at)
    reports_in = window(reports, GenomicReport.created_at)
    jobs_in = window(jobs, PipelineJob.created_at)
    variants_in = window(variants, Variant.created_at)
    counts = {
        "total_patients": patients_in.count(),
        "total_samples": samples_in.count(),
        "active_pipelines": jobs_in.filter(PipelineJob.status.in_(["pending", "running"])).count(),
        "completed_reports": reports_in.filter(GenomicReport.status == "completed").count(),
        "variants_detected": variants_in.count(),
        "drug_recommendations": reports_in.filter(GenomicReport.drug_recommendations.isnot(None)).count(),
    }
    # Normalize PostgreSQL timestamptz to UTC before extracting dates.
    def day_column(column):
        if db.get_bind().dialect.name == "postgresql":
            return func.date(func.timezone("UTC", column))
        return func.date(column)

    def daily(query, column):
        day = day_column(column)
        return {str(d): n for d, n in query.with_entities(day, func.count()).group_by(day).all()}

    sample_days = daily(samples_in, SequencingSample.created_at)
    report_days = daily(reports_in, GenomicReport.created_at)
    job_days = daily(jobs_in, PipelineJob.created_at)
    series = []
    for i in range(int(days)):
        day = str(first + timedelta(days=i))
        series.append({"date": day, "samples": sample_days.get(day, 0),
                       "reports": report_days.get(day, 0), "jobs": job_days.get(day, 0)})
    statuses = [{"status": status, "count": n} for status, n in
                jobs_in.with_entities(PipelineJob.status, func.count()).group_by(PipelineJob.status).all()]

    # Search only operational labels and statuses. Never search clinical notes.
    term = search.strip()
    job_rows = jobs_in.join(SequencingSample, PipelineJob.sample_id == SequencingSample.id)
    report_rows = reports_in.filter(GenomicReport.status == "completed") if is_physician_role(user.role) else reports_in
    if not has_permission(user.role, Permission.PIPELINE_READ):
        job_rows = job_rows.filter(False)
    if not (has_permission(user.role, Permission.REPORTS_READ) or
            has_permission(user.role, Permission.REPORTS_READ_OWN)):
        report_rows = report_rows.filter(False)
    if term:
        pattern = "%" + term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        job_rows = job_rows.filter(or_(SequencingSample.sample_id.ilike(pattern, escape="\\"),
                                       PipelineJob.status.ilike(pattern, escape="\\")))
        report_rows = report_rows.filter(or_(GenomicReport.report_type.ilike(pattern, escape="\\"),
                                             GenomicReport.status.ilike(pattern, escape="\\")))
    activity = [
        {"id": str(j.id), "kind": "pipeline", "title": "Pipeline " + label,
         "status": j.status, "date": j.created_at.isoformat()}
        for j, label in job_rows.with_entities(PipelineJob, SequencingSample.sample_id)
        .order_by(PipelineJob.created_at.desc()).limit(50).all()
    ]
    activity.extend(
        {"id": str(r.id), "kind": "report", "title": "Report " + r.report_type,
         "status": r.status, "date": r.created_at.isoformat()}
        for r in report_rows.order_by(GenomicReport.created_at.desc()).limit(50).all()
    )
    activity.sort(key=lambda item: item["date"], reverse=True)
    return {"days": int(days), "timezone": "UTC", "start": start.isoformat(),
            "end": end.isoformat(), "counts": counts, "series": series,
            "pipeline_status": statuses, "activity": activity[:50]}
