"""Regression tests for organization boundaries at the HTTP layer."""
import uuid

import pytest

from barekat_genomics.core.config import get_settings
from barekat_genomics.core.security import create_access_token
from barekat_genomics.models.organization import Organization, OrganizationMembership
from barekat_genomics.models.patient import Patient
from barekat_genomics.models.pipeline import PipelineJob
from barekat_genomics.models.report import GenomicReport
from barekat_genomics.models.sample import SequencingSample
from barekat_genomics.models.user import User
from barekat_genomics.models.variant import Variant


@pytest.fixture
def tenants(db_session, client, monkeypatch):
    monkeypatch.setattr(get_settings(), "auth_enabled", True)
    first = db_session.query(Organization).filter_by(slug="default").one()
    second = Organization(slug="second", name="Second", is_active=True)
    db_session.add(second)
    db_session.flush()
    admin = User(email="first@example.test", hashed_password="unused", full_name="First",
                 role="admin", organization_id=first.id, is_active=True)
    db_session.add(admin)
    db_session.flush()
    db_session.add(OrganizationMembership(organization_id=first.id, user_id=admin.id, org_role="owner"))
    user = User(email="second@example.test", hashed_password="unused", full_name="Second",
                role="admin", organization_id=second.id, is_active=True)
    db_session.add(user)
    db_session.flush()
    db_session.add(OrganizationMembership(organization_id=second.id, user_id=user.id, org_role="owner"))
    records = []
    for org in (first, second):
        patient = Patient(organization_id=org.id, external_id="patient-" + org.slug)
        db_session.add(patient)
        db_session.flush()
        sample = SequencingSample(patient_id=patient.id, sample_id="sample-" + org.slug,
                                  file_type="VCF", storage_path="test/" + org.slug)
        db_session.add(sample)
        db_session.flush()
        job = PipelineJob(sample_id=sample.id)
        variant = Variant(sample_id=sample.id, chromosome="1", position=1,
                          ref_allele="A", alt_allele="G", variant_type="SNP")
        db_session.add_all([job, variant])
        db_session.flush()
        report = GenomicReport(patient_id=patient.id, pipeline_job_id=job.id, status="pending_genetic_review")
        db_session.add(report)
        db_session.flush()
        records.append((patient, sample, job, variant, report))
    db_session.commit()
    def headers(u):
        token = create_access_token(str(u.id), u.role, u.email, str(u.organization_id))
        return {"Authorization": "Bearer " + token}
    return first, second, admin, user, records, headers(admin), headers(user)


def test_lists_and_stats_are_scoped(client, tenants):
    _, _, _, _, records, headers, other_headers = tenants
    for auth, own, other in ((headers, records[0], records[1]), (other_headers, records[1], records[0])):
        for endpoint, own_id, other_id in (
            ("/samples/", own[1].id, other[1].id),
            ("/pipeline/jobs", own[2].id, other[2].id),
            ("/reports/", own[4].id, other[4].id),
        ):
            response = client.get("/api/v1" + endpoint, headers=auth)
            assert response.status_code == 200, response.text
            ids = {row["id"] for row in response.json()}
            assert str(own_id) in ids
            assert str(other_id) not in ids
        stats = client.get("/api/v1/dashboard/stats", headers=auth)
        assert stats.status_code == 200, stats.text
        assert stats.json()["total_samples"] == 1
        assert stats.json()["variants_detected"] == 1


def test_foreign_resources_cannot_be_read_or_modified(client, tenants):
    *_, records, headers, _ = tenants
    _, sample, job, variant, report = records[1]
    for path in (f"/samples/{sample.id}", f"/samples/{sample.id}/qc",
                 f"/pipeline/jobs/{job.id}", f"/pipeline/jobs/{job.id}/qc",
                 f"/reports/{report.id}", f"/reports/{report.id}/pdf",
                 f"/reports/{report.id}/pending-variants"):
        assert client.get("/api/v1" + path, headers=headers).status_code == 404, path
    assert client.post("/api/v1/pipeline/run", headers=headers,
                       json={"sample_id": str(sample.id)}).status_code == 404
    assert client.post(f"/api/v1/reports/{report.id}/approve", headers=headers,
                       json={}).status_code == 404
    assert client.post(f"/api/v1/reports/{report.id}/variants/{uuid.uuid4()}/review",
                       headers=headers, json={"action": "approved"}).status_code == 404
    assert client.post("/api/v1/ai/variants/ask", headers=headers,
                       json={"variant_id": str(variant.id), "question": "Explain"}).status_code == 404


def test_admin_cannot_select_unowned_org_and_revoked_token_is_denied(client, db_session, tenants):
    _, second, admin, _, _, headers, _ = tenants
    assert client.get("/api/v1/patients/", headers={
        **headers, "X-Organization-Id": str(second.id)
    }).status_code == 403
    membership = db_session.query(OrganizationMembership).filter_by(user_id=admin.id).one()
    db_session.delete(membership)
    # Primary organization remains the authoritative membership.
    admin.organization_id = None
    db_session.commit()
    assert client.get("/api/v1/patients/", headers=headers).status_code == 403


def test_unowned_patient_and_cross_org_pair_are_denied(client, db_session, tenants):
    _, _, _, _, records, headers, _ = tenants
    orphan = Patient(external_id="orphan", organization_id=None)
    db_session.add(orphan)
    db_session.commit()
    assert client.get(f"/api/v1/patients/{orphan.id}", headers=headers).status_code == 403
    response = client.post("/api/v1/pipeline/run", headers=headers, json={
        "sample_id": str(records[0][1].id), "paired_sample_id": str(records[1][1].id)
    })
    assert response.status_code == 404


def test_user_management_does_not_change_other_org(client, tenants):
    _, _, _, other, _, headers, _ = tenants
    assert client.patch(f"/api/v1/users/{other.id}/active", headers=headers,
                        json={"is_active": False}).status_code == 404
    assert client.patch(f"/api/v1/users/{other.id}/role", headers=headers,
                        json={"role": "lab_tech"}).status_code == 404


def test_audit_and_cohorts_are_scoped(client, db_session, tenants):
    from barekat_genomics.core.audit import log_audit_event
    from barekat_genomics.models.cohort import Cohort

    first, second, admin, _, records, headers, _ = tenants
    log_audit_event(db_session, user_id=str(admin.id), organization_id=first.id,
                    action="own", resource_type="test")
    log_audit_event(db_session, user_id=None, organization_id=second.id,
                    action="foreign", resource_type="test")
    cohort = Cohort(organization_id=second.id, code="foreign", name="Foreign")
    db_session.add(cohort)
    db_session.commit()
    audit = client.get("/api/v1/audit/logs", headers=headers)
    assert audit.status_code == 200
    assert "own" in {r["action"] for r in audit.json()}
    assert "foreign" not in {r["action"] for r in audit.json()}
    assert client.get(f"/api/v1/cohorts/{cohort.id}/discovery", headers=headers).status_code == 404
    assert client.post(f"/api/v1/cohorts/{cohort.id}/members", headers=headers,
                       json={"sample_id": str(records[0][1].id)}).status_code == 404


def test_foreign_paired_sample_in_legacy_job_is_hidden(client, db_session, tenants):
    _, _, _, _, records, headers, _ = tenants
    job = records[0][2]
    job.paired_sample_id = records[1][1].id
    db_session.commit()
    assert client.get(f"/api/v1/pipeline/jobs/{job.id}", headers=headers).status_code == 404
    response = client.get("/api/v1/pipeline/jobs", headers=headers)
    assert str(job.id) not in {r["id"] for r in response.json()}


def test_partner_cannot_run_another_organizations_sample(client, tenants):
    _, _, _, _, records, headers, _ = tenants
    key = client.post("/api/v1/integrations/api-keys", headers=headers,
                      json={"name": "isolation-test", "scopes": "pipeline:run"})
    assert key.status_code == 201
    response = client.post("/api/v1/partner/pipeline/run",
                           headers={"X-API-Key": key.json()["api_key"]},
                           json={"file_path": records[1][1].storage_path, "file_type": "VCF"})
    assert response.status_code == 404


def test_cache_keys_are_separate_per_organization(tenants):
    from barekat_genomics.services.result_cache_service import build_pipeline_cache_key

    first, second, *_ = tenants
    args = dict(content_hash="a" * 64, file_type="VCF", assay_type="panel",
                genome_build="GRCh38", module_id="pgx")
    assert build_pipeline_cache_key(**args, organization_id=first.id) != \
        build_pipeline_cache_key(**args, organization_id=second.id)


def test_dashboard_analytics_time_search_and_tenant_scope(client, db_session, tenants):
    from datetime import datetime, timedelta, timezone

    _, _, _, _, records, headers, _ = tenants
    own_job = records[0][2]
    own_job.created_at = datetime.now(timezone.utc) - timedelta(days=12)
    db_session.commit()
    seven = client.get("/api/v1/dashboard/analytics?days=7", headers=headers)
    assert seven.status_code == 200, seven.text
    data = seven.json()
    assert len(data["series"]) == 7
    assert data["pipeline_status"] == []
    assert all(x["id"] != str(records[1][4].id) for x in data["activity"])
    thirty = client.get("/api/v1/dashboard/analytics?days=30&search=sample-default", headers=headers)
    assert thirty.status_code == 200, thirty.text
    assert [a["id"] for a in thirty.json()["activity"]] == [str(own_job.id)]
    assert sum(d["jobs"] for d in thirty.json()["series"]) == 1
    assert client.get("/api/v1/dashboard/analytics?days=8", headers=headers).status_code == 422
    literal = client.get("/api/v1/dashboard/analytics?days=30&search=%25", headers=headers)
    assert literal.status_code == 200
    assert literal.json()["activity"] == []


def test_secondary_membership_never_inherits_primary_admin(client, db_session, tenants):
    _, second, admin, _, _, headers, _ = tenants
    membership = OrganizationMembership(
        user_id=admin.id, organization_id=second.id, org_role="member"
    )
    db_session.add(membership)
    db_session.commit()
    selected = {**headers, "X-Organization-Id": str(second.id)}
    assert client.get("/api/v1/users/", headers=selected).status_code == 403
    membership.org_role = "lab_tech"
    db_session.commit()
    assert client.get("/api/v1/users/", headers=selected).status_code == 403
    me = client.get("/api/v1/auth/me", headers=selected)
    assert me.status_code == 200
    assert me.json()["role"] == "lab_tech"
    assert me.json()["organization_id"] == str(second.id)
    assert client.get("/api/v1/samples/", headers=selected).status_code == 200
    db_session.delete(membership)
    db_session.commit()
    assert client.get("/api/v1/samples/", headers=selected).status_code == 403


def test_inconsistent_report_is_hidden_from_detail_and_lists(client, db_session, tenants):
    _, _, _, _, records, headers, _ = tenants
    report = records[0][4]
    report.pipeline_job_id = records[1][2].id
    db_session.commit()
    assert client.get(f"/api/v1/reports/{report.id}", headers=headers).status_code == 404
    listing = client.get("/api/v1/reports/", headers=headers)
    assert listing.status_code == 200
    assert str(report.id) not in {row["id"] for row in listing.json()}
