"""Read-only hosted demonstration API. Use a dedicated demo database only."""
import re

from sqlalchemy import text
from starlette.responses import JSONResponse

from barekat_genomics.api.main import app as api
from barekat_genomics.core.config import get_settings
from barekat_genomics.core.database import engine

ID = r"[0-9a-fA-F-]{36}"
READ_PATHS = tuple(re.compile(pattern) for pattern in (
    r"/api/v1/auth/me", r"/api/v1/dashboard/(stats|analytics)",
    r"/api/v1/patients/?", rf"/api/v1/patients/{ID}",
    r"/api/v1/samples/?", rf"/api/v1/samples/{ID}",
    r"/api/v1/pipeline/jobs", rf"/api/v1/pipeline/jobs/{ID}",
    r"/api/v1/reports/?", rf"/api/v1/reports/{ID}",
    r"/api/v1/variants/?", r"/api/v1/audit/logs",
))


class HostedDemo:
    def __init__(self, application):
        self.application = application

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.application(scope, receive, send)
        path, method = scope["path"], scope["method"]
        if path == "/api/v1/health" and method == "GET":
            try:
                with engine.connect() as connection:
                    connection.execute(text("SELECT 1"))
                response = JSONResponse({"status": "healthy", "mode": "hosted-demo",
                                         "read_only": True, "clinical_processing": False})
            except Exception:
                response = JSONResponse({"status": "unavailable"}, status_code=503)
            return await response(scope, receive, send)
        allowed = (
            (method == "POST" and path == "/api/v1/auth/login")
            or (method == "GET" and any(p.fullmatch(path) for p in READ_PATHS))
        )
        if not allowed:
            return await JSONResponse({"detail": "Hosted demo is read-only"}, status_code=403)(
                scope, receive, send)
        return await self.application(scope, receive, send)


if not get_settings().auth_enabled:
    raise RuntimeError("Hosted demo requires authentication")

app = HostedDemo(api)
