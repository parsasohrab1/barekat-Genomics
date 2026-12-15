"""Scope audit records to organizations.

Revision ID: 009
Revises: 008
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "009"
down_revision = "008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("audit_logs") as batch:
        batch.add_column(sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=True))
        batch.create_foreign_key("fk_audit_logs_organization", "organizations", ["organization_id"], ["id"])
        batch.create_index("ix_audit_logs_organization_id", ["organization_id"])


def downgrade() -> None:
    with op.batch_alter_table("audit_logs") as batch:
        batch.drop_index("ix_audit_logs_organization_id")
        batch.drop_constraint("fk_audit_logs_organization", type_="foreignkey")
        batch.drop_column("organization_id")
