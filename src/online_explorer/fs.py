"""Filesystem helpers: mount points, path safety, file classification,
image size probing and text decoding.

Everything here is dependency-free so that the core of Online Explorer keeps
working on a bare Python installation.
"""

from __future__ import annotations

import fnmatch
import mimetypes
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

# ---------------------------------------------------------------------------
# File classification
# ---------------------------------------------------------------------------

IMAGE_EXTS = {
    "png", "jpg", "jpeg", "jfif", "gif", "webp", "bmp", "ico", "svg",
    "avif", "heic", "heif", "tif", "tiff",
}
VIDEO_EXTS = {"mp4", "m4v", "webm", "ogv", "mov", "mkv", "avi", "flv", "wmv", "ts"}
AUDIO_EXTS = {"mp3", "wav", "ogg", "oga", "flac", "aac", "m4a", "opus", "wma", "mid", "midi"}
PDF_EXTS = {"pdf"}
MARKDOWN_EXTS = {"md", "markdown", "mdown", "mkd", "mdx"}
HTML_EXTS = {"html", "htm", "xhtml"}
CSV_EXTS = {"csv", "tsv"}
JSON_EXTS = {"json", "jsonc", "geojson", "webmanifest"}
OFFICE_EXTS = {
    "doc", "docx", "xls", "xlsx", "ppt", "pptx",
    "odt", "ods", "odp", "rtf", "epub",
}
ARCHIVE_EXTS = {
    "zip", "rar", "7z", "tar", "gz", "tgz", "bz2", "xz", "zst", "lz4", "jar", "war",
}
FONT_EXTS = {"ttf", "otf", "woff", "woff2", "eot"}

CODE_EXTS = {
    "py", "pyi", "pyw", "js", "mjs", "cjs", "jsx", "ts", "tsx", "vue", "svelte",
    "java", "kt", "kts", "scala", "groovy", "c", "h", "cc", "cpp", "cxx", "hpp",
    "hh", "m", "mm", "cs", "go", "rs", "rb", "php", "swift", "lua", "pl", "r",
    "dart", "ex", "exs", "erl", "hs", "clj", "fs", "vb", "sql", "graphql", "gql",
    "sh", "bash", "zsh", "fish", "ps1", "psm1", "bat", "cmd", "vim",
    "html", "htm", "xhtml", "css", "scss", "sass", "less", "styl",
    "xml", "xsl", "xslt", "svg", "json", "jsonc", "geojson", "yaml", "yml",
    "toml", "ini", "cfg", "conf", "properties", "env", "editorconfig",
    "dockerfile", "containerfile", "makefile", "cmake", "gradle", "gitignore",
    "gitattributes", "npmrc", "nvmrc", "lock", "diff", "patch", "rego", "tf",
    "tfvars", "proto", "asm", "s", "ipynb",
}
PLAIN_TEXT_EXTS = {
    "txt", "text", "log", "rst", "adoc", "asciidoc", "org", "tex", "bib",
    "srt", "vtt", "csv", "tsv", "md", "markdown",
}

#: Files without an extension that are still plain text.
TEXT_FILENAMES = {
    "dockerfile", "containerfile", "makefile", "cmakelists.txt", "license",
    "licence", "notice", "readme", "changelog", "authors", "copying",
    "gitignore", "gitattributes", "gitmodules", "editorconfig", "npmrc",
    "nvmrc", "yarnrc", "pipfile", "procfile", "gemfile", "rakefile",
    "vagrantfile", "justfile", "taskfile", ".env", ".bashrc", ".zshrc",
    ".profile", ".gitconfig", ".vimrc",
}

KIND_BY_EXT: Dict[str, str] = {}
for _ext in IMAGE_EXTS:
    KIND_BY_EXT[_ext] = "image"
for _ext in VIDEO_EXTS:
    KIND_BY_EXT[_ext] = "video"
for _ext in AUDIO_EXTS:
    KIND_BY_EXT[_ext] = "audio"
for _ext in PDF_EXTS:
    KIND_BY_EXT[_ext] = "pdf"
for _ext in MARKDOWN_EXTS:
    KIND_BY_EXT[_ext] = "markdown"
for _ext in ("html", "htm", "xhtml"):
    KIND_BY_EXT[_ext] = "html"
for _ext in CSV_EXTS:
    KIND_BY_EXT[_ext] = "csv"
for _ext in JSON_EXTS:
    KIND_BY_EXT[_ext] = "json"
for _ext in OFFICE_EXTS:
    KIND_BY_EXT[_ext] = "office"
for _ext in ARCHIVE_EXTS:
    KIND_BY_EXT[_ext] = "archive"
for _ext in FONT_EXTS:
    KIND_BY_EXT[_ext] = "font"
for _ext in CODE_EXTS:
    KIND_BY_EXT.setdefault(_ext, "code")
for _ext in PLAIN_TEXT_EXTS:
    KIND_BY_EXT.setdefault(_ext, "text")

EXTRA_MIME = {
    ".md": "text/markdown",
    ".markdown": "text/markdown",
    ".mdx": "text/markdown",
    ".json": "application/json",
    ".jsonc": "application/json",
    ".yaml": "text/yaml",
    ".yml": "text/yaml",
    ".toml": "text/toml",
    ".py": "text/x-python",
    ".ts": "text/typescript",
    ".tsx": "text/typescript",
    ".jsx": "text/jsx",
    ".js": "text/javascript",
    ".mjs": "text/javascript",
    ".vue": "text/plain",
    ".svelte": "text/plain",
    ".log": "text/plain",
    ".csv": "text/csv",
    ".tsv": "text/tab-separated-values",
    ".sh": "text/x-shellscript",
    ".ps1": "text/plain",
    ".bat": "text/plain",
    ".cmd": "text/plain",
    ".ini": "text/plain",
    ".cfg": "text/plain",
    ".conf": "text/plain",
    ".env": "text/plain",
    ".gitignore": "text/plain",
    ".gitattributes": "text/plain",
    ".svg": "image/svg+xml",
    ".wasm": "application/wasm",
    ".webmanifest": "application/manifest+json",
    ".woff2": "font/woff2",
    ".woff": "font/woff",
    ".ttf": "font/ttf",
    ".otf": "font/otf",
}


def file_ext(name: str) -> str:
    """Lower-cased extension without the dot (``README`` -> ``""``)."""
    base = name.rsplit("/", 1)[-1]
    if "." not in base or base.startswith(".") and base.count(".") == 1:
        # ".env" has no extension, it *is* the name
        return ""
    return base.rsplit(".", 1)[-1].lower()


def kind_for(name: str, is_dir: bool = False) -> str:
    """Coarse file category used by the UI to pick an icon / previewer."""
    if is_dir:
        return "dir"
    ext = file_ext(name)
    if ext in KIND_BY_EXT:
        return KIND_BY_EXT[ext]
    if not ext or name.lower() in TEXT_FILENAMES:
        return "text"
    return "binary"


def is_textual(name: str, is_dir: bool = False) -> bool:
    return kind_for(name, is_dir) in {
        "code", "text", "markdown", "json", "csv", "html", "pdf",
    } or file_ext(name) in CSV_EXTS


def mime_for(name: str) -> str:
    ext = "." + file_ext(name) if file_ext(name) else ""
    if ext in EXTRA_MIME:
        return EXTRA_MIME[ext]
    guessed, _ = mimetypes.guess_type(name)
    return guessed or "application/octet-stream"


def version_matches(raw: Optional[str], mtime: float) -> bool:
    """True when a ``?v=`` query still matches the file's current mtime.

    URLs carry the mtime with millisecond precision, so a small tolerance keeps
    a version the client saw immutable even when the float round-trips loosely.
    """
    if not raw:
        return False
    try:
        return abs(float(raw) - mtime) <= 0.0015
    except ValueError:
        return False


# ---------------------------------------------------------------------------
# Mount points
# ---------------------------------------------------------------------------


class MountError(ValueError):
    """Raised when a path escapes its mount or is otherwise invalid."""


@dataclass(frozen=True)
class Mount:
    """A directory exposed under ``/r/<name>``."""

    name: str
    path: Path

    def resolve(self, rel: str) -> Path:
        """Resolve ``rel`` inside this mount, refusing escapes."""
        rel = (rel or "").replace("\\", "/").strip("/")
        if "\x00" in rel:
            raise MountError("Invalid path")
        # A drive letter or NTFS alternate data stream would escape the mount.
        if ":" in rel:
            raise MountError("Invalid path")
        try:
            candidate = self.path if not rel else (self.path / rel)
            resolved = candidate.resolve()
        except (OSError, RuntimeError) as exc:  # pragma: no cover - exotic FS
            raise MountError(f"Cannot resolve path: {exc}") from exc
        if resolved != self.path and self.path not in resolved.parents:
            raise MountError("Path is outside of the shared directories")
        return resolved

    def relative(self, absolute: Path) -> str:
        return absolute.relative_to(self.path).as_posix()

    def contains(self, candidate: Path) -> bool:
        """True when *candidate* resolves to a location inside this mount.

        Used to hide symlinks and junctions that point outside the shared
        directory tree even though the link itself lives inside it.
        """
        try:
            resolved = candidate.resolve()
        except (OSError, RuntimeError):
            return False
        return resolved == self.path or self.path in resolved.parents


def normalize_ignore(patterns: Optional[Sequence[str]]) -> Tuple[str, ...]:
    """Flatten ``--ignore`` values into unique glob patterns.

    Every value may hold several comma-separated patterns, so both
    ``--ignore a --ignore b`` and ``--ignore a,b`` work. Surrounding
    slashes and ``./`` prefixes are dropped because patterns are matched
    against mount-relative paths.
    """
    result: List[str] = []
    for value in patterns or ():
        for part in str(value).replace("\\", "/").split(","):
            part = part.strip()
            while part.startswith("./"):
                part = part[2:]
            part = part.strip("/")
            if not part or part in (".", ".."):
                continue
            if part not in result:
                result.append(part)
    return tuple(result)


def is_ignored(patterns: Sequence[str], rel: str) -> bool:
    """True when *rel* or one of its parents matches an ignore pattern.

    Patterns are matched against each path segment (``node_modules`` hides
    it at any depth) and against the relative path (``src/generated``
    targets one subtree). ``fnmatch`` compares case-insensitively on
    Windows, mirroring the filesystem.
    """
    rel = (rel or "").replace("\\", "/").strip("/")
    if not patterns or not rel:
        return False
    parts = rel.split("/")
    for index, name in enumerate(parts, 1):
        current = "/".join(parts[:index])
        for pattern in patterns:
            name_pattern = pattern[3:] if pattern.startswith("**/") else pattern
            if fnmatch.fnmatch(name, name_pattern) or fnmatch.fnmatch(current, pattern):
                return True
    return False


def _unique_name(base: str, taken: set) -> str:
    if base not in taken:
        return base
    index = 2
    while f"{base}-{index}" in taken:
        index += 1
    return f"{base}-{index}"


def build_mounts(directories: Optional[Sequence[os.PathLike]]) -> List[Mount]:
    """Turn CLI arguments into validated, uniquely named mounts."""
    dirs = list(directories or [])
    if not dirs:
        dirs = [os.getcwd()]
    mounts: List[Mount] = []
    taken: set = set()
    seen: set = set()
    for directory in dirs:
        path = Path(directory).expanduser()
        try:
            resolved = path.resolve(strict=True)
        except FileNotFoundError as exc:
            raise MountError(f"Directory does not exist: {directory}") from exc
        if not resolved.is_dir():
            raise MountError(f"Not a directory: {directory}")
        if resolved in seen:
            continue
        seen.add(resolved)
        base = resolved.name or "root"
        name = _unique_name(base, taken)
        taken.add(name)
        mounts.append(Mount(name=name, path=resolved))
    return mounts


# ---------------------------------------------------------------------------
# Image dimensions (no Pillow dependency)
# ---------------------------------------------------------------------------


def _png_size(head: bytes) -> Optional[Tuple[int, int]]:
    if len(head) >= 24 and head[:8] == b"\x89PNG\r\n\x1a\n" and head[12:16] == b"IHDR":
        return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")
    return None


def _gif_size(head: bytes) -> Optional[Tuple[int, int]]:
    if head[:6] in (b"GIF87a", b"GIF89a") and len(head) >= 10:
        return int.from_bytes(head[6:8], "little"), int.from_bytes(head[8:10], "little")
    return None


def _bmp_size(head: bytes) -> Optional[Tuple[int, int]]:
    if head[:2] == b"BM" and len(head) >= 26:
        width = int.from_bytes(head[18:22], "little", signed=True)
        height = int.from_bytes(head[22:26], "little", signed=True)
        return abs(width), abs(height)
    return None


def _webp_size(head: bytes) -> Optional[Tuple[int, int]]:
    if head[:4] != b"RIFF" or head[8:12] != b"WEBP" or len(head) < 30:
        return None
    chunk = head[12:16]
    if chunk == b"VP8 ":
        return (
            int.from_bytes(head[26:28], "little") & 0x3FFF,
            int.from_bytes(head[28:30], "little") & 0x3FFF,
        )
    if chunk == b"VP8L" and len(head) >= 25:
        bits = int.from_bytes(head[21:25], "little")
        return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
    if chunk == b"VP8X" and len(head) >= 30:
        width = int.from_bytes(head[24:27], "little") + 1
        height = int.from_bytes(head[27:30], "little") + 1
        return width, height
    return None


def _ico_size(head: bytes) -> Optional[Tuple[int, int]]:
    if head[:4] != b"\x00\x00\x01\x00" or len(head) < 8:
        return None
    width = head[6] or 256
    height = head[7] or 256
    return width, height


def _jpeg_size(handle) -> Optional[Tuple[int, int]]:
    handle.seek(2)
    sof_markers = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}
    while True:
        byte = handle.read(1)
        if not byte:
            return None
        if byte != b"\xff":
            continue
        marker = handle.read(1)
        while marker == b"\xff":
            marker = handle.read(1)
        if not marker:
            return None
        code = marker[0]
        if code in (0xD8, 0x01) or 0xD0 <= code <= 0xD7:
            continue
        length_bytes = handle.read(2)
        if len(length_bytes) < 2:
            return None
        length = int.from_bytes(length_bytes, "big")
        if code in sof_markers:
            info = handle.read(5)
            if len(info) < 5:
                return None
            return int.from_bytes(info[3:5], "big"), int.from_bytes(info[1:3], "big")
        if length < 2:
            return None
        handle.seek(length - 2, os.SEEK_CUR)


_SVG_SIZE_RE = re.compile(
    r"""<svg\b[^>]*?\bwidth\s*=\s*["']\s*([\d.]+)(?:px)?\s*["']"""
    r"""[^>]*?\bheight\s*=\s*["']\s*([\d.]+)(?:px)?\s*["']""",
    re.IGNORECASE | re.DOTALL,
)
_SVG_VIEWBOX_RE = re.compile(
    r"""<svg\b[^>]*?\bviewBox\s*=\s*["']\s*[-\d.]+[\s,]+[-\d.]+[\s,]+([\d.]+)[\s,]+([\d.]+)\s*["']""",
    re.IGNORECASE | re.DOTALL,
)


def _svg_size(path: Path) -> Optional[Tuple[int, int]]:
    try:
        with path.open("rb") as handle:
            data = handle.read(8192).decode("utf-8", "ignore")
    except OSError:
        return None
    match = _SVG_SIZE_RE.search(data) or _SVG_VIEWBOX_RE.search(data)
    if not match:
        return None
    try:
        return int(float(match.group(1))), int(float(match.group(2)))
    except ValueError:  # pragma: no cover - defensive
        return None


@dataclass
class ImageInfo:
    width: int
    height: int
    format: str

    def as_dict(self) -> Dict[str, object]:
        return {"width": self.width, "height": self.height, "format": self.format}


def probe_image(path: Path, ext: str) -> Optional[ImageInfo]:
    """Best-effort image dimensions from file headers."""
    try:
        with path.open("rb") as handle:
            head = handle.read(64)
            size: Optional[Tuple[int, int]] = None
            fmt = ext.upper()
            if ext == "png":
                size, fmt = _png_size(head), "PNG"
            elif ext == "gif":
                size, fmt = _gif_size(head), "GIF"
            elif ext == "bmp":
                size, fmt = _bmp_size(head), "BMP"
            elif ext == "webp":
                size, fmt = _webp_size(head), "WebP"
            elif ext == "ico":
                size, fmt = _ico_size(head), "ICO"
            elif ext in ("jpg", "jpeg", "jfif"):
                size, fmt = _jpeg_size(handle), "JPEG"
            elif ext == "svg":
                size, fmt = _svg_size(path), "SVG"
        if size and size[0] > 0 and size[1] > 0:
            return ImageInfo(width=size[0], height=size[1], format=fmt)
    except OSError:
        return None
    return None


# ---------------------------------------------------------------------------
# Text decoding
# ---------------------------------------------------------------------------

_BOMS = (
    (b"\x00\x00\xfe\xff", "utf-32"),
    (b"\xff\xfe\x00\x00", "utf-32"),
    (b"\xef\xbb\xbf", "utf-8"),
    (b"\xfe\xff", "utf-16"),
    (b"\xff\xfe", "utf-16"),
)
_FALLBACK_ENCODINGS = ("utf-8", "gb18030", "big5", "shift_jis", "euc_kr", "latin-1")


class BinaryFileError(ValueError):
    pass


def looks_binary(data: bytes) -> bool:
    if data.startswith((b"\xff\xfe", b"\xfe\xff", b"\x00\x00\xfe\xff")):
        return False
    if not data:
        return False
    if b"\x00" in data[:8192]:
        return True
    sample = data[:8192]
    control = sum(1 for byte in sample if byte < 9 or 13 < byte < 32)
    return control / len(sample) > 0.05


def decode_text(data: bytes) -> Tuple[str, str, bool]:
    """Decode bytes into text, returning ``(text, encoding, had_bom)``."""
    for bom, encoding in _BOMS:
        if data.startswith(bom):
            if encoding in ("utf-16", "utf-32"):
                return data.decode(encoding, "replace"), encoding, True
            return data[len(bom):].decode(encoding, "replace"), encoding, True
    for encoding in _FALLBACK_ENCODINGS:
        try:
            return data.decode(encoding), encoding, False
        except (UnicodeDecodeError, LookupError):
            continue
    return data.decode("utf-8", "replace"), "utf-8", False


def count_lines(text: str) -> int:
    if not text:
        return 0
    return text.count("\n") + (0 if text.endswith("\n") else 1)


def encode_text(text: str, encoding: str, bom: bool = False) -> bytes:
    """Inverse of :func:`decode_text`, falling back to UTF-8 when needed."""
    normalized = encoding or "utf-8"
    if normalized in ("utf-16", "utf-32"):
        payload = text.encode(normalized)
        return payload
    if normalized == "utf-8" and bom:
        return b"\xef\xbb\xbf" + text.encode("utf-8")
    try:
        return text.encode(normalized)
    except (UnicodeEncodeError, LookupError):
        return text.encode("utf-8")


def human_size(num: float) -> str:
    units = ["B", "KB", "MB", "GB", "TB"]
    value = float(num)
    for unit in units:
        if value < 1024 or unit == units[-1]:
            if unit == "B":
                return f"{int(value)} B"
            return f"{value:.1f} {unit}".replace(".0 ", " ")
        value /= 1024
    return f"{num} B"
