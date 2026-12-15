# Cloudflare and Supabase demo

The dashboard runs in a Cloudflare Worker. Its read-only API fetches synthetic
metadata from the dedicated `public.mygen_demo_records` table through Supabase
PostgREST. The public demo login is `admin@mygen.local` / `admin123`.
It is a shared demonstration gate and provides no security for patient data.

## Setup

1. Create a dedicated Supabase demo project. Run `supabase/demo.sql` once in its
   SQL editor. It creates a new table and fails if that table already exists.
2. Set Worker bindings `MYGEN_SUPABASE_URL` to the project HTTPS URL and
   `MYGEN_SUPABASE_KEY` to its **publishable** key. Never use a secret or
   service-role key. Anonymous access is restricted to SELECT on the new table.
3. Build the dashboard with `npm ci && npm run build` in `dashboard`, then run
   `python cloudflare/build-demo.py` from the repository root. Upload
   `cloudflare/worker.js` as a module Worker with the bindings above.
4. Check `/api/v1/health` for `healthy` and open the dashboard. Analytics are
   computed from the demo table. Run `node --test cloudflare/test-*.mjs` for tests.

## Scope

This is a read-only synthetic demo. Do not insert real patient, genomic or other
sensitive data into the table. The public login and anonymous SELECT policy
are unsuitable for production. The full Python API and clinical workflows
are not deployed on Workers. Production requires authenticated per-user access,
organization-scoped authorization and independently reviewed RLS policies.
The old Render configuration remains available for reference and is unused.
