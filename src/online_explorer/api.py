"""JSON API powering the web UI."""

from __future__ import annotations

import hashlib
import json
import logging
import os
import platform
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from anyio import to_thread
from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel

from . import __version__
from . import thumbs
from .auth import COOKIE_NAME, FAILED_LOGIN_DELAY, SessionStore
from .fs import (
    Mount,
    MountError,
    count_lines,
    decode_text,
    encode_text,
    file_ext,
    is_ignored,
    kind_for,
    looks_binary,
    mime_for,
    probe_image,
    version_matches,
)
from .logs import LOGGER_NAME

router = APIRouter()

#: Application logger; the CLI attaches its stderr handler (see ``logs.py``).
_LOGGER = logging.getLogger(LOGGER_NAME)

TEXT_KINDS = {"code", "text", "markdown", "json", "csv", "html"}
META_TEXT_LIMIT = 4 * 1024 * 1024
#: Text files above this size switch to line-based chunks; ``/api/text`` is
#: capped at the same size so one request never pulls a huge file.
TEXT_PREVIEW_LIMIT = 2 * 1024 * 1024

#: Line-based preview chunks for files beyond ``TEXT_PREVIEW_LIMIT``.
TEXT_CHUNK_LINES = 2000
TEXT_CHUNK_BYTES = 512 * 1024
#: Chunking relies on ASCII-compatible newlines; UTF-16/32 fall back to /api/text.
CHUNK_ENCODINGS = ("utf-8", "gb18030", "big5", "shift_jis", "euc_kr", "latin-1")
#: Directories that only add noise to search results.
SEARCH_SKIP_DIRS = {"__pycache__", "node_modules", ".git", ".venv", ".idea", ".pytest_cache"}

#: Full-text search (``/api/grep``) guardrails. The walk is pure Python and
#: dependency-free so it behaves identically on Windows, Linux and inside slim
#: containers, where an external ``grep``/``rg`` binary is usually absent.
GREP_MAX_FILE_SIZE = 10 * 1024 * 1024  #: skip files larger than this
GREP_MAX_LINE = 400  #: truncate very long matching lines in the response
GREP_DEFAULT_LIMIT = 200
GREP_MAX_LIMIT = 1000
GREP_MAX_SCANNED = 60000  #: stop after visiting this many entries
GREP_MAX_DEPTH = 12  #: do not descend past this directory depth

#: Trust levels for ``/api/grep`` (``mode`` parameter, ``OE_GREP_MODE``).
GREP_MODES = ("fast", "strict")
GREP_DEFAULT_MODE = "fast"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _settings(request: Request):
    return request.app.state.settings


def _sessions(request: Request) -> Optional[SessionStore]:
    return getattr(request.app.state, "sessions", None)


def _thumbs(request: Request) -> Optional[thumbs.ThumbCache]:
    return getattr(request.app.state, "thumbs", None)


def _thumb_queue(request: Request) -> thumbs.DecodeQueue:
    return request.app.state.thumb_queue


def _entry_escapes(mount: Mount, entry: os.DirEntry) -> bool:
    """True for symlinks/junctions inside the mount that point outside it."""
    linked = entry.is_symlink()
    is_junction = getattr(entry, "is_junction", None)
    if is_junction is not None:
        linked = linked or is_junction()
    return linked and not mount.contains(Path(entry.path))


def _mount(request: Request, name: str) -> Mount:
    mount = request.app.state.mounts.get(name)
    if mount is None:
        raise HTTPException(status_code=404, detail=f"Unknown root: {name}")
    return mount


def _resolve(mount: Mount, rel: str) -> Path:
    try:
        return mount.resolve(rel)
    except MountError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


def _existing(request: Request, mount: Mount, rel: str) -> Path:
    target = _resolve(mount, rel)
    if not target.exists():
        raise HTTPException(status_code=404, detail=f"Not found: {rel or '/'}")
    if _hidden(request, mount, target):
        # Paths dropped with --ignore are invisible everywhere.
        raise HTTPException(status_code=404, detail=f"Not found: {rel or '/'}")
    return target


def _hidden(request: Request, mount: Mount, target: Path) -> bool:
    """True for paths excluded through ``--ignore``."""
    rel = mount.relative(target) if target != mount.path else ""
    return is_ignored(_settings(request).ignore, rel)


def _child_rel(base: Path, dirpath: str, name: str) -> str:
    """Mount-relative posix path of ``name`` inside an ``os.walk`` folder."""
    rel = Path(dirpath).relative_to(base).as_posix()
    if not rel or rel == ".":
        return name
    return f"{rel}/{name}"


def _entry(mount: Mount, path: Path) -> dict:
    try:
        stat = path.stat()
    except OSError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    is_dir = path.is_dir()
    return {
        "name": path.name,
        "path": mount.relative(path),
        "type": "dir" if is_dir else "file",
        "kind": kind_for(path.name, is_dir),
        "size": 0 if is_dir else stat.st_size,
        "mtime": stat.st_mtime,
    }


def _public_text(request: Request, text: str) -> str:
    """Replace mount paths in a message unless absolute paths are exposed."""
    if _settings(request).expose_absolute_paths:
        return text
    for mount in request.app.state.mounts.values():
        raw = str(mount.path)
        # OSError formats filenames with repr(), which doubles backslashes.
        escaped = raw.replace("\\", "\\\\")
        text = text.replace(escaped, f"/r/{mount.name}").replace(raw, f"/r/{mount.name}")
    return text


def _os_detail(request: Request, exc: OSError, action: str) -> str:
    """Client-facing OS error text that hides absolute paths by default."""
    return _public_text(request, f"{action}: {exc}")


def _rmtree_retry(func, path, _exc) -> None:
    """Clear the read-only flag and retry (Windows locks such entries)."""
    os.chmod(path, stat.S_IWRITE)
    func(path)


#: ``shutil.rmtree`` renamed ``onerror`` to ``onexc`` in Python 3.12.
_RMTREE_KWARGS = (
    {"onexc": _rmtree_retry}
    if sys.version_info >= (3, 12)
    else {"onerror": _rmtree_retry}
)


def _safe_upload_name(name: str) -> str:
    parts = [part for part in name.replace("\\", "/").split("/") if part not in ("", ".", "..")]
    if not parts:
        raise HTTPException(status_code=400, detail=f"Invalid file name: {name!r}")
    for part in parts:
        if ":" in part or "\x00" in part or part != part.strip():
            raise HTTPException(status_code=400, detail=f"Invalid file name: {name!r}")
    return "/".join(parts)


def _checked_name(name: str) -> str:
    """Validate a single entry name used by ``rename`` and ``mkdir``."""
    if (
        not name
        or name != name.strip()
        or name in (".", "..")
        or any(char in name for char in ("/", "\\", ":", "\x00"))
    ):
        raise HTTPException(status_code=400, detail=f"Invalid name: {name!r}")
    return name


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------


class SavePayload(BaseModel):
    content: str
    encoding: str = "utf-8"
    bom: bool = False
    if_mtime: Optional[float] = None


class LoginPayload(BaseModel):
    password: str = ""


class UploadCheckPayload(BaseModel):
    paths: List[str] = []


class MkdirPayload(BaseModel):
    path: str = ""
    name: str


class RenamePayload(BaseModel):
    path: str
    name: str


class DeletePayload(BaseModel):
    path: str


_NO_STORE = {"Cache-Control": "no-store"}
_CACHEABLE = {"Cache-Control": "private, no-cache"}


def _revalidated(payload: dict) -> Response:
    """Read-only JSON with an ETag so unchanged payloads answer 304.

    The serialized body is built once and reused for the response, so the
    content hash costs very little on top of the normal JSON encoding.
    """
    body = json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        default=str,
        separators=(",", ":"),
    ).encode("utf-8")
    etag = '"' + hashlib.md5(body, usedforsecurity=False).hexdigest() + '"'
    return Response(
        content=body,
        media_type="application/json",
        headers={**_CACHEABLE, "ETag": etag},
    )


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@router.get("/api/session")
def session_status(request: Request):
    """Public endpoint: tells the UI whether a password is needed."""
    sessions = _sessions(request)
    if sessions is None:
        return JSONResponse(
            {"required": False, "authenticated": True}, headers=_NO_STORE
        )
    token = request.cookies.get(COOKIE_NAME)
    return JSONResponse(
        {"required": True, "authenticated": sessions.valid(token)},
        headers=_NO_STORE,
    )


@router.post("/api/session")
def create_session(request: Request, payload: LoginPayload):
    """Exchange the shared password for a browser-session cookie."""
    sessions = _sessions(request)
    if sessions is None:
        return JSONResponse({"ok": True}, headers=_NO_STORE)
    if not sessions.check_password(payload.password):
        time.sleep(FAILED_LOGIN_DELAY)
        return JSONResponse(
            {"detail": "Incorrect password", "code": "bad_password"},
            status_code=401,
            headers=_NO_STORE,
        )
    token = sessions.issue()
    response = JSONResponse(
        {"ok": True, "expires_in": sessions.ttl}, headers=_NO_STORE
    )
    response.set_cookie(
        COOKIE_NAME,
        token,
        httponly=True,
        samesite="strict",
        path="/",
    )
    return response


@router.delete("/api/session")
def delete_session(request: Request):
    """Forget the current token (lock the browser session)."""
    sessions = _sessions(request)
    if sessions is not None:
        sessions.revoke(request.cookies.get(COOKIE_NAME))
    response = JSONResponse({"ok": True}, headers=_NO_STORE)
    response.delete_cookie(COOKIE_NAME, path="/")
    return response


@router.get("/api/capabilities")
def capabilities(request: Request):
    settings = _settings(request)
    return {
        "version": __version__,
        "edit": settings.allow_edit,
        "upload": settings.allow_upload,
        "max_preview_size": TEXT_PREVIEW_LIMIT,
        "auth": settings.password_required,
        "grep_mode": _default_grep_mode(),
        "thumbs": {
            "enabled": thumbs.AVAILABLE,
            "type": thumbs.DEFAULT_VARIANT,
            "video": thumbs.ffmpeg_available(),
        },
    }


@router.get("/api/roots")
def list_roots(request: Request):
    settings = _settings(request)
    roots = []
    for mount in request.app.state.mounts.values():
        entry = {"name": mount.name}
        # The browser only needs the mount name; the on-disk location is
        # private by default and only shared on request.
        if settings.expose_absolute_paths:
            entry["path"] = str(mount.path)
        roots.append(entry)
    return {"roots": roots}


@router.get("/api/list")
def list_directory(request: Request, root: str, path: str = ""):
    settings = _settings(request)
    mount = _mount(request, root)
    target = _existing(request, mount, path)
    if not target.is_dir():
        raise HTTPException(status_code=400, detail="Not a directory")
    base_rel = mount.relative(target) if target != mount.path else ""
    try:
        entries = list(os.scandir(target))
    except OSError as exc:
        raise HTTPException(
            status_code=403, detail=_os_detail(request, exc, "Cannot read directory")
        ) from exc
    items = []
    for entry in entries:
        try:
            is_dir = entry.is_dir()
            stat = entry.stat()
        except OSError:
            continue
        if _entry_escapes(mount, entry):
            continue
        item_rel = f"{base_rel}/{entry.name}" if base_rel else entry.name
        if is_ignored(settings.ignore, item_rel):
            continue
        items.append(
            {
                "name": entry.name,
                "path": item_rel,
                "type": "dir" if is_dir else "file",
                "kind": kind_for(entry.name, is_dir),
                "size": 0 if is_dir else stat.st_size,
                "mtime": stat.st_mtime,
            }
        )
    items.sort(key=lambda item: (item["type"] != "dir", item["name"].lower()))
    parent = ""
    if base_rel:
        parent = base_rel.rsplit("/", 1)[0] if "/" in base_rel else ""
    return _revalidated(
        {
            "root": root,
            "path": base_rel,
            "parent": parent,
            "items": items,
        }
    )


@router.get("/api/stat")
def stat_path(request: Request, root: str, path: str):
    settings = _settings(request)
    mount = _mount(request, root)
    target = _existing(request, mount, path)
    try:
        stat = target.stat()
    except OSError as exc:
        raise HTTPException(
            status_code=500, detail=_os_detail(request, exc, "Cannot read file")
        ) from exc
    is_dir = target.is_dir()
    ext = file_ext(target.name)
    kind = kind_for(target.name, is_dir)
    result = {
        "name": target.name,
        "path": mount.relative(target) if target != mount.path else "",
        "type": "dir" if is_dir else "file",
        "kind": kind,
        "ext": ext,
        "mime": "inode/directory" if is_dir else mime_for(target.name),
        "size": stat.st_size,
        "mtime": stat.st_mtime,
        "ctime": stat.st_ctime,
        "birthtime": getattr(stat, "st_birthtime", None),
        "mode": oct(stat.st_mode)[-3:],
        "readonly": not os.access(target, os.W_OK),
        "image": None,
        "text": None,
    }
    if settings.expose_absolute_paths:
        result["abs_path"] = str(target)
    if not is_dir and kind in TEXT_KINDS and stat.st_size <= min(TEXT_PREVIEW_LIMIT, META_TEXT_LIMIT):
        try:
            with target.open("rb") as handle:
                raw = handle.read(META_TEXT_LIMIT)
            if not looks_binary(raw):
                text, encoding, bom = decode_text(raw)
                result["text"] = {
                    "encoding": encoding,
                    "bom": bom,
                    "lines": count_lines(text),
                    "chars": len(text),
                }
        except OSError:
            pass
    if not is_dir and kind == "image":
        info = probe_image(target, ext)
        if info:
            result["image"] = info.as_dict()
    return _revalidated(result)


async def _thumbnail(
    cache: Optional[thumbs.ThumbCache],
    queue: thumbs.DecodeQueue,
    target: Path,
    variant_name: str,
    info: os.stat_result,
    video: bool,
) -> Tuple[bytes, str]:
    """Cached thumbnail, decoding a bounded number of sources at a time.

    ``video`` picks the backend *and* the pool: an ffmpeg run holds its slot far
    longer than a photo decode, so the two never wait behind each other. A full
    pool makes a request queue instead of fail, which is what lets the client keep
    its loading trivial: a burst of visible tiles costs latency, not broken images.
    """
    variant = thumbs.check_source(target, variant_name, info.st_size, video=video)
    key = thumbs.thumb_key(target, info.st_mtime_ns, info.st_size, variant_name)
    if cache is not None:
        hit = cache.get(key)
        if hit is not None:
            return hit
    build = thumbs.build_video_frame if video else thumbs.build_thumbnail
    async with queue.slot(video=video):
        # Another request may have built this while we waited in line, which is
        # the whole point of queueing: the tile arrives without a second decode.
        if cache is not None:
            hit = cache.get(key)
            if hit is not None:
                return hit
        # Pillow and ffmpeg block, so the decode runs on a worker thread while the
        # request's own coroutine waits; the slot is only given back once it ends.
        payload = await to_thread.run_sync(build, target, variant)
    if cache is None:
        return payload
    return cache.put(key, payload[0], payload[1])


def _log_thumb_failure(
    mount: Mount,
    target: Path,
    variant_name: str,
    video: bool,
    exc: thumbs.ThumbError,
    started: float,
) -> None:
    """Write why a thumbnail was refused to the terminal.

    The browser only gets a status plus a path-scrubbed detail, so the two 503
    causes (a queue that waited out its budget / ffmpeg running out of time) are
    indistinguishable there. They are not here: a 5xx is a server-side capacity
    problem and warns; the 4xx rejections come from the client and wait for
    ``--verbose``. The elapsed time tells the first one apart at a glance.
    """
    log = _LOGGER.warning if exc.status >= 500 else _LOGGER.debug
    log(
        "thumbnail %s: variant=%s video=%s elapsed=%.0fms root=%s path=%s",
        exc.reason,
        variant_name,
        "yes" if video else "no",
        (time.perf_counter() - started) * 1000,
        mount.name,
        mount.relative(target),
    )


@router.api_route("/api/thumb", methods=["GET", "HEAD"])
async def thumbnail_path(
    request: Request,
    root: str,
    path: str,
    type: str = thumbs.DEFAULT_VARIANT,
    v: Optional[str] = None,
):
    """Scaled preview of an image, or the first frame of a video.

    Size and quality are server-side constants: a client only names the variant
    it needs and pins the source version with ``v`` so the answer can be cached
    forever. A wrong ``v`` costs a revalidation instead of a stale tile. Frames
    are decoded into memory; nothing is ever written next to the source.

    Concurrency is the server's problem, not the caller's: a request that lands
    while every decode slot is busy waits on a fair queue and is answered as soon
    as one frees. A client may therefore issue one request per tile and never
    retry, and only a queue that has waited out its whole budget answers 503.

    ``HEAD`` is served too, which reports the type and length a ``GET`` would
    return without transferring it; it waits and decodes exactly like one.
    """
    mount = _mount(request, root)
    target = _existing(request, mount, path)
    if target.is_dir():
        raise HTTPException(status_code=400, detail="Not a file")
    kind = kind_for(target.name)
    if kind not in ("image", "video"):
        raise HTTPException(status_code=415, detail="Only images and videos have thumbnails")
    try:
        info = target.stat()
    except OSError as exc:
        raise HTTPException(
            status_code=500, detail=_os_detail(request, exc, "Cannot read file")
        ) from exc
    video = kind == "video"
    started = time.perf_counter()
    try:
        data, media_type = await _thumbnail(
            _thumbs(request), _thumb_queue(request), target, type, info, video=video
        )
    except thumbs.ThumbError as exc:
        _log_thumb_failure(mount, target, type, video, exc, started)
        raise HTTPException(
            status_code=exc.status,
            # ffmpeg quotes the input path in its error text, and paths of
            # absolute mounts do not belong in a browser response.
            detail=_public_text(request, str(exc)),
            headers=exc.headers,
        ) from exc
    headers = {
        "X-Content-Type-Options": "nosniff",
        "ETag": '"' + hashlib.md5(data, usedforsecurity=False).hexdigest() + '"',
        "Cache-Control": "private, max-age=31536000, immutable"
        if version_matches(v, info.st_mtime)
        else "private, no-cache",
    }
    return Response(content=data, media_type=media_type, headers=headers)


@router.get("/api/text")
def read_text(request: Request, root: str, path: str):
    mount = _mount(request, root)
    target = _existing(request, mount, path)
    if not target.is_file():
        raise HTTPException(status_code=400, detail="Not a file")
    try:
        stat = target.stat()
        with target.open("rb") as handle:
            raw = handle.read(TEXT_PREVIEW_LIMIT + 1)
    except OSError as exc:
        raise HTTPException(
            status_code=403, detail=_os_detail(request, exc, "Cannot read file")
        ) from exc
    truncated = len(raw) > TEXT_PREVIEW_LIMIT
    if truncated:
        raw = raw[:TEXT_PREVIEW_LIMIT]
    if looks_binary(raw):
        raise HTTPException(status_code=415, detail="Binary file cannot be previewed as text")
    text, encoding, bom = decode_text(raw)
    return _revalidated(
        {
            "content": text,
            "encoding": encoding,
            "bom": bom,
            "truncated": truncated,
            "size": stat.st_size,
            "mtime": stat.st_mtime,
            "lines": count_lines(text),
            "chars": len(text),
            "limit": TEXT_PREVIEW_LIMIT,
        }
    )


def _chunk_cut(data: bytes, line_limit: int) -> int:
    """Byte offset just past the ``line_limit``-th newline, or -1."""
    index = -1
    for _ in range(line_limit):
        index = data.find(b"\n", index + 1)
        if index < 0:
            return -1
    return index + 1


def _partial_cut(data: bytes, encoding: str) -> int:
    """Largest prefix ending on a character boundary (split long line)."""
    for back in range(0, 5):
        cut = len(data) - back
        if cut <= 0:
            break
        try:
            data[:cut].decode(encoding)
        except UnicodeDecodeError:
            continue
        return cut
    return len(data)


def _detect_chunk_encoding(data: bytes) -> tuple[str, bool]:
    """Detect encoding without failing on a chunk that ends mid-character."""
    if not data:
        return "utf-8", False
    if data.startswith((b"\x00\x00\xfe\xff", b"\xff\xfe\x00\x00")):
        return "utf-32", True
    if data.startswith(b"\xef\xbb\xbf"):
        return "utf-8", True
    if data.startswith((b"\xfe\xff", b"\xff\xfe")):
        return "utf-16", True
    for encoding in CHUNK_ENCODINGS:
        for trim in range(0, 5):
            candidate = data[: len(data) - trim] if trim else data
            if not candidate:
                continue
            try:
                candidate.decode(encoding)
            except UnicodeDecodeError:
                continue
            return encoding, False
    return "latin-1", False


@router.get("/api/text/chunk")
def read_text_chunk(
    request: Request,
    root: str,
    path: str,
    offset: int = 0,
    lines: int = TEXT_CHUNK_LINES,
    v: Optional[float] = None,
    size: Optional[int] = None,
    encoding: Optional[str] = None,
):
    """Return one line-aligned slice of a large text file.

    ``offset`` is a byte offset that must sit on a line boundary. The client
    starts at 0, then feeds ``next_offset`` back in until ``eof``. Only the
    requested lines travel over the wire, so huge logs can be browsed without
    reading or transferring the whole file.
    """
    mount = _mount(request, root)
    target = _existing(request, mount, path)
    if not target.is_file():
        raise HTTPException(status_code=400, detail="Not a file")
    if offset < 0:
        raise HTTPException(status_code=400, detail="Invalid offset")
    if lines < 1:
        raise HTTPException(status_code=400, detail="Invalid line count")
    lines = min(lines, 5000)
    try:
        stat = target.stat()
    except OSError as exc:
        raise HTTPException(
            status_code=403, detail=_os_detail(request, exc, "Cannot read file")
        ) from exc
    if v is not None and abs(stat.st_mtime - v) > 0.0015:
        raise HTTPException(
            status_code=409,
            detail="The file changed on disk. Reload it before continuing.",
        )
    if size is not None and stat.st_size != size:
        raise HTTPException(
            status_code=409,
            detail="The file changed on disk. Reload it before continuing.",
        )
    if offset > stat.st_size:
        raise HTTPException(status_code=416, detail="Offset is past the end of the file")

    buffer = bytearray()
    try:
        with target.open("rb") as handle:
            handle.seek(offset)
            while len(buffer) < TEXT_CHUNK_BYTES:
                block = handle.read(min(65536, TEXT_CHUNK_BYTES - len(buffer)))
                if not block:
                    break
                buffer.extend(block)
                if buffer.count(b"\n") >= lines:
                    break
    except OSError as exc:
        raise HTTPException(
            status_code=403, detail=_os_detail(request, exc, "Cannot read file")
        ) from exc

    data = bytes(buffer)
    if offset == 0 and looks_binary(data[:8192]):
        raise HTTPException(status_code=415, detail="Binary file cannot be previewed as text")

    if offset == 0:
        detected, detected_bom = _detect_chunk_encoding(data)
        if detected in ("utf-16", "utf-32"):
            # Newlines are not single bytes there; let the client use the
            # regular (truncated) reader instead of corrupting the joins.
            return _revalidated(
                {
                    "chunked": False,
                    "encoding": detected,
                    "bom": detected_bom,
                    "size": stat.st_size,
                    "mtime": stat.st_mtime,
                }
            )
        encoding = detected
        bom = detected_bom
    else:
        if not encoding:
            raise HTTPException(
                status_code=400, detail="encoding is required after the first chunk"
            )
        if encoding not in CHUNK_ENCODINGS:
            raise HTTPException(status_code=400, detail="Unsupported encoding")
        bom = False

    cut = _chunk_cut(data, lines)
    partial_line = False
    if cut == -1:
        at_eof = offset + len(data) >= stat.st_size
        if at_eof:
            cut = len(data)
        else:
            cut = data.rfind(b"\n") + 1
            if cut == 0:
                # A single line longer than the chunk budget: send the piece
                # and continue from it, flagging the visual line as split.
                cut = _partial_cut(data, encoding)
                partial_line = True

    chunk = data[:cut]
    text = chunk.decode(encoding, "replace")
    if bom and text.startswith("\ufeff"):
        text = text[1:]

    next_offset = offset + cut
    line_count = chunk.count(b"\n")
    if chunk and not chunk.endswith(b"\n"):
        line_count += 1
    eof = next_offset >= stat.st_size
    return _revalidated(
        {
            "chunked": True,
            "content": text,
            "encoding": encoding,
            "bom": bom,
            "size": stat.st_size,
            "mtime": stat.st_mtime,
            "offset": offset,
            "next_offset": next_offset,
            "lines": line_count,
            "eof": eof,
            "partial_line": partial_line and not eof,
        }
    )


@router.put("/api/text")
def write_text(request: Request, payload: SavePayload, root: str, path: str):
    settings = _settings(request)
    if not settings.allow_edit:
        raise HTTPException(
            status_code=403,
            detail="Editing is disabled. Restart with --edit to enable it.",
        )
    mount = _mount(request, root)
    target = _existing(request, mount, path)
    if not target.is_file():
        raise HTTPException(status_code=400, detail="Not a file")
    current = target.stat()
    if payload.if_mtime is not None and abs(current.st_mtime - payload.if_mtime) > 1e-6:
        raise HTTPException(
            status_code=409,
            detail="The file changed on disk since it was loaded. Reload it before saving.",
        )
    data = encode_text(payload.content, payload.encoding, payload.bom)
    tmp_fd, tmp_name = tempfile.mkstemp(
        dir=str(target.parent), prefix=".oe-", suffix=".tmp"
    )
    try:
        with os.fdopen(tmp_fd, "wb") as handle:
            handle.write(data)
        try:
            shutil.copymode(target, tmp_name)
        except OSError:
            pass
        os.replace(tmp_name, target)
    except OSError as exc:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise HTTPException(
            status_code=500, detail=_os_detail(request, exc, "Cannot save file")
        ) from exc
    saved = target.stat()
    return {
        "ok": True,
        "size": saved.st_size,
        "mtime": saved.st_mtime,
        "encoding": payload.encoding,
        "bom": payload.bom,
    }


@router.post("/api/mkdir")
def make_directory(request: Request, payload: MkdirPayload, root: str):
    """Create a folder inside an existing directory."""
    settings = _settings(request)
    if not settings.allow_edit:
        raise HTTPException(
            status_code=403,
            detail="Creating folders is disabled. Restart with --edit to enable it.",
        )
    mount = _mount(request, root)
    parent = _existing(request, mount, payload.path)
    if not parent.is_dir():
        raise HTTPException(status_code=400, detail="Parent is not a directory")
    name = _checked_name(payload.name)
    parent_rel = mount.relative(parent) if parent != mount.path else ""
    target_rel = f"{parent_rel}/{name}" if parent_rel else name
    if is_ignored(settings.ignore, target_rel):
        raise HTTPException(
            status_code=403, detail=f"Name is excluded by --ignore: {target_rel}"
        )
    target = parent / name
    if target.exists():
        raise HTTPException(status_code=409, detail=f"Already exists: {target_rel}")
    try:
        target.mkdir()
    except OSError as exc:
        raise HTTPException(
            status_code=500, detail=_os_detail(request, exc, "Cannot create folder")
        ) from exc
    return {"ok": True, "path": target_rel, "name": name, "type": "dir"}


@router.post("/api/rename")
def rename_path(request: Request, payload: RenamePayload, root: str):
    """Rename a file or folder in place (same parent directory)."""
    settings = _settings(request)
    if not settings.allow_edit:
        raise HTTPException(
            status_code=403,
            detail="Renaming is disabled. Restart with --edit to enable it.",
        )
    mount = _mount(request, root)
    source = _existing(request, mount, payload.path)
    if source == mount.path:
        raise HTTPException(status_code=400, detail="The shared root cannot be renamed")
    name = _checked_name(payload.name)
    parent_rel = mount.relative(source.parent) if source.parent != mount.path else ""
    target_rel = f"{parent_rel}/{name}" if parent_rel else name
    if is_ignored(settings.ignore, target_rel):
        raise HTTPException(
            status_code=403, detail=f"Name is excluded by --ignore: {target_rel}"
        )
    target = source.parent / name
    if target.exists():
        # Windows allows changing only the case of a name: that is the same
        # entry, not a conflict. Keep the requested spelling for the rename
        # call, because Path.resolve() canonicalises the on-disk case.
        try:
            same_entry = os.path.samefile(source, target)
        except OSError:
            same_entry = False
        if not same_entry:
            raise HTTPException(status_code=409, detail=f"Already exists: {target_rel}")
    if name == source.name:
        return {"ok": True, "path": mount.relative(source), "name": source.name}
    try:
        source.rename(target)
    except OSError as exc:
        raise HTTPException(
            status_code=500, detail=_os_detail(request, exc, "Cannot rename")
        ) from exc
    return {"ok": True, "path": mount.relative(target), "name": target.name}


@router.post("/api/delete")
def delete_path(request: Request, payload: DeletePayload, root: str):
    """Delete a file or a folder including everything inside it."""
    settings = _settings(request)
    if not settings.allow_edit:
        raise HTTPException(
            status_code=403,
            detail="Deleting is disabled. Restart with --edit to enable it.",
        )
    mount = _mount(request, root)
    target = _existing(request, mount, payload.path)
    if target == mount.path:
        raise HTTPException(status_code=400, detail="The shared root cannot be deleted")
    rel = mount.relative(target)
    parent_rel = mount.relative(target.parent) if target.parent != mount.path else ""
    is_dir = target.is_dir()
    try:
        if is_dir:
            shutil.rmtree(target, **_RMTREE_KWARGS)
        else:
            try:
                target.unlink()
            except PermissionError:
                # A read-only file cannot be unlinked on Windows; clear the
                # flag once and retry instead of failing the whole request.
                os.chmod(target, stat.S_IWRITE)
                target.unlink()
    except OSError as exc:
        raise HTTPException(
            status_code=500, detail=_os_detail(request, exc, "Cannot delete")
        ) from exc
    return {
        "ok": True,
        "path": rel,
        "parent": parent_rel,
        "name": target.name,
        "type": "dir" if is_dir else "file",
    }


@router.post("/api/upload/check")
def check_upload_targets(
    request: Request,
    root: str,
    payload: UploadCheckPayload,
    path: str = "",
):
    """List upload targets that already exist so the UI can confirm overwrites."""
    settings = _settings(request)
    if not settings.allow_upload:
        raise HTTPException(
            status_code=403,
            detail="Uploading is disabled. Restart with --edit to enable it.",
        )
    mount = _mount(request, root)
    folder = _existing(request, mount, path)
    if not folder.is_dir():
        raise HTTPException(status_code=400, detail="Upload target is not a directory")
    folder_rel = mount.relative(folder) if folder != mount.path else ""
    conflicts = []
    for name in payload.paths:
        rel = _safe_upload_name(name)
        target_rel = f"{folder_rel}/{rel}" if folder_rel else rel
        if is_ignored(settings.ignore, target_rel):
            raise HTTPException(
                status_code=403,
                detail=f"Path is excluded by --ignore: {target_rel}",
            )
        if _resolve(mount, target_rel).exists():
            conflicts.append(target_rel)
    return {"conflicts": conflicts}


@router.post("/api/upload")
async def upload_files(
    request: Request,
    root: str,
    path: str = "",
    files: List[UploadFile] = File(...),
):
    settings = _settings(request)
    if not settings.allow_upload:
        raise HTTPException(
            status_code=403,
            detail="Uploading is disabled. Restart with --edit to enable it.",
        )
    mount = _mount(request, root)
    folder = _existing(request, mount, path)
    if not folder.is_dir():
        raise HTTPException(status_code=400, detail="Upload target is not a directory")
    folder_rel = mount.relative(folder) if folder != mount.path else ""
    plan = []
    for upload in files:
        rel = _safe_upload_name(upload.filename or "upload.bin")
        target_rel = f"{folder_rel}/{rel}" if folder_rel else rel
        if is_ignored(settings.ignore, target_rel):
            raise HTTPException(
                status_code=403,
                detail=f"Path is excluded by --ignore: {target_rel}",
            )
        target = _resolve(mount, target_rel)
        if target.is_dir():
            raise HTTPException(status_code=409, detail=f"Is a directory: {target_rel}")
        plan.append((upload, target_rel, target))
    saved = []
    for upload, target_rel, target in plan:
        target.parent.mkdir(parents=True, exist_ok=True)
        written = 0
        with target.open("wb") as handle:
            while True:
                chunk = await upload.read(1024 * 1024)
                if not chunk:
                    break
                handle.write(chunk)
                written += len(chunk)
        await upload.close()
        saved.append({"path": target_rel, "size": written})
    return {"ok": True, "files": saved}


@router.get("/api/search")
def search_files(request: Request, root: str, q: str = "", limit: int = 200):
    query = q.strip().lower()
    if not query:
        return _revalidated({"items": [], "truncated": False})
    mount = _mount(request, root)
    patterns = _settings(request).ignore
    limit = max(1, min(limit, 1000))
    base = mount.path
    results = []
    scanned = 0
    truncated = False

    for dirpath, dirnames, filenames in os.walk(base):
        depth = len(Path(dirpath).relative_to(base).parts)
        if depth >= 12:
            dirnames[:] = []
        else:
            dirnames[:] = sorted(
                name
                for name in dirnames
                if not name.startswith(".")
                and name not in SEARCH_SKIP_DIRS
                and mount.contains(Path(dirpath) / name)
                and not is_ignored(patterns, _child_rel(base, dirpath, name))
            )
        for name in dirnames + filenames:
            scanned += 1
            if scanned > 60000 or len(results) >= limit:
                truncated = True
                break
            if query not in name.lower():
                continue
            full = Path(dirpath) / name
            if full.is_symlink() and not mount.contains(full):
                continue
            if is_ignored(patterns, _child_rel(base, dirpath, name)):
                continue
            is_dir = name in dirnames
            try:
                stat = full.stat()
            except OSError:
                continue
            results.append(
                {
                    "name": name,
                    "path": (Path(dirpath) / name).relative_to(base).as_posix(),
                    "type": "dir" if is_dir else "file",
                    "kind": kind_for(name, is_dir),
                    "size": 0 if is_dir else stat.st_size,
                    "mtime": stat.st_mtime,
                }
            )
        if truncated:
            break

    results.sort(
        key=lambda item: (
            not item["name"].lower().startswith(query),
            item["type"] != "dir",
            len(item["path"]),
        )
    )
    return _revalidated({"items": results, "truncated": truncated})


def _grep_file(
    full: Path, rel: str, regex: "re.Pattern[str]", kind: str, budget: int
) -> Optional[List[dict]]:
    """Return the matching lines of one file, or ``None`` if binary/unreadable.

    The file is read whole only after a size check upstream, and a binary sniff
    on the first 8 KB skips images, archives and executables cheaply. Text is
    decoded with the same multi-encoding detector the previews use, so non-UTF-8
    files (gb18030, big5, shift_jis, UTF-16 ...) still match.
    """
    if budget <= 0:
        return []
    try:
        raw = full.read_bytes()
    except OSError:
        return None
    if not raw or looks_binary(raw[:8192]):
        return None
    text, _encoding, _bom = decode_text(raw)
    found: List[dict] = []
    for lineno, line in enumerate(text.split("\n"), 1):
        if line.endswith("\r"):
            line = line[:-1]
        if regex.search(line):
            snippet = line if len(line) <= GREP_MAX_LINE else line[:GREP_MAX_LINE] + "…"
            found.append({"path": rel, "line": lineno, "text": snippet, "kind": kind})
            if len(found) >= budget:
                break
    return found


def _grep_python(
    mount: Mount, base: Path, regex: "re.Pattern[str]", ignore, limit: int
) -> dict:
    """Pure-Python recursive grep: the correctness baseline and fallback.

    Dependency-free and identical on every platform, so it runs whenever no
    external engine is available or one rejects the pattern.
    """
    matches: List[dict] = []
    scanned = 0
    truncated = False
    for dirpath, dirnames, filenames in os.walk(base):
        depth = len(Path(dirpath).relative_to(base).parts)
        if depth >= GREP_MAX_DEPTH:
            dirnames[:] = []
        else:
            dirnames[:] = sorted(
                name
                for name in dirnames
                if not name.startswith(".")
                and name not in SEARCH_SKIP_DIRS
                and mount.contains(Path(dirpath) / name)
                and not is_ignored(ignore, _child_rel(mount.path, dirpath, name))
            )
        for name in sorted(filenames):
            if truncated or scanned > GREP_MAX_SCANNED:
                truncated = True
                break
            full = Path(dirpath) / name
            rel = _child_rel(mount.path, dirpath, name)
            scanned += 1
            if is_ignored(ignore, rel):
                continue
            if full.is_symlink() and not mount.contains(full):
                continue
            try:
                size = full.stat().st_size
            except OSError:
                continue
            if not size or size > GREP_MAX_FILE_SIZE:
                continue
            found = _grep_file(full, rel, regex, kind_for(name, False), limit - len(matches))
            if found is None:
                continue
            matches.extend(found)
            if len(matches) >= limit:
                truncated = True
                break
        if truncated:
            break
    return {"matches": matches, "truncated": truncated}


#: Cached ``shutil.which`` lookups so a request does not re-scan ``PATH``.
_GREP_TOOL_CACHE: Dict[str, Optional[str]] = {}

#: Canonical bundled-ripgrep file name per ``(sys.platform, machine)``, matching
#: the archive under ``vendor/ripgrep``. Platforms not listed here have no
#: bundled binary and fall back to a system engine or the Python walker.
_BUNDLED_RIPGREP = {
    ("darwin", "arm64"): "rg-aarch64-apple-darwin",
    ("darwin", "aarch64"): "rg-aarch64-apple-darwin",
    ("win32", "amd64"): "rg-x86_64-pc-windows-msvc.exe",
    ("win32", "x86_64"): "rg-x86_64-pc-windows-msvc.exe",
    ("linux", "x86_64"): "rg-x86_64-unknown-linux-musl",
    ("linux", "amd64"): "rg-x86_64-unknown-linux-musl",
    ("linux", "aarch64"): "rg-aarch64-unknown-linux-musl",
    ("linux", "arm64"): "rg-aarch64-unknown-linux-musl",
}

#: Memoized bundled-binary self-check result and the "fell back" warning flag.
_BUNDLED_RG_PATH: Optional[str] = None
_BUNDLED_RG_CHECKED: bool = False
_GREP_WARNED_PYTHON: bool = False


def _bundled_ripgrep() -> Optional[str]:
    """Absolute path to the ripgrep bundled for this platform, verified once.

    Returns ``None`` when there is no bundled binary for the current
    platform/architecture, or when it fails a ``--version`` self-check (wrong
    architecture, unreadable, or a lost exec bit on a read-only install). The
    outcome is memoized so the check runs at most once per process.
    """
    global _BUNDLED_RG_PATH, _BUNDLED_RG_CHECKED
    if _BUNDLED_RG_CHECKED:
        return _BUNDLED_RG_PATH
    _BUNDLED_RG_CHECKED = True
    name = _BUNDLED_RIPGREP.get((sys.platform, platform.machine().lower()))
    if not name:
        return None
    path = Path(__file__).resolve().parent / "_bin" / name
    if not path.is_file():
        return None
    if os.name != "nt":
        # Wheels do not carry the exec bit; restore it so the binary can run.
        try:
            if not os.access(path, os.X_OK):
                os.chmod(path, 0o755)
        except OSError:
            pass
    try:
        done = subprocess.run(
            [str(path), "--version"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=10,
        )
        if done.returncode == 0:
            _BUNDLED_RG_PATH = str(path)
    except (OSError, subprocess.SubprocessError):
        _BUNDLED_RG_PATH = None
    return _BUNDLED_RG_PATH


def _python_grep_forced() -> bool:
    """True when ``OE_GREP_BACKEND=python`` chose the walker, which is no fallback."""
    return os.environ.get("OE_GREP_BACKEND", "auto").strip().lower() == "python"


def _warn_python_grep() -> None:
    """Warn once that grep fell back to the slow Python walker because none was available."""
    global _GREP_WARNED_PYTHON
    if _GREP_WARNED_PYTHON or _python_grep_forced():
        return
    _GREP_WARNED_PYTHON = True
    _LOGGER.warning(
        "Full-text search fell back to the slower built-in Python walker: no "
        "ripgrep is bundled for this platform (%s/%s) and neither rg nor grep "
        "was found on PATH. Fast-path platforms: macOS arm64, Windows x86_64, "
        "Linux x86_64/aarch64.",
        sys.platform,
        platform.machine(),
    )


def _default_grep_mode() -> str:
    """The mode a request with no ``mode`` gets: ``OE_GREP_MODE``, else fast.

    Tolerant by design — ``/api/capabilities`` calls it to seed the UI, and a
    typo in the environment must not turn that page into an error. A request
    that does ask for a mode still hears about a bad value from ``_grep_mode``.
    """
    mode = os.environ.get("OE_GREP_MODE", GREP_DEFAULT_MODE).strip().lower()
    return mode if mode in GREP_MODES else GREP_DEFAULT_MODE


def _grep_mode(requested: str) -> str:
    """Resolve the trust level: the request wins, then ``OE_GREP_MODE``, then fast.

    ``strict`` exists because an external engine decides a file's encoding from
    its BOM and otherwise matches raw bytes: a pattern with non-ASCII characters
    can never hit a BOM-less legacy file (gbk, gb18030, big5, shift_jis, euc_kr,
    latin-1), and the lines it does hit there are transcoded with replacement
    characters. Such files never pass a strict UTF-8 decode either, so for an
    ASCII-only pattern byte matching finds everything a decoded search would —
    the engine may then name the files even in strict mode, and only the lines
    are read back through the multi-encoding decoder.
    """
    mode = (
        requested or os.environ.get("OE_GREP_MODE", GREP_DEFAULT_MODE)
    ).strip().lower()
    if mode not in GREP_MODES:
        raise HTTPException(
            status_code=400,
            detail=f"mode must be one of: {', '.join(GREP_MODES)}",
        )
    return mode


def _grep_backend() -> Tuple[Optional[str], Optional[str]]:
    """Pick a search engine: bundled rg > system rg > grep > built-in Python.

    ``OE_GREP_BACKEND`` forces one (``auto`` | ``bundled`` | ``rg`` | ``grep`` |
    ``python``). An external engine is only a speed-up: every hit it returns is
    re-checked in Python, and the walker runs whenever no tool is available or
    the chosen tool rejects the pattern.
    """
    pref = os.environ.get("OE_GREP_BACKEND", "auto").strip().lower()
    if pref == "python":
        return None, None

    def which(name: str) -> Optional[str]:
        if name not in _GREP_TOOL_CACHE:
            _GREP_TOOL_CACHE[name] = shutil.which(name)
        return _GREP_TOOL_CACHE[name]

    bundled = _bundled_ripgrep()
    if pref == "bundled":
        return ("rg", bundled) if bundled else (None, None)
    if pref == "rg":
        tool = bundled or which("rg")
        return ("rg", tool) if tool else (None, None)
    if pref == "grep":
        tool = which("grep")
        return ("grep", tool) if tool else (None, None)
    if bundled:
        return "rg", bundled
    if which("rg"):
        return "rg", which("rg")
    if which("grep"):
        return "grep", which("grep")
    return None, None


def _confine_hit(
    hit: str, base: Path, base_rel: str, ignore, sizes: Dict[str, int]
) -> Optional[Tuple[str, Path]]:
    """Keep an engine-reported path, as ``(mount-relative path, absolute path)``.

    Returns ``None`` for anything the Python walker would not have looked at: a
    path outside ``base``, an ``--ignore`` match, a dot-folder or noise directory,
    or a file that is empty or over the size cap. ``sizes`` memoizes the stat calls
    for the duration of one request.
    """
    try:
        rel_to_base = os.path.relpath(hit, str(base))
    except ValueError:
        return None
    if rel_to_base.startswith("..") or os.path.isabs(rel_to_base):
        return None  # confinement: never accept a hit outside base
    rel_posix = rel_to_base.replace(os.sep, "/")
    rel = f"{base_rel}/{rel_posix}" if base_rel else rel_posix
    if is_ignored(ignore, rel):
        return None
    parts = rel.split("/")
    if any(seg.startswith(".") or seg in SEARCH_SKIP_DIRS for seg in parts[:-1]):
        return None
    if rel not in sizes:
        try:
            sizes[rel] = os.stat(hit).st_size
        except OSError:
            sizes[rel] = -1
    if sizes[rel] <= 0 or sizes[rel] > GREP_MAX_FILE_SIZE:
        return None
    return rel, Path(hit)


def _grep_external(
    backend: str,
    tool: str,
    base: Path,
    base_rel: str,
    pattern: str,
    literal: bool,
    ignore_case: bool,
    ignore,
    limit: int,
) -> Optional[dict]:
    """Run ``rg``/``grep`` and normalize its hits, or return ``None`` to fall back.

    The tool is never run through a shell (pattern and path are argv items) and
    only ever sees ``base``, which is inside the mount. Its output is treated as
    untrusted: each hit is re-confined to ``base`` and re-checked against
    ``--ignore``, the noise-directory rules and the size cap, so the *file set*
    matches the Python walker. ``None`` means "unavailable or errored" (e.g. a
    regex feature ``rg`` lacks), and the caller then runs the pure-Python walker.

    Which lines it finds is the walker's, not the engine's, for UTF-8 and
    BOM-marked UTF-16 files only; ``_grep_mode`` explains when that is not good
    enough and the caller should ask for ``strict`` instead.
    """
    args = [tool]
    if backend == "rg":
        args += [
            "--null", "--line-number", "--with-filename", "--no-heading",
            "--color", "never", "--no-messages", "--hidden", "--no-ignore",
            # --crlf so that `$` matches at the end of a CRLF line, like the
            # walker, which strips the trailing \r before matching.
            "--crlf",
            "--max-filesize", f"{max(1, GREP_MAX_FILE_SIZE // (1024 * 1024))}M",
        ]
        for noise in sorted(SEARCH_SKIP_DIRS):
            args += ["--glob", f"!{noise}/"]
        if ignore_case:
            args += ["--ignore-case"]
        if literal:
            args += ["--fixed-strings"]
    else:  # grep
        args += ["-r", "-n", "-H", "-I", "-Z"]
        if ignore_case:
            args += ["-i"]
        args += ["-F" if literal else "-P"]
    args += ["-e", pattern, str(base)]

    try:
        proc = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    except OSError:
        return None

    matches: List[dict] = []
    sizes: Dict[str, int] = {}
    truncated = False
    stdout = proc.stdout
    try:
        for raw in stdout or ():
            record = raw[:-1] if raw.endswith(b"\n") else raw
            sep = record.find(b"\x00")
            colon = record.find(b":", sep + 1) if sep >= 0 else -1
            if sep < 0 or colon < 0:
                continue
            try:
                lineno = int(record[sep + 1:colon])
            except ValueError:
                continue
            confined = _confine_hit(
                os.fsdecode(record[:sep]), base, base_rel, ignore, sizes
            )
            if confined is None:
                continue
            rel = confined[0]
            text = record[colon + 1:].decode("utf-8", "replace")
            if text.endswith("\r"):
                text = text[:-1]
            snippet = text if len(text) <= GREP_MAX_LINE else text[:GREP_MAX_LINE] + "…"
            matches.append(
                {
                    "path": rel,
                    "line": lineno,
                    "text": snippet,
                    "kind": kind_for(rel.rsplit("/", 1)[-1], False),
                }
            )
            if len(matches) >= limit:
                truncated = True
                break
    finally:
        if stdout is not None:
            stdout.close()
        if proc.poll() is None:
            proc.kill()
        returncode = proc.wait()
    if returncode == 2 and not truncated:
        return None  # engine rejected the pattern or failed: use the Python walker
    return {"matches": matches, "truncated": truncated}


def _grep_engine_files(
    tool: str,
    base: Path,
    base_rel: str,
    pattern: str,
    regex: "re.Pattern[str]",
    literal: bool,
    ignore_case: bool,
    ignore,
    limit: int,
) -> Optional[dict]:
    """Strict mode: let ``rg -l`` name the files, then read the matching lines here.

    Only ever called with an ASCII ``pattern``, which every encoding sees as the
    same bytes the walker decodes, so the candidate list cannot miss a hit — it can
    only add false positives (a byte that is a trail byte in a multibyte sequence),
    which ``_grep_file`` then discards. Reading the files here rather than trusting
    ``rg``'s output is what keeps a hit in a gbk or latin-1 file legible. ``None``
    means the engine cannot be used and the walker must cover the whole tree.
    """
    args = [
        tool,
        "--null", "--files-with-matches", "--no-messages", "--hidden",
        "--no-ignore", "--crlf",
        "--max-filesize", f"{max(1, GREP_MAX_FILE_SIZE // (1024 * 1024))}M",
    ]
    for noise in sorted(SEARCH_SKIP_DIRS):
        args += ["--glob", f"!{noise}/"]
    if ignore_case:
        args += ["--ignore-case"]
    if literal:
        args += ["--fixed-strings"]
    args += ["-e", pattern, str(base)]

    try:
        proc = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    except OSError:
        return None

    sizes: Dict[str, int] = {}
    candidates: List[Tuple[str, Path]] = []
    stdout = proc.stdout
    try:
        payload = stdout.read() if stdout is not None else b""
    finally:
        if stdout is not None:
            stdout.close()
        returncode = proc.wait()
    if returncode == 2:
        return None  # rg rejected the pattern: the walker has to see everything
    for raw in payload.split(b"\x00"):
        if raw:
            confined = _confine_hit(os.fsdecode(raw), base, base_rel, ignore, sizes)
            if confined is not None:
                candidates.append(confined)

    matches: List[dict] = []
    truncated = False
    for rel, full in sorted(candidates, key=lambda item: item[0]):
        found = _grep_file(
            full, rel, regex, kind_for(rel.rsplit("/", 1)[-1], False), limit - len(matches)
        )
        if not found:
            continue
        matches.extend(found)
        if len(matches) >= limit:
            truncated = True
            break
    return {"matches": matches, "truncated": truncated}


@router.get("/api/grep")
def grep_files(
    request: Request,
    root: str,
    pattern: str,
    path: str = "",
    ignore_case: bool = False,
    literal: bool = False,
    limit: int = GREP_DEFAULT_LIMIT,
    mode: str = "",
):
    """Full-text search: lines matching ``pattern`` in text files under a directory.

    A cross-platform ``grep -rn``, read-only so it needs no ``--edit``. Engine
    priority is a bundled ripgrep, then ``rg``/``grep`` on ``PATH``, then a
    dependency-free Python walker; force one with ``OE_GREP_BACKEND``.

    ``mode=fast`` (default, or ``OE_GREP_MODE``) lets the engine write the result
    lines. That is exact for an ASCII pattern and for UTF-8 or BOM-marked UTF-16
    files, but a pattern containing non-ASCII characters misses files saved in a
    BOM-less legacy encoding (gbk, gb18030, big5, shift_jis, euc_kr, latin-1),
    which the walker does find; with the last-resort ``grep`` engine even an ASCII
    pattern misses those files, because it reports them as binary. ``mode=strict``
    never misses: such a pattern is searched by the walker alone, an ASCII one only
    uses ripgrep to name the candidate files and reads their lines through the same
    decoder as previews.
    """
    mount = _mount(request, root)
    base = _existing(request, mount, path)
    if not base.is_dir():
        raise HTTPException(status_code=400, detail="Not a directory")
    if not pattern:
        raise HTTPException(status_code=400, detail="pattern must not be empty")
    flags = re.IGNORECASE if ignore_case else 0
    try:
        regex = re.compile(re.escape(pattern) if literal else pattern, flags)
    except re.error as exc:
        raise HTTPException(status_code=400, detail=f"Invalid pattern: {exc}") from exc

    mode = _grep_mode(mode)
    ignore = _settings(request).ignore
    limit = max(1, min(limit, GREP_MAX_LIMIT))
    base_rel = mount.relative(base) if base != mount.path else ""

    backend, tool = _grep_backend()
    result = None
    if tool is None:
        _warn_python_grep()
    elif mode == "fast":
        result = _grep_external(
            backend, tool, base, base_rel, pattern, literal, ignore_case, ignore, limit
        )
    elif backend == "rg" and pattern.isascii():
        # Under strict, ``grep`` is not trusted to name the files either: it has no
        # --crlf, and in a UTF-8 locale it treats a BOM-less legacy file as binary
        # and skips it outright rather than matching its ASCII bytes.
        result = _grep_engine_files(
            tool, base, base_rel, pattern, regex, literal, ignore_case, ignore, limit
        )
        if result is not None:
            backend = "rg+python"
    if result is None:
        backend = "python"
        result = _grep_python(mount, base, regex, ignore, limit)

    matches = result["matches"]
    return _revalidated(
        {
            "root": root,
            "path": base_rel,
            "pattern": pattern,
            "mode": mode,
            "matches": matches,
            "returned": len(matches),
            "truncated": result["truncated"],
            "files_matched": len({item["path"] for item in matches}),
            "backend": backend,
        }
    )
