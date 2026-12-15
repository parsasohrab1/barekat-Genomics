# Organization isolation

Authenticated requests require an active organization and current membership. The selected
organization is checked on every request, including requests by administrators. Patient-linked
API queries use the patient's organization. Paired samples must also belong to the selected
organization. Partner pipeline requests must reference a registered sample owned by that
organization, and result cache keys include the organization ID.

## Deployment

1. Back up the database and run `alembic upgrade head` before deploying this version.
2. Existing audit rows without an organization and patient records without an organization
   are excluded from tenant access. Review and assign ownership through an authorized
   administrative migration using verified records. Do not assign records by guesswork.
3. Existing unscoped result-cache entries are ignored. Remove them according to your
   retention policy after reviewing their contents.
4. Keep authentication enabled in production. Review membership and account-wide roles
   when a user belongs to multiple organizations.

Run `python -m pytest -q -o addopts= tests/test_tenant_isolation.py` for HTTP regression
coverage. Database-level row security and an independent security assessment remain
recommended before handling production patient data.

## Role boundaries and production settings

The account role applies to the primary organization. Secondary organizations
require an explicit membership role. An owner has admin access in that
organization, while a legacy `member` has no implicit permissions. Membership
changes are evaluated on each request. Shared accounts cannot be changed by
the tenant user-management endpoints.

Production startup requires authentication, audit logging, and distinct
non-default signing and encryption secrets of at least 32 characters. Rotate
secrets through your deployment secret manager. Existing reports with
inconsistent patient/job links are hidden from report endpoints. Review such
records through an authorized data-repair process.

The legacy annotation cache is disabled when multi-tenancy is enabled because
its entries have no organization key. The organization-scoped result cache
remains available. Existing cache entries should be handled under the retention
policy.

Run the HTTP boundary and source integrity tests using
`python -m pytest -q -o addopts= tests/test_tenant_isolation.py tests/test_source_provenance.py`.
Database row-level security and independent penetration testing remain separate
deployment controls.
