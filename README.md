# Online Explorer

[![English](https://img.shields.io/badge/English-blue)](https://github.com/eleksbai/online-explorer/blob/main/README.md)
[![简体中文](https://img.shields.io/badge/简体中文-lightgrey)](https://github.com/eleksbai/online-explorer/blob/main/README.zh-CN.md)

**Browse, preview and edit local files in your browser — a batteries-included replacement for `python -m http.server`.**

[![PyPI version](https://img.shields.io/pypi/v/online-explorer.svg)](https://pypi.org/project/online-explorer/)
[![Python versions](https://img.shields.io/pypi/pyversions/online-explorer.svg)](https://pypi.org/project/online-explorer/)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)

Turn any directory (or several at once) into a polished web file manager with a single command: a directory tree on the left, file previews on the right, URLs that map one-to-one to file paths, previews for common formats, file properties, and optional in-browser editing, uploads, renaming and deletion.

Read-only by default, listening on `0.0.0.0:8000` (same as `python -m http.server`); add `-H 127.0.0.1` for local-only access, or `--password` when sharing on a network.

---

## Features

- **Multiple mounts**: share several directories in one run and switch between them from the top bar.
- **File tree**: lazy-loading tree navigation with filtering and global file-name search (`Enter`).
- **Full-text content search**: `/api/grep` and the MCP `grep` tool search file contents recursively, as a regex or a fixed string. `mode=fast` (the default) has ripgrep write the result lines, which is exact for ASCII patterns and UTF-8 or BOM-marked UTF-16 files; `mode=strict` never misses a hit, because ripgrep detects an encoding only from a BOM and so misses a non-ASCII pattern in a file saved without one in a legacy encoding (gbk/gb18030, big5, shift_jis, euc_kr, latin-1). `OE_GREP_MODE` changes the default. In the browser, the sidebar search box has **Name** / **Content** tabs: content search groups the hits by file, toggles `fast`/`strict` above the results, and clicking a hit opens the file scrolled to that line (large files load forward to it automatically).
- **Resizable sidebar and mobile support**: drag the sidebar's right edge to resize (double-click to reset, the width is remembered); narrow screens switch to a drawer that starts collapsed, closes on backdrop click or `Esc`, and hides automatically after navigating into a directory.
- **URLs are paths**: the current file path lives in the address bar (`/r/<root>/<path>`); share or bookmark it and a refresh restores the same view.
- **Rich previews**: images, video, audio, PDF, Markdown, HTML, CSV, JSON, code/text, SVG, and more.
- **Chunked previews for large files**: code/plain text over 2 MB loads the first 2000 lines, then keeps loading as you scroll with continuous line numbers; if the file changes meanwhile you are asked to reload instead of mixing old and new content.
- **File properties**: click ⓘ for size, MIME type, permissions and timestamps, with the mount-relative path ready to copy; images add dimensions, format and aspect ratio; text adds encoding, line and character counts.
- **Online editing (off by default)**: code/text previews and the editor show line numbers by default (click the gutter to hide them); the edit button toggles the editor and asks to save unsaved changes; `Ctrl+S` saves; external modifications are detected with a 409 conflict.
- **New folder (off by default)**: click "New folder" in a directory's toolbar and enter a name to create it in the current directory; enabled by `--edit`, with the same name checks as renaming and a 409 conflict for existing names.
- **Rename (off by default)**: rename files and folders from the toolbar, a listing row or the properties drawer; enabled by `--edit`, and existing names are rejected with a 409 conflict.
- **Delete (off by default)**: remove files and folders (folders go with everything inside them) from the toolbar, a listing row or the properties drawer; enabled by `--edit`, and the UI asks for confirmation first.
- **Uploads (off by default)**: button, drag-and-drop and clipboard-paste uploads — a pasted image lands in the folder on screen as `pasted-<timestamp>.<ext>`, keeping the real name when the clipboard carried one — including whole folders (directory structure preserved); overwriting existing files asks for confirmation.
- **Ignored paths**: `--ignore` hides matching files and directories from the tree, listings and search; globs can be repeated or comma-separated (e.g. `--ignore node_modules --ignore '*.log'`), and ignored paths cannot be opened, uploaded or renamed into, or deleted.
- **Grid view with thumbnails**: a directory switches between list and grid from the toolbar, and the choice is remembered. Image entries show a real thumbnail and video entries show their **first frame** (marked with a play badge); the size and quality are fixed on the server (one variant, Pillow for photos, `ffmpeg` for video), so the tile-density slider only rescales the same bytes and never re-requests them; because the grid stretches its tiles to fill the row, that slider counts *columns*, and both its limits and its starting point are measured from the width the listing actually has — so every position is a layout you can see. Thumbnails are cached in three layers — an immutable browser cache keyed by the file version, a per-page element cache, and a bounded in-memory LRU on the server — so a warm client asks only for what it is actually missing, and **nothing is ever written into the shared directories**. SVG is rasterized by the browser from `/raw`; HEIC/AVIF, sources above 25 MB / 40 MP and videos on a host without `ffmpeg` fall back to an icon.
- **Theme**: light, dark or follow the system (the default); the choice is remembered, applied before the first paint, and while following the system the page reacts when the OS switches.
- **No imaging dependency for metadata**: image dimensions still come from a built-in header parser; Pillow is used only for the grid thumbnails above. Video first frames shell out to a `ffmpeg` binary if the host has one — it is detected at startup, never installed by pip, and videos simply keep their icon when it is missing.
- **Optional access password (off by default)**: with `--password`, every file and API request requires the password first; the session lives in a browser cookie and ends when the browser closes, and the UI offers a lock action at any time.
- **Relaxed mode (optional)**: `--public-files` keeps direct `/raw/<root>/<file>` links open without a session, so third-party tools and APIs can fetch files by URL; directory browsing, the JSON API, properties and text previews still require the password.
- **Security**: path traversal protection (`..`, absolute paths, drive letters, NTFS data streams, symlinks/junctions pointing outside), absolute paths are not exposed to the browser by default, optional access password, HTML previews run in a sandboxed iframe.

## Installation

Requires Python 3.10+.

```bash
# Recommended: install as a standalone command-line tool
uv tool install online-explorer

# Or with pipx
pipx install online-explorer

# Or into the current environment
pip install online-explorer
```

## Quick start

```bash
# Share the current directory (defaults to http://127.0.0.1:8000, also reachable on the LAN)
online-explorer

# Restrict access to this machine
online-explorer -H 127.0.0.1

# Choose a port
online-explorer -p 8080

# Mount several directories: the first one opens by default
online-explorer ./docs ./assets ~/notes

# Enable editing, folder creation, uploading and deleting
online-explorer . --edit

# Hide noise from the tree, listings and search (repeatable / comma-separated globs)
online-explorer . --ignore node_modules --ignore '*.log'

# Require an access password (recommended when sharing on a network)
online-explorer . -P my-secret

# Without a value it prompts securely (no shell history entry)
online-explorer . --password

# Relaxed mode: keep the password, but leave /raw file links open for third-party clients
online-explorer . --password --public-files

# The module form works too
python -m online_explorer .
```

The banner lists the address of every root:

```
  Online Explorer v0.1.261205

  Local   http://127.0.0.1:8000
  Network http://192.168.1.10:8000
  Roots
    online-explorer D:\code\online-explorer
    src            D:\code\online-explorer\src
  Edit    enabled   Upload enabled
  Auth    password required
  Press Ctrl+C to stop.
```

## Command line options

| Option | Description |
| --- | --- |
| `DIR ...` | Directories to share, one or more; defaults to the current directory; the first one is the default root |
| `-p, --port PORT` | Port to listen on, default `8000` |
| `-H, --host HOST` | Interface to bind, default `0.0.0.0` (all interfaces, like `python -m http.server`); use `127.0.0.1` for local-only access |
| `-E, --edit` | Allow editing text files and creating folders, uploading, renaming and deleting files in the browser (off by default) |
| `--ignore PATTERN` | Hide matching files and directories from the tree, listings and search; repeat the flag or separate patterns with commas (globs such as `node_modules` or `*.log`) |
| `-P, --password [PASSWORD]` | Require an access password; omitting the value prompts securely (recommended, so the password stays out of shell history) |
| `--public-files` | Relaxed auth: keep `/raw/<root>/<file>` links open without a password even when one is set, so third-party tools can fetch files by direct URL; directory browsing and the API stay protected |
| `--absolute` | Send absolute paths of shared directories and files to the browser (hidden by default, relative paths only) |
| `-v, --verbose` | Log application events to stderr at DEBUG level (thumbnail rejections, search backend); warnings such as a thumbnail that could not be built are printed either way. Nothing is ever written to disk |
| `-V, --version` | Print the version |

## Supported formats

| Type | Formats | Preview |
| --- | --- | --- |
| Images | PNG, JPEG, GIF, WebP, BMP, ICO, SVG, AVIF | Original image; click to toggle "fit to window / original size" |
| Video | MP4, WebM, MOV, M4V, OGV, etc. | Native browser player (with Range seeking) |
| Audio | MP3, WAV, OGG, FLAC, M4A, AAC, etc. | Native browser player |
| PDF | PDF | Built-in browser PDF viewer |
| Markdown | `.md` `.markdown` `.mdx` | Rendered preview / source toggle, relative images and links work |
| Web pages | `.html` `.htm` | Sandboxed iframe preview / source toggle |
| Tables | `.csv` `.tsv` | Rendered table / raw text toggle |
| JSON | `.json` `.jsonc` `.geojson` | Formatted highlighting / raw content toggle |
| Code | Python, JavaScript, TypeScript, Go, Rust, Java, C/C++, Shell, SQL, YAML, TOML, etc. | Line numbers + syntax highlighting; over 2 MB, loaded in 2000-line chunks while scrolling |
| Other | Any file | Properties + download |

> Video/audio playback depends on the browser's codec support; Office documents, archives, fonts etc. are offered as downloads.

## Interface

- **Left**: root switcher, file tree, live filter and global search; the sidebar is resizable and becomes a collapsible drawer on narrow screens.
- **Right**: a directory listing with `名称 / 大小 / 修改时间` column headers, the file preview and the editor, all under the breadcrumbs and toolbar actions (new folder, upload, download, copy content, edit, rename, delete, properties, copy link, refresh). The listing spans the full width by default; a single click previews an entry in a resizable pane on the right and a double click opens it.
- **File properties**: the toolbar ⓘ — also on a listing row and in the preview pane header — opens a drawer on the right, where every path has a copy button; images include a thumbnail and dimensions; absolute paths are hidden unless the server is started with `--absolute`.
- **Page title**: the browser tab shows the current relative path (e.g. `src/online_explorer/static`), or `Online Explorer` at a root.

### Keyboard shortcuts

| Shortcut | Action |
| --- | --- |
| `/` | Focus the search box |
| `Enter` (in the search box) | Global search |
| `Esc` | Close the properties drawer / leave search / cancel editing / close the preview pane; on mobile, collapse the sidebar drawer first |
| `Ctrl/Cmd + S` | Save the file being edited |
| `Ctrl/Cmd + B` | Collapse / expand the sidebar |
| `Ctrl/Cmd + V` | Upload the image on the clipboard into the folder on screen (needs `--edit`) |

## Caching and bandwidth

Built for bandwidth-limited or high-latency networks; every cache invalidates automatically when files change:

- **HTML shell**: `index.html` is served `no-store`, so every load is fresh.
- **Frontend assets**: `style.css`, `app.js` etc. are referenced with a content fingerprint (`?v=...`) and served as one-year `immutable`; the fingerprint changes with the files, so upgrades never serve stale scripts.
- **File previews/media**: image, video and PDF URLs carry `?v=<mtime>`, so a version is never transferred twice; when the file changes on disk, a refresh requests a new URL and forces a fresh download. Requests without a version are served `no-cache`.
- **Directory listings, properties, text, search**: responses carry `ETag` and `no-cache`; unchanged payloads return `304 Not Modified` with headers only.
- **Large text files**: code/plain text over 2 MB is requested in 2000-line (or 512 KB) chunks, so only the visible range travels; requests carry the file mtime and return `409` if the file changed while browsing, never splicing old and new content.
- **Grid thumbnails**: one request per tile, put straight on the `<img>` — no client-side queue, timer or retry. Concurrency is the server's job: past its 4 image / 2 video decode slots a request waits on a fair queue and is answered as soon as a slot frees, so a photo directory costs latency instead of showing broken tiles, and the waiting never occupies a worker thread the rest of the API needs. `503` is only the valve for a queue that waited out its whole budget (30 s for images, 180 s for video frames); a `4xx` is final and leaves the file icon.
- The server honours `If-None-Match` and `If-Modified-Since`; Range requests (video etc.) are unaffected.

So a normal refresh only pulls what changed, and everything else comes from the browser cache or 304 responses; after external changes, refresh the page or reopen the directory to see the latest content.

## Security notes

- Listens on `0.0.0.0` by default: anyone who can reach the port on the same LAN can browse the shared directories, and with `--edit` can also modify or delete files. Use it only on trusted networks and prefer `--password`.
- API responses only contain relative paths by default: `/api/roots` and `/api/stat` never reveal on-disk locations, and paths inside error messages are rewritten to `/r/<root>/...`; pass `--absolute` if you really need them.
- Add `-H 127.0.0.1` for local-only use. On Windows the firewall may prompt the first time you bind `0.0.0.0`; allow it to reach the app from other devices.
- Every path is resolved and verified to stay inside its mount, blocking `..`, absolute paths, Windows drive letters and NTFS data streams; symlinks / Windows junctions pointing outside the shared tree are hidden from listings and search and cannot be accessed.
- Password protection covers all `/api/*` and `/raw/*` requests (including images, video and other static content); without a session the page only loads the login screen. A successful login issues a random token in an `HttpOnly`, `SameSite=Strict` **session cookie** that ends with the browser and expires after 12 hours by default.
- With `--public-files`, direct `/raw/<root>/<file>` links need no password: anyone who knows the exact URL can download that file. Directories, missing paths, unknown roots and paths hidden by `--ignore` still require the password, so hidden files never leak through status-code differences; make sure the shared directories hold nothing sensitive before enabling it.
- The password is compared in plaintext and kept in memory, unencrypted: it only keeps casual visitors out and is no substitute for HTTPS or a real authentication system. Failed logins add a fixed delay to slow guessing.
- HTML files preview inside a `sandbox` iframe; opening `/raw/...` directly behaves like `python -m http.server`.
- Full-text search (`/api/grep`) prefers a **bundled ripgrep** (the wheel ships the official `rg` 16.0.0 for macOS arm64, Windows x86_64 and Linux x86_64/aarch64; ripgrep is MIT/Unlicense, see `vendor/ripgrep/`), then a system `ripgrep`/`grep` on `PATH`, and finally a built-in Python walker (which logs a one-time warning when it has to be used). The binary is run without a shell — the pattern and an in-mount directory are passed as arguments — it is self-checked with `rg --version`, and every match is re-checked against the mount boundary and `--ignore` before it is returned. Set `OE_GREP_BACKEND=python` to always use the walker.

## Agent integration (MCP)

Online Explorer is, at heart, a JSON API over your directories, so an AI agent can drive it directly instead of shelling out. [`llms.txt`](llms.txt) is a machine-readable capability declaration (the full HTTP API plus the MCP tools) meant to be handed to an LLM.

An MCP server wraps the same API as tools over stdio. Install the optional extra, then either point it at a running server or let it start a private, local-only one in-process:

```bash
pip install 'online-explorer[mcp]'

# Remote: talk to an already-running explorer (can be on another host)
online-explorer-mcp --url http://127.0.0.1:8000 [--password SECRET]

# Embedded: start a private explorer in this process (one command, no separate server)
online-explorer-mcp --mount ./docs --mount ./assets --edit
```

It exposes 14 tools: `get_capabilities`, `list_roots`, `list_directory`, `stat_path`, `read_text`, `read_text_chunk`, `search` (by file name), `grep` (full-text content search), `get_file_url`, and (when the server runs with `--edit`) `save_text`, `write_file`, `make_directory`, `rename`, `delete`. Every tool takes a `root` name and a mount-relative `path`; the same path-safety, `--ignore` and password rules apply. See [`llms.txt`](llms.txt) for arguments, responses and an example host configuration.

## Development

The project uses [uv](https://docs.astral.sh/uv/) for dependency management:

```bash
uv sync                 # create the virtualenv and install dependencies (including the dev group)
uv run pytest           # run the tests
uv run python -m online_explorer . --edit
uv build                # build sdist + wheel (version taken from the git tag)
```

Running from the source tree needs no install: `main.py` puts `src/` on `sys.path` and forwards every argument to the CLI, so `python main.py ./docs --edit` is the same command as `online-explorer ./docs --edit`. Use the interpreter that has the dependencies — plain `python3 main.py` works after `pip install -e .` (or with the deps installed globally), otherwise prefer `uv run python main.py`. Without an installed distribution the banner reports the version as `0.0.0` (hatch-vcs reads it from the package metadata), and full-text search falls back to a system `rg`/`grep` unless `uv build` has unpacked the bundled ripgrep into `src/online_explorer/_bin`.

The version comes from git tags through [hatch-vcs](https://github.com/ofek/hatch-vcs); `pyproject.toml` never stores a hand-maintained version number.

Layout:

```
main.py             # run from source: python main.py [DIR ...] (forwards to cli.main)
src/online_explorer/
├── cli.py          # CLI entry point and startup banner
├── app.py          # FastAPI app factory, SPA routes, raw file responses, session middleware
├── api.py          # JSON API (session / list / stat / text / save / mkdir / rename / delete / upload / search)
├── auth.py         # password session tokens (in-memory, expiry and revocation)
├── fs.py           # mounts, path safety, ignore patterns, file classification, image sizes, text encodings
├── logs.py         # terminal logging: one stderr handler, `-v` for DEBUG, no files
├── mcp_server.py   # MCP server wrapping the JSON API as agent tools (optional `mcp` extra)
├── thumbs.py       # grid thumbnails: server-fixed variants, in-memory LRU (Pillow, plus ffmpeg for video)
└── static/         # frontend (plain HTML/CSS/JS, no build step)
tests/              # pytest tests
```

[`AGENTS.md`](AGENTS.md) holds the conventions for agents and contributors. The one that surprises people: the frontend in `static/` and the API are served by the same package, so neither side carries compatibility branches for the other's version — change the pair together.

## Publishing to PyPI

Releases run through GitHub Actions (`.github/workflows/publish.yml`): pushing a `v*` tag runs the tests, builds with `uv build`, and uploads through PyPI Trusted Publishing (OIDC, no API token).

The version is derived from the tag by hatch-vcs, so `pyproject.toml` never stores it. Tags follow `v<major>.<minor>.<YYMMDD>[.<n>]`, e.g. `v0.1.261205`; to publish again on the same day, append an incrementing suffix (`v0.1.261205.1`).

One-time setup:

1. GitHub repository Settings → Environments: create an environment named `pypi`
2. PyPI → project `online-explorer` → Publishing → add a pending publisher:
   - Repository: `eleksbai/online-explorer`
   - Workflow name: `publish.yml`
   - Environment name: `pypi`

```bash
# 1. Commit and push first: the tag must point to the latest main commit
git push

# 2. Tag: v<major>.<minor>.<YYMMDD>, e.g. v0.1.261205
git tag v0.1.261205

# 3. Push the tag to trigger the publish
git push origin v0.1.261205

# If a release went wrong: fix it on main and tag again with an incremented suffix
git tag v0.1.261205.1
git push origin v0.1.261205.1
```

Note: the tag must point to the latest `main` commit and match `v<major>.<minor>.<YYMMDD>[.<n>]`; published versions cannot be overwritten or reused on PyPI.

## License

[Apache-2.0](LICENSE)
