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
