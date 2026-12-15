# Hosted MYGEN demo

The hosted demo combines the Cloudflare dashboard, a read-only FastAPI service
on Render Free, and a dedicated Supabase PostgreSQL database. The API contains
only synthetic metadata. It does not process genomic files or run Celery jobs.
Do not connect a clinical database or upload patient information.

## Setup

1. Create a dedicated Supabase project on its Free plan. In Connect, copy the
   **Session pooler** PostgreSQL connection URI (port 5432). Use the database
   password from the project and append `sslmode=require` as a query parameter.
   Keep the URI private. URL-encode special characters in the password.
2. In Render, create a Blueprint from this repository and branch
   `codex/pgx-integrated`. Select the Free web service. Supply the URI as
   `DATABASE_URL`. Render generates the signing, encryption and demo login
   secrets. No Supabase service-role key is needed.
3. Render runs migrations and seeds the dedicated demo database. The login email
   is `demo-admin@mygen.local`. Retrieve `DEMO_ADMIN_PASSWORD` from the Render
   environment settings. Existing seed credentials are checked on restart.
4. In the existing Cloudflare Worker `mygen-dashboard-demo`, set the text
   environment variable `MYGEN_API_ORIGIN` to the Render service origin,
   e.g. `https://mygen-demo-api.onrender.com`. Use the actual assigned URL
   without a path. Deploy the Worker version built from
   `cloudflare/dashboard-demo.template.js`.
5. Check `/api/v1/health` on the Worker. It should report `hosted-demo`,
   `read_only: true`, and `clinical_processing: false`. Sign in with the
   Render demo account. The old public demo token will no longer work.

Build the Worker with `npm --prefix dashboard ci && npm --prefix dashboard run build
&& python cloudflare/build-demo.py`. Without the origin variable it continues
to serve the self-contained synthetic demo.

## Local verification

`python -m pytest -q -o addopts= tests/test_hosted_demo.py`

Render Free may sleep after inactivity. This setup has no hosted processing
worker, object storage, production security certification or clinical
validation. Run heavier jobs separately in an authorized environment. The
read-only API deliberately rejects write and processing endpoints. Free
service limits and availability can change.

Migration 010 enables RLS and revokes direct table access for Supabase's
`anon` and `authenticated` roles when those roles exist. The demo uses the
PostgreSQL session pooler with the project database owner. Do not distribute
database credentials or Supabase service-role keys to the browser.
