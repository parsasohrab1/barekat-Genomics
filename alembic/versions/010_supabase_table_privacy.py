"""Restrict app tables from Supabase Data API roles.

The FastAPI backend connects as the database owner. Do not expose application
tables directly through the generated Data API.
"""
from alembic import op
import sqlalchemy as sa

revision = "010"
down_revision = "009"
branch_labels = None
depends_on = None

TABLES = (
    "annotation_cache", "audit_logs", "cohort_members", "cohorts",
    "compute_cost_records", "genomic_reports", "invoices", "knowledge_assets",
    "organization_memberships", "organizations", "partner_api_keys", "patients",
    "pipeline_jobs", "pipeline_result_cache", "plans", "sequencing_samples",
    "subscriptions", "users", "variant_annotations", "variants",
)


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return
    roles = set(bind.execute(sa.text(
        "SELECT rolname FROM pg_roles WHERE rolname IN ('anon', 'authenticated')"
    )).scalars())
    if roles != {"anon", "authenticated"}:
        return
    existing = set(sa.inspect(bind).get_table_names(schema="public"))
    for table in TABLES:
        if table in existing:
            # Names come exclusively from the constant list above.
            op.execute(f'ALTER TABLE public."{table}" ENABLE ROW LEVEL SECURITY')
            op.execute(f'REVOKE ALL ON TABLE public."{table}" FROM PUBLIC, anon, authenticated')


def downgrade() -> None:
    # Do not silently restore public access to sensitive tables.
    pass
