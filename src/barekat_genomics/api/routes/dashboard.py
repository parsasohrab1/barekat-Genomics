"""Dashboard statistics endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from barekat_genomics.api.access import organization_id
from barekat_genomics.api.deps import CurrentUser, require_permission
from barekat_genomics.core.database import get_db
from barekat_genomics.core.rbac import Permission
from barekat_genomics.models.patient import Patient
from barekat_genomics.models.pipeline import PipelineJob
from barekat_genomics.models.report import GenomicReport
from barekat_genomics.models.sample import SequencingSample
from barekat_genomics.models.variant import Variant
from barekat_genomics.schemas import DashboardStatsResponse

router = APIRouter(prefix="/dashboard")


@router.get("/stats", response_model=DashboardStatsResponse)
def get_dashboard_stats(
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_permission(Permission.DASHBOARD_READ)),
) -> DashboardStatsResponse:
    org_id = organization_id(user)
    patients = db.query(Patient.id).filter(Patient.organization_id == org_id)
    samples = db.query(SequencingSample.id).filter(SequencingSample.patient_id.in_(patients))
    reports = db.query(GenomicReport).filter(GenomicReport.patient_id.in_(patients))
    total_patients = patients.count()
    total_samples = samples.count()
    active_pipelines = (
        db.query(PipelineJob).filter(PipelineJob.sample_id.in_(samples),
                                     PipelineJob.status.in_(["pending", "running"])).count()
    )
    completed_reports = reports.filter(GenomicReport.status == "completed").count()
    variants_detected = db.query(Variant).filter(Variant.sample_id.in_(samples)).count()
    drug_recommendations = reports.filter(GenomicReport.drug_recommendations.isnot(None)).count()

    return DashboardStatsResponse(
        total_patients=total_patients,
        total_samples=total_samples,
        active_pipelines=active_pipelines,
        completed_reports=completed_reports,
        variants_detected=variants_detected,
        drug_recommendations=drug_recommendations,
    )
