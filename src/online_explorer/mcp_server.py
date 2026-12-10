"""Model Context Protocol (MCP) server for Online Explorer.

Online Explorer is, at heart, an HTTP JSON API over one or more mounted
directories. This module wraps that API as MCP tools so any MCP-capable agent
can browse, read, search and (when the explorer allows it) edit files without
knowing the HTTP details.

Two ways to reach an explorer:

* **Remote** - point at an already-running server::

      online-explorer-mcp --url http://127.0.0.1:8000 [--password SECRET]

* **Embedded** - start a private, local-only explorer inside this process and
  share the given directories (no separate command to run)::

      online-explorer-mcp --mount ./docs --mount ./assets --edit

  With no ``--url`` and no ``--mount`` it embeds the current directory.

The transport is stdio, so this is meant to be launched by an MCP host (see the
``mcp`` extra and the ``online-explorer-mcp`` console script). Only JSON-RPC
messages go to stdout; every log line goes to stderr.

Requires the ``mcp`` package::

    pip install 'online-explorer[mcp]'
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import socket
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

try:  # pragma: no cover - import-time environment probe
    from . import __version__
except Exception:  # pragma: no cover - running from a loose source tree
    __version__ = "0.0.0"

# --- MCP SDK import shim ---------------------------------------------------
# ``mcp`` v1 exposes ``FastMCP``; v2 renamed it to ``MCPServer``. Support both
# so the server tracks whichever the host environment happens to provide.
try:
    try:
        from mcp.server.fastmcp import FastMCP  # type: ignore
        from mcp.server.fastmcp.exceptions import ToolError  # type: ignore
    except (ModuleNotFoundError, ImportError):
        from mcp.server.mcpserver import MCPServer as FastMCP  # type: ignore
        from mcp.server.mcpserver.exceptions import ToolError  # type: ignore
except (ModuleNotFoundError, ImportError) as _exc:  # pragma: no cover
    raise SystemExit(
        "online-explorer-mcp needs the 'mcp' package.\n"
        "Install it with:  pip install 'online-explorer[mcp]'\n"
        "   or:            uv tool install 'online-explorer[mcp]'"
    ) from _exc


SERVER_NAME = "online-explorer"
COOKIE_NAME = "oe_session"
DEFAULT_TIMEOUT = 30.0

INSTRUCTIONS = (
    "Online Explorer exposes one or more mounted directories over a stable JSON "
    "API; these tools wrap it.\n"
    "Conventions: every tool takes 'root' (a mounted directory name from "
    "list_roots) and a mount-relative 'path' (posix-style, no leading slash; "
    "'..', absolute paths and drive letters are rejected). Paths never contain "
    "the on-disk location unless the server was started with --absolute.\n"
    "Read tools (list_directory, stat_path, read_text, read_text_chunk, search, "
    "grep, get_file_url, list_roots, get_capabilities) always work. 'search' "
    "matches file NAMES; 'grep' matches file CONTENTS (regex or literal, "
    "recursive; grep mode=strict when the pattern has non-ASCII characters and "
    "the files may be saved without a BOM in a legacy encoding). Write tools "
    "(save_text, write_file, make_directory, rename, delete) require the "
    "explorer to run with --edit (embedded mode: pass --edit to "
    "online-explorer-mcp); otherwise they fail with a 403.\n"
    "Typical flow: get_capabilities -> list_roots -> list_directory/search/grep "
    "-> stat_path/read_text. For text over 2 MB use read_text_chunk. Use "
    "get_file_url to hand back a clickable link."
)


def _log(message: str) -> None:
    """Write a log line to stderr (stdout is reserved for JSON-RPC)."""
    print(f"[online-explorer-mcp] {message}", file=sys.stderr, flush=True)


# ---------------------------------------------------------------------------
# HTTP client for the explorer JSON API
# ---------------------------------------------------------------------------


class ExplorerError(RuntimeError):
    """A failed call to the explorer, with a client-facing message."""

    def __init__(self, message: str, status: Optional[int] = None) -> None:
        super().__init__(message)
        self.status = status


def _encode_multipart(fieldname: str, filename: str, data: bytes) -> Tuple[bytes, str]:
    """Build a single-file ``multipart/form-data`` body (ASCII-safe boundary)."""
    boundary = "----OnlineExplorerMCP" + uuid.uuid4().hex
    safe_name = filename.replace("\\", "/").replace('"', "").replace("\x00", "")
    head = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="{fieldname}"; filename="'
    ).encode("utf-8") + safe_name.encode("utf-8") + (
        '"\r\nContent-Type: application/octet-stream\r\n\r\n'
    ).encode("utf-8")
    tail = f"\r\n--{boundary}--\r\n".encode("utf-8")
    return head + data + tail, f"multipart/form-data; boundary={boundary}"


class ExplorerClient:
    """A tiny dependency-free client for the explorer's HTTP JSON API.

    Uses ``urllib`` from the standard library so the MCP server adds nothing
    beyond the ``mcp`` package itself. Keeps the session cookie issued by
    ``POST /api/session`` and replays it on every later request.
    """

    def __init__(
        self,
        base_url: str,
        password: Optional[str] = None,
        timeout: float = DEFAULT_TIMEOUT,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.password = password
        self.timeout = timeout
        self._cookie: Optional[str] = None

    # -- plumbing ----------------------------------------------------------

    def _absorb_cookies(self, headers) -> None:
        try:
            values = headers.get_all("Set-Cookie") or []
        except AttributeError:  # pragma: no cover - defensive
            values = [headers.get("Set-Cookie")] if headers.get("Set-Cookie") else []
        for raw in values:
            first = raw.split(";", 1)[0].strip()
            if not first.startswith(f"{COOKIE_NAME}="):
                continue
            value = first[len(COOKIE_NAME) + 1:]
            self._cookie = f"{COOKIE_NAME}={value}" if value else None

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: Optional[Dict[str, Any]] = None,
        json_body: Optional[Dict[str, Any]] = None,
        raw_body: Optional[bytes] = None,
        extra_headers: Optional[Dict[str, str]] = None,
    ) -> Any:
        url = self.base_url + path
        if params:
            clean = {k: v for k, v in params.items() if v is not None}
            if clean:
                url += "?" + urllib.parse.urlencode(clean, doseq=True)
        headers: Dict[str, str] = {"Accept": "application/json"}
        if self._cookie:
            headers["Cookie"] = self._cookie
        data: Optional[bytes] = None
        if json_body is not None:
            data = json.dumps(json_body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        elif raw_body is not None:
            data = raw_body
        if extra_headers:
            headers.update(extra_headers)

        request = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                body = response.read()
                self._absorb_cookies(response.headers)
        except urllib.error.HTTPError as exc:
            body = exc.read()
            self._absorb_cookies(exc.headers)
            raise self._http_error(exc.code, body) from None
        except urllib.error.URLError as exc:
            reason = getattr(exc, "reason", exc)
            raise ExplorerError(
                f"Cannot reach Online Explorer at {self.base_url}: {reason}. "
                "Is the server running? For a self-contained server, start "
                "online-explorer-mcp with --mount DIR instead of --url."
            ) from None
        except TimeoutError as exc:  # pragma: no cover - slow server
            raise ExplorerError(f"Timed out contacting {self.base_url}") from exc

        if not body:
            return {}
        try:
            return json.loads(body.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return body.decode("utf-8", "replace")

    def _http_error(self, status: int, body: bytes) -> ExplorerError:
        detail: Any = None
        code = None
        try:
            payload = json.loads(body.decode("utf-8"))
            if isinstance(payload, dict):
                detail = payload.get("detail")
                code = payload.get("code")
        except (ValueError, UnicodeDecodeError):
            payload = None
        if isinstance(detail, str) and detail:
            text = detail
        else:
            text = body.decode("utf-8", "replace").strip()[:400] or f"HTTP {status}"
        if status == 401 and code in ("auth_required", "bad_password"):
            text = (
                "Password required by the server. Restart online-explorer-mcp "
                "with --password (or set OE_PASSWORD) matching the explorer's "
                "--password."
            )
        elif status == 403 and isinstance(detail, str) and "disabled" in detail:
            text = (
                detail
                + " (start the explorer with --edit; embedded mode: pass --edit "
                "to online-explorer-mcp)"
            )
        return ExplorerError(f"[{status}] {text}", status=status)

    # -- auth --------------------------------------------------------------

    def session_status(self) -> Dict[str, Any]:
        result = self._request("GET", "/api/session")
        return result if isinstance(result, dict) else {}

    def login(self) -> None:
        """Exchange the password for a session cookie (no-op without one)."""
        if self.password is None:
            return
        self._request("POST", "/api/session", json_body={"password": self.password})

    # -- read API ----------------------------------------------------------

    def capabilities(self) -> Any:
        return self._request("GET", "/api/capabilities")

    def roots(self) -> Any:
        return self._request("GET", "/api/roots")

    def list_dir(self, root: str, path: str = "") -> Any:
        return self._request("GET", "/api/list", params={"root": root, "path": path})

    def stat(self, root: str, path: str) -> Any:
        return self._request("GET", "/api/stat", params={"root": root, "path": path})

    def read_text(self, root: str, path: str) -> Any:
        return self._request("GET", "/api/text", params={"root": root, "path": path})

    def read_chunk(
        self,
        root: str,
        path: str,
        offset: int = 0,
        lines: int = 2000,
        encoding: Optional[str] = None,
        v: Optional[float] = None,
        size: Optional[int] = None,
    ) -> Any:
        return self._request(
            "GET",
            "/api/text/chunk",
            params={
                "root": root,
                "path": path,
                "offset": offset,
                "lines": lines,
                "encoding": encoding,
                "v": v,
                "size": size,
            },
        )

    def search(self, root: str, q: str, limit: int = 200) -> Any:
        return self._request(
            "GET", "/api/search", params={"root": root, "q": q, "limit": limit}
        )

    def grep(
        self,
        root: str,
        pattern: str,
        path: str = "",
        ignore_case: bool = False,
        literal: bool = False,
        limit: int = 200,
        mode: str = "fast",
    ) -> Any:
        return self._request(
            "GET",
            "/api/grep",
            params={
                "root": root,
                "pattern": pattern,
                "path": path,
                "ignore_case": "true" if ignore_case else "false",
                "literal": "true" if literal else "false",
                "limit": limit,
                "mode": mode,
            },
        )

    # -- write API (server must run with --edit) ---------------------------

    def save_text(
        self,
        root: str,
        path: str,
        content: str,
        encoding: str = "utf-8",
        bom: bool = False,
        if_mtime: Optional[float] = None,
    ) -> Any:
        return self._request(
            "PUT",
            "/api/text",
            params={"root": root, "path": path},
            json_body={
                "content": content,
                "encoding": encoding,
                "bom": bom,
                "if_mtime": if_mtime,
            },
        )

    def upload(self, root: str, folder: str, filename: str, data: bytes) -> Any:
        body, content_type = _encode_multipart("files", filename, data)
        return self._request(
            "POST",
            "/api/upload",
            params={"root": root, "path": folder},
            raw_body=body,
            extra_headers={"Content-Type": content_type},
        )

    def make_directory(self, root: str, path: str, name: str) -> Any:
        return self._request(
            "POST", "/api/mkdir", params={"root": root}, json_body={"path": path, "name": name}
        )

    def rename(self, root: str, path: str, name: str) -> Any:
        return self._request(
            "POST", "/api/rename", params={"root": root}, json_body={"path": path, "name": name}
        )

    def delete(self, root: str, path: str) -> Any:
        return self._request(
            "POST", "/api/delete", params={"root": root}, json_body={"path": path}
        )


# ---------------------------------------------------------------------------
# Optional embedded explorer (uvicorn in a background thread)
# ---------------------------------------------------------------------------


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


class EmbeddedExplorer:
    """Run a private, local-only explorer inside this process."""

    def __init__(
        self,
        directories: Sequence[str],
        *,
        allow_edit: bool = False,
        ignore: Sequence[str] = (),
        expose_absolute_paths: bool = False,
        host: str = "127.0.0.1",
        port: Optional[int] = None,
    ) -> None:
        self.directories = list(directories) or ["."]
        self.allow_edit = allow_edit
        self.ignore = list(ignore)
        self.expose_absolute_paths = expose_absolute_paths
        self.host = host
        self.port = port or _free_port()
        self.url = f"http://{self.host}:{self.port}"
        self._server = None
        self._thread: Optional[threading.Thread] = None

    def start(self) -> str:
        import uvicorn

        from .app import create_app
        from .fs import build_mounts, normalize_ignore

        mounts = build_mounts(self.directories)
        app = create_app(
            mounts,
            allow_edit=self.allow_edit,
            allow_upload=self.allow_edit,
            expose_absolute_paths=self.expose_absolute_paths,
            ignore=normalize_ignore(self.ignore),
        )
        config = uvicorn.Config(
            app,
            host=self.host,
            port=self.port,
            log_level="warning",
            access_log=False,
        )
        self._server = uvicorn.Server(config)
        self._thread = threading.Thread(target=self._server.run, daemon=True)
        self._thread.start()
        self._wait_ready()
        names = ", ".join(mount.name for mount in mounts)
        _log(
            f"embedded explorer at {self.url} (roots: {names}; "
            f"edit={'on' if self.allow_edit else 'off'})"
        )
        return self.url

    def _wait_ready(self, timeout: float = 15.0) -> None:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if self._server is not None and getattr(self._server, "started", False):
                return
            if self._thread is not None and not self._thread.is_alive():
                raise RuntimeError("embedded explorer thread exited during startup")
            try:
                with socket.create_connection((self.host, self.port), 0.25):
                    return
            except OSError:
                time.sleep(0.05)
        raise RuntimeError(f"embedded explorer did not start on {self.url}")

    def stop(self) -> None:
        if self._server is not None:
            self._server.should_exit = True
        if self._thread is not None:
            self._thread.join(timeout=3)


# ---------------------------------------------------------------------------
# Tool helpers
# ---------------------------------------------------------------------------


def _clean_rel(path: str) -> str:
    """Normalize a mount-relative path (posix separators, no leading ./ or /)."""
    cleaned = (path or "").replace("\\", "/").strip()
    while cleaned.startswith("./"):
        cleaned = cleaned[2:]
    return cleaned.strip("/")


def _split_path(path: str) -> Tuple[str, str]:
    folder, _, name = path.rpartition("/")
    return folder, name


def _quote(segment: str) -> str:
    return urllib.parse.quote(segment, safe="")


def _run(func: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
    """Call *func*, converting any failure into a clean MCP ``ToolError``.

    The MCP stdio loop treats an unexpected exception as fatal, so every tool
    funnels through here to guarantee only ``ToolError`` ever escapes.
    """
    try:
        return func(*args, **kwargs)
    except ToolError:
        raise
    except ExplorerError as exc:
        raise ToolError(str(exc)) from None
    except Exception as exc:  # noqa: BLE001 - report, never crash the transport
        raise ToolError(f"{type(exc).__name__}: {exc}") from None


def _write_file_impl(
    client: ExplorerClient,
    root: str,
    path: str,
    content: Optional[str],
    b64: Optional[str],
) -> Any:
    if (content is None) == (b64 is None):
        raise ExplorerError("Provide exactly one of 'content' (text) or 'base64' (bytes).")
    if b64 is not None:
        try:
            data = base64.b64decode(b64, validate=True)
        except Exception as exc:  # noqa: BLE001
            raise ExplorerError(f"Invalid base64: {exc}") from None
    else:
        data = (content or "").encode("utf-8")
    folder, filename = _split_path(path)
    if not filename:
        raise ExplorerError("'path' must end with a file name.")
    return client.upload(root, folder, filename, data)


def _file_url_impl(client: ExplorerClient, root: str, path: str, download: bool) -> Dict[str, str]:
    base = client.base_url
    rel = "/".join(_quote(part) for part in path.split("/") if part)
    raw = f"{base}/raw/{_quote(root)}/{rel}"
    result = {
        "browser": f"{base}/r/{_quote(root)}/{rel}",
        "raw": raw,
    }
    if download:
        result["download"] = raw + "?download=true"
    return result


# ---------------------------------------------------------------------------
# Server construction
# ---------------------------------------------------------------------------


def build_server(client: ExplorerClient) -> Any:
    """Create the MCP server and register every tool bound to *client*."""
    try:
        server = FastMCP(SERVER_NAME, instructions=INSTRUCTIONS, version=__version__)
    except TypeError:  # pragma: no cover - older SDK without a version kwarg
        server = FastMCP(SERVER_NAME, instructions=INSTRUCTIONS)

    tool = server.tool()

    # -- read-only tools ---------------------------------------------------

    @tool
    def get_capabilities() -> dict:
        """Server version and which capabilities are enabled (edit/upload/auth)."""
        return _run(client.capabilities)

    @tool
    def list_roots() -> dict:
        """List the mounted root names. Every other tool needs one as 'root'."""
        return _run(client.roots)

    @tool
    def list_directory(root: str, path: str = "") -> dict:
        """List a directory's entries (name, path, type, kind, size, mtime).

        root: a name from list_roots. path: mount-relative folder ('' = the root).
        """
        return _run(client.list_dir, root, _clean_rel(path))

    @tool
    def stat_path(root: str, path: str) -> dict:
        """Metadata for one path: size, mime, mode, timestamps; image dimensions and text stats when relevant."""
        return _run(client.stat, root, _clean_rel(path))

    @tool
    def read_text(root: str, path: str) -> dict:
        """Read a text file (up to 2 MB). Returns content plus encoding/lines/chars; fails 415 on binary files."""
        return _run(client.read_text, root, _clean_rel(path))

    @tool
    def read_text_chunk(
        root: str,
        path: str,
        offset: int = 0,
        lines: int = 2000,
        encoding: Optional[str] = None,
        v: Optional[float] = None,
        size: Optional[int] = None,
    ) -> dict:
        """Stream one line-aligned slice of a large text file.

        Start at offset 0, then feed the returned next_offset back in until eof.
        Pass v (mtime) and size from an earlier read to get a 409 if the file
        changed on disk meanwhile. encoding is required after the first chunk.
        """
        return _run(client.read_chunk, root, _clean_rel(path), offset, lines, encoding, v, size)

    @tool
    def search(root: str, q: str, limit: int = 200) -> dict:
        """Search file and folder NAMES under a root (case-insensitive substring). limit is clamped to 1..1000."""
        return _run(client.search, root, q, limit)

    @tool
    def grep(
        root: str,
        pattern: str,
        path: str = "",
        ignore_case: bool = False,
        literal: bool = False,
        limit: int = 200,
        mode: str = "fast",
    ) -> dict:
        """Full-text search of file CONTENTS under a directory, recursively (a cross-platform 'grep -rn').

        root: a name from list_roots. path: mount-relative directory to search ('' = the whole root).
        pattern: a regular expression; set literal=true to match it as a fixed string, ignore_case=true for case-insensitive.
        Respects the server's --ignore globs and skips binary files, dot-folders and noise dirs (.git, node_modules, ...).
        Returns matching lines with their file path and 1-based line number. Read-only; does not require --edit.
        mode=fast lets the search engine write the result lines and is the fastest; the 'backend' field says which one answered (rg / grep / rg+python / python). Fast misses hits whose pattern contains non-ASCII characters in files saved without a BOM in a legacy encoding (gbk, gb18030, big5, shift_jis, euc_kr, latin-1). Pass mode=strict for such a target: it never misses, because a non-ASCII pattern is then searched by the built-in walker and an ASCII one only uses ripgrep to name the files.
        """
        return _run(client.grep, root, pattern, _clean_rel(path), ignore_case, literal, limit, mode)

    @tool
    def get_file_url(root: str, path: str, download: bool = False) -> dict:
        """Shareable URLs for a path: browser view (/r/...) and direct raw file (/raw/...). Computed locally, no round-trip."""
        return _run(_file_url_impl, client, root, _clean_rel(path), download)

    # -- write tools (require the explorer to run with --edit) -------------

    @tool
    def save_text(
        root: str,
        path: str,
        content: str,
        encoding: str = "utf-8",
        bom: bool = False,
        if_mtime: Optional[float] = None,
    ) -> dict:
        """Overwrite an EXISTING text file (requires --edit). To create a new file use write_file.

        Pass if_mtime (the mtime from read_text) to get a 409 conflict instead of
        clobbering a file that changed on disk since it was read.
        """
        return _run(client.save_text, root, _clean_rel(path), content, encoding, bom, if_mtime)

    @tool
    def write_file(
        root: str,
        path: str,
        content: Optional[str] = None,
        base64: Optional[str] = None,
    ) -> dict:
        """Create or overwrite a file, making parent folders as needed (requires --edit).

        Provide text via 'content' OR raw bytes via 'base64' (not both). Overwrites
        without asking. path is the mount-relative target file, e.g. 'notes/new.md'.
        """
        return _run(_write_file_impl, client, root, _clean_rel(path), content, base64)

    @tool
    def make_directory(root: str, path: str, name: str) -> dict:
        """Create a folder called 'name' inside directory 'path' (requires --edit). path='' for the root."""
        return _run(client.make_directory, root, _clean_rel(path), name)

    @tool
    def rename(root: str, path: str, name: str) -> dict:
        """Rename a file or folder in place to 'name' (requires --edit). 409 if the new name already exists."""
        return _run(client.rename, root, _clean_rel(path), name)

    @tool
    def delete(root: str, path: str) -> dict:
        """Delete a file, or a folder and everything inside it (requires --edit). The mount root cannot be deleted."""
        return _run(client.delete, root, _clean_rel(path))

    return server


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="online-explorer-mcp",
        description=(
            "MCP server exposing Online Explorer's file API as tools for AI "
            "agents. Connect to a running server with --url, or start a private "
            "embedded one with --mount."
        ),
        epilog=(
            "examples:\n"
            "  online-explorer-mcp --url http://127.0.0.1:8000\n"
            "  online-explorer-mcp --url https://host:port --password SECRET\n"
            "  online-explorer-mcp --mount ./docs --mount ./assets --edit\n"
            "  online-explorer-mcp            # embed the current directory, read-only\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--url",
        default=os.environ.get("OE_URL"),
        help="base URL of a running Online Explorer (default: env OE_URL); "
        "when omitted, an embedded server is started instead",
    )
    parser.add_argument(
        "--password",
        default=os.environ.get("OE_PASSWORD"),
        help="access password if the server requires one (default: env OE_PASSWORD)",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=float(os.environ.get("OE_TIMEOUT", DEFAULT_TIMEOUT)),
        help=f"per-request timeout in seconds (default: {DEFAULT_TIMEOUT:g})",
    )
    parser.add_argument(
        "--mount",
        action="append",
        default=[],
        metavar="DIR",
        help="embedded mode: directory to share (repeatable); used only when "
        "--url is not given. With neither, the current directory is embedded.",
    )
    parser.add_argument(
        "-E",
        "--edit",
        action="store_true",
        help="embedded mode: enable the write tools (edit/create/rename/delete/upload)",
    )
    parser.add_argument(
        "--ignore",
        action="append",
        default=[],
        metavar="PATTERN",
        help="embedded mode: hide paths matching this glob (repeatable / comma-separated)",
    )
    parser.add_argument(
        "--absolute",
        action="store_true",
        help="embedded mode: expose absolute on-disk paths (default: hidden)",
    )
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="embedded mode: interface to bind (default: 127.0.0.1, local-only)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=None,
        help="embedded mode: port to bind (default: an available port)",
    )
    parser.add_argument(
        "-V", "--version", action="version", version=f"%(prog)s {__version__}"
    )
    return parser


def main(argv: Optional[List[str]] = None) -> None:
    args = build_parser().parse_args(argv)

    embedded: Optional[EmbeddedExplorer] = None
    if args.url:
        base_url = args.url
        _log(f"connecting to Online Explorer at {base_url}")
    else:
        directories = args.mount or ["."]
        embedded = EmbeddedExplorer(
            directories,
            allow_edit=args.edit,
            ignore=args.ignore,
            expose_absolute_paths=args.absolute,
            host=args.host,
            port=args.port,
        )
        try:
            base_url = embedded.start()
        except Exception as exc:  # noqa: BLE001 - startup must report clearly
            _log(f"failed to start the embedded explorer: {exc}")
            raise SystemExit(1) from exc

    client = ExplorerClient(base_url, password=args.password, timeout=args.timeout)

    # Establish a session up front when we can, but never fail hard: the host
    # may start us before the explorer is reachable, and tools report errors.
    try:
        status = client.session_status()
        if status.get("required"):
            if args.password:
                client.login()
                _log("authenticated with the access password")
            else:
                _log(
                    "WARNING: the server requires a password but none was given; "
                    "tools will fail with 401 until --password/OE_PASSWORD is set."
                )
    except ExplorerError as exc:
        _log(f"startup session check failed: {exc}")

    server = build_server(client)
    try:
        server.run("stdio")
    finally:
        if embedded is not None:
            embedded.stop()


if __name__ == "__main__":  # pragma: no cover
    main()
