# MYGEN organization workspace

The public dashboard remains a synthetic demo. The separate `/workspace`
page uses Supabase Auth and a distinct set of organization-scoped tables.
It stores governance metadata only. Never enter patient identifiers, genomic
data, clinical reports or other sensitive information.

## Setup

1. Review and apply `supabase/workspace.sql` once to a dedicated Supabase
   project. It creates new objects and fails if they already exist. Review
   existing project policies and privileges before deployment.
2. Enable email authentication and configure the permitted confirmation
   redirect URLs in Supabase Auth. Configure SMTP for reliable delivery.
3. Set the Worker bindings to the project URL and publishable key as described
   in `CLOUDFLARE_SUPABASE.md`. Build the dashboard and Worker. Never use a
   service-role key in the Worker.
4. Sign up and confirm email. Create an organization, then have an owner add
   existing users by UUID. Use a separate reviewer to approve a submitted
   document. Membership removal takes effect on subsequent database requests.

The database checks membership on each request. Direct writes to workspace
tables are denied to browser roles. Mutations use narrowly scoped functions
that check roles and append events in the same transaction. An author cannot
approve their own document. Access tokens stay in browser memory and expire;
sign in again when expired. Logout requests session revocation, but already
issued JWTs can remain valid until expiry.

## Provenance and exchange

Documents record the source name, version, HTTPS URL, operator-supplied SHA-256
and retrieval time. These values are declarations and are not independently
verified by this workspace. The existing Python reference verifier checks local
files against manifests separately. FHIR R4 Task export and draft import carry
only this governance metadata. They are not certified hospital integrations.
The API uses the user's JWT and database RLS. Each organization must configure
and validate its own external client before any integration is used.

## Security review and validation

- Verify two independent users in two organizations cannot read or mutate each
  other's records, including via direct PostgREST calls and RPCs.
- Verify viewer and editor restrictions, membership revocation, expired tokens,
  self-approval denial and concurrent transitions.
- Verify audit events on create, membership change, submit and decision.
  Reads and failed attempts are not covered by this event log.
- Review email delivery, rate limits, session lifetime, backups, retention,
  access monitoring and incident response with an independent assessor.
- Have an independent genetics specialist review representative de-identified
  cases against a predefined reference and record disagreements, limitations
  and sign-off. No clinical validation has been performed by this project.
- Collect voluntary usability scores from representative users, record task
  completion and errors, and review accessibility with actual users. The
  workspace feedback form exports a local file and does not transmit it.

Run `node --test cloudflare/test-*.mjs` for Worker unit tests. SQL policies
require integration tests against PostgreSQL/Supabase. Unit tests alone do not
establish production readiness. Obtain independent security and clinical
approval before handling any real patient information.

For a disposable staging project, `supabase/tests/workspace_isolation.sql`
provides a transaction-scoped PostgreSQL role and isolation test. Review any
auth.users triggers before running it. The script simulates verified JWT claims
for database policy testing and does not replace end-to-end sign-in tests.
