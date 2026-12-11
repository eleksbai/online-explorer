"""FastAPI application factory."""

from __future__ import annotations

import hashlib
import inspect
from dataclasses import dataclass
from datetime import timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Dict, Optional, Sequence, Tuple

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from . import __version__
from .api import router as api_router
from .auth import COOKIE_NAME, DEFAULT_SESSION_TTL, SessionStore
from .fs import Mount, is_ignored, mime_for, version_matches
from .thumbs import DecodeQueue, ThumbCache

STATIC_DIR = Path(__file__).resolve().parent / "static"
INDEX_FILE = STATIC_DIR / "index.html"
#: Assets referenced by the shell; their fingerprint drives the `?v=` token.
STATIC_ASSETS = ("favicon.svg", "style.css", "app.js")


def _etag_matches(if_none_match: str, etag: Optional[str]) -> bool:
    """Weak comparison of an ``If-None-Match`` header against our ETag."""
    if not if_none_match or not etag:
        return False
    target = etag[2:] if etag.startswith("W/") else etag
    for item in if_none_match.split(","):
        candidate = item.strip()
        if candidate == "*":
            return True
        if (candidate[2:] if candidate.startswith("W/") else candidate) == target:
            return True
    return False


def _not_modified_since(if_modified_since: str, last_modified: str) -> bool:
    try:
        since = parsedate_to_datetime(if_modified_since)
        modified = parsedate_to_datetime(last_modified)
    except (TypeError, ValueError):
        return False
    if since is None or modified is None:
        return False
    if since.tzinfo is None:
        since = since.replace(tzinfo=timezone.utc)
    if modified.tzinfo is None:
        modified = modified.replace(tzinfo=timezone.utc)
    return modified <= since


def _open_raw_file(request: Request) -> bool:
    """True when the request is a direct link to an existing file under /raw.

    Only used by the relaxed ``--public-files`` mode: such links stay open
    without a session so third-party tools can fetch shared files, while
    directories, unknown roots and hidden paths keep requiring the password.
    """
    if request.method not in ("GET", "HEAD"):
        return False
    path = request.url.path
    if not path.startswith("/raw/"):
        return False
    root, _, rel = path[len("/raw/"):].partition("/")
    mount = request.app.state.mounts.get(root)
    if mount is None:
        return False
    try:
        target = mount.resolve(rel)
    except ValueError:
        return False
    if not target.is_file():
        return False
    # Hidden paths must not leak, even by a successful 401/404 difference.
    return not is_ignored(request.app.state.settings.ignore, mount.relative(target))


def _static_version() -> str:
    """Fingerprint of the bundled static assets (changes on upgrade)."""
    digest = hashlib.md5(usedforsecurity=False)
    for name in STATIC_ASSETS:
        item = STATIC_DIR / name
        if not item.is_file():
            continue
        stat = item.stat()
        digest.update(f"{name}:{stat.st_mtime_ns}:{stat.st_size}|".encode())
    return digest.hexdigest()[:10]


@dataclass
class Settings:
    """Runtime configuration shared through ``app.state``."""

    allow_edit: bool = False
    allow_upload: bool = False
    password_required: bool = False
    public_files: bool = False
    expose_absolute_paths: bool = False
    ignore: Tuple[str, ...] = ()


def create_app(
    mounts: Sequence[Mount],
    *,
    allow_edit: bool = False,
    allow_upload: bool = False,
    password: Optional[str] = None,
    session_ttl: float = DEFAULT_SESSION_TTL,
    public_files: bool = False,
    expose_absolute_paths: bool = False,
    ignore: Sequence[str] = (),
) -> FastAPI:
    """Build the explorer application for the given mounts."""
    if not mounts:
        raise ValueError("At least one directory must be mounted")

    # FastAPI 0.165+ instruments every request with OpenTelemetry by default.
    # This server has no use for it, and opentelemetry-api 1.46 changed
    # get_logger() to keyword-only arguments, which crashes that call site.
    # Disable it when the installed FastAPI offers the option (older releases
    # ship no native telemetry at all).
    fastapi_options = {}
    if "telemetry" in inspect.signature(FastAPI.__init__).parameters:
        fastapi_options["telemetry"] = {
            "tracing": False,
            "metrics": False,
            "logs": False,
            "operation_spans": False,
            "auto_configure": False,
        }

    app = FastAPI(
        title="Online Explorer",
        version=__version__,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        **fastapi_options,
    )
    app.state.mounts: Dict[str, Mount] = {mount.name: mount for mount in mounts}
    app.state.settings = Settings(
        allow_edit=allow_edit,
        allow_upload=allow_upload,
        password_required=bool(password),
        public_files=public_files,
        expose_absolute_paths=expose_absolute_paths,
        ignore=tuple(ignore),
    )
    app.state.sessions: Optional[SessionStore] = (
        SessionStore(password, ttl=session_ttl) if password else None
    )
    # Thumbnails are process-local by design; nothing is ever written next to
    # the mounted files, so a restart simply starts the cache empty again.
    app.state.thumbs = ThumbCache()
    # One decode budget per process: requests that arrive while it is exhausted
    # wait their turn instead of failing.
    app.state.thumb_queue = DecodeQueue()

    @app.middleware("http")
    async def require_session(request: Request, call_next):
        """Guard every file/API route once a password has been configured."""
        sessions: Optional[SessionStore] = request.app.state.sessions
        path = request.url.path
        if (
            sessions is not None
            and path != "/api/session"
            and (path.startswith("/api/") or path.startswith("/raw/"))
        ):
            if request.app.state.settings.public_files and _open_raw_file(request):
                return await call_next(request)
            if not sessions.valid(request.cookies.get(COOKIE_NAME)):
                return JSONResponse(
                    {"detail": "Password required", "code": "auth_required"},
                    status_code=401,
                    headers={"Cache-Control": "no-store"},
                )
        return await call_next(request)

    @app.middleware("http")
    async def static_cache_headers(request: Request, call_next):
        """Revalidate /static so upgrades are picked up immediately."""
        response = await call_next(request)
        if request.url.path.startswith("/static/"):
            version = request.query_params.get("v")
            if version and version == _static_version():
                response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
            else:
                response.headers.setdefault("Cache-Control", "no-cache")
        return response

    @app.middleware("http")
    async def conditional_get(request: Request, call_next):
        """Answer revalidation with 304 so unchanged bodies are never resent."""
        response = await call_next(request)
        if request.method not in ("GET", "HEAD") or response.status_code != 200:
            return response
        if request.headers.get("range"):
            return response
        etag = response.headers.get("etag")
        last_modified = response.headers.get("last-modified")
        if not etag and not last_modified:
            return response
        if_none_match = request.headers.get("if-none-match")
        if if_none_match:
            not_modified = _etag_matches(if_none_match, etag)
        elif request.headers.get("if-modified-since") and last_modified:
            not_modified = _not_modified_since(
                request.headers["if-modified-since"], last_modified
            )
        else:
            not_modified = False
        if not not_modified:
            return response
        headers = {"Cache-Control": response.headers.get("cache-control", "no-cache")}
        if etag:
            headers["ETag"] = etag
        if last_modified:
            headers["Last-Modified"] = last_modified
        return Response(status_code=304, headers=headers)

    app.include_router(api_router)
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
    # The shell is never cached, so it can safely pin versioned asset URLs:
    # unchanged assets then come straight from the browser cache. The token is
    # recomputed per request so editing static files never serves stale code.
    index_template = INDEX_FILE.read_text(encoding="utf-8")

    @app.get("/", include_in_schema=False)
    @app.get("/r/{root}", include_in_schema=False)
    @app.get("/r/{root}/{path:path}", include_in_schema=False)
    def spa(root: Optional[str] = None, path: str = ""):
        version = _static_version()
        html = index_template
        for asset in STATIC_ASSETS:
            html = html.replace(f"/static/{asset}", f"/static/{asset}?v={version}")
        return HTMLResponse(html, headers={"Cache-Control": "no-store"})

    @app.get("/raw/{root}/{path:path}", include_in_schema=False)
    def raw_file(request: Request, root: str, path: str, download: bool = False):
        mount = request.app.state.mounts.get(root)
        if mount is None:
            raise HTTPException(status_code=404, detail=f"Unknown root: {root}")
        try:
            target = mount.resolve(path)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        if target != mount.path and is_ignored(
            request.app.state.settings.ignore, mount.relative(target)
        ):
            raise HTTPException(status_code=404, detail="File not found")
        if not target.is_file():
            raise HTTPException(status_code=404, detail="File not found")
        try:
            stat = target.stat()
        except OSError as exc:
            raise HTTPException(status_code=404, detail="File not found") from exc
        headers = {"X-Content-Type-Options": "nosniff"}
        if version_matches(request.query_params.get("v"), stat.st_mtime):
            # The URL embeds the mtime, so the body is immutable per version.
            headers["Cache-Control"] = "private, max-age=31536000, immutable"
        else:
            headers["Cache-Control"] = "private, no-cache"
        return FileResponse(
            target,
            media_type=mime_for(target.name),
            filename=target.name if download else None,
            content_disposition_type="attachment" if download else "inline",
            headers=headers,
            stat_result=stat,
        )

    return app
