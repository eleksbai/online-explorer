"""JSON API powering the web UI."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import stat
import sys
import tempfile
import time
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel

from . import __version__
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
)

router = APIRouter()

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


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _settings(request: Request):
    return request.app.state.settings


def _sessions(request: Request) -> Optional[SessionStore]:
    return getattr(request.app.state, "sessions", None)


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
