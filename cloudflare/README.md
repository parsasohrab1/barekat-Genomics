# MYGEN Cloudflare dashboard demo

This Worker serves the built dashboard and a read-only synthetic API. It has public
demo credentials and must never be connected to patient data.

Build with `cd dashboard && npm ci && npm run build && cd ..`, then run
`python cloudflare/build-demo.py`. Deploy the generated `cloudflare/worker.js`
as a Cloudflare Worker with module syntax and compatibility date 2026-12-01.

Demo login is admin@mygen.local with password admin123. Write operations and
clinical processing are disabled. A production deployment needs a separate
authenticated backend, database, access controls and operational review.
