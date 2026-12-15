"""Build the read-only Cloudflare demo after running npm run build in dashboard."""
import base64
import gzip
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
dist = root / "dashboard" / "dist"
types = {".js": "application/javascript", ".css": "text/css", ".html": "text/html", ".svg": "image/svg+xml"}
assets = {
    "/" + str(p.relative_to(dist)): {
        "type": types.get(p.suffix, "application/octet-stream"),
        "data": base64.b64encode(gzip.compress(p.read_bytes(), mtime=0)).decode(),
    }
    for p in dist.rglob("*") if p.is_file()
}
if "/index.html" not in assets:
    raise SystemExit("Build dashboard first")
template = (root / "cloudflare/dashboard-demo.template.js").read_text()
output = (template.replace("__ASSETS__", json.dumps(assets, separators=(",", ":")))
          .replace("__SUPABASE_BACKEND__", (root / "cloudflare/supabase-backend.js").read_text())
          .replace("__WORKSPACE_API__", (root / "cloudflare/workspace-api.js").read_text()))
(root / "cloudflare/worker.js").write_text(output)
