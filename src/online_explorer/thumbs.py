"""Server-owned thumbnails for the directory grid view.

Two backends produce them, and neither is allowed to touch the mount:

* **Images** go through Pillow, the only heavy Python dependency in the package.
* **Videos** go through the ``ffmpeg`` binary, decoded straight to a single
  JPEG on stdout. ffmpeg is a *system* dependency: it is looked up at startup
  and, when absent, ``/api/capabilities`` says so and the UI draws an icon.

Two rules shape both paths:

* **The server owns size and quality.** A client asks for a *variant* by name
  (``type=tile``) and never for pixels, so every visitor shares one set of bytes
  per file. That keeps the in-memory cache effective and makes the response
  URL-versionable forever.
* **Nothing is ever written next to the user's files.** Thumbnails live in a
  bounded in-process cache; mounted directories stay byte-for-byte untouched.

Callers map the exceptions below onto HTTP statuses.
"""

from __future__ import annotations

import io
import shutil
import subprocess
import threading
from collections import OrderedDict
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Optional, Tuple

import anyio

from .fs import file_ext, probe_image

try:  # pragma: no cover - exercised through the ``enabled`` capability flag
    from PIL import Image, ImageOps

    _PIL_ERROR = getattr(Image, "DecompressionBombError", RuntimeError)
except ImportError:  # pragma: no cover
    Image = None
    ImageOps = None
    _PIL_ERROR = RuntimeError

#: False on a source install without Pillow; ``/api/capabilities`` reports it so
#: the UI falls back to icons instead of issuing requests that must fail.
AVAILABLE = Image is not None

_RESAMPLING = getattr(Image, "Resampling", Image) if AVAILABLE else None


# ---------------------------------------------------------------------------
# Variants (the public contract: clients name one, they do not size one)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ThumbVariant:
    box: int
    jpeg_quality: int


#: ``tile`` is sized for the widest grid tile (~240 CSS px) at 2x device pixel
#: ratio, so the same bytes stay crisp at every density the UI offers.
THUMB_VARIANTS: Dict[str, ThumbVariant] = {
    "tile": ThumbVariant(box=480, jpeg_quality=80),
}
DEFAULT_VARIANT = "tile"

#: Refuse sources far above what a preview needs; decoding one is the only
#: expensive operation this endpoint can be asked for.
MAX_SOURCE_BYTES = 25 * 1024 * 1024
MAX_SOURCE_PIXELS = 40_000_000
#: Formats Pillow cannot decode without extra plugins; the UI routes these
#: itself (SVG straight to /raw, the rest to an icon).
UNSUPPORTED_EXTS = frozenset({"svg", "avif", "heic", "heif"})

#: How many thumbnails may be decoded at once. Everything beyond that waits in a
#: queue instead of being refused: see ``DecodeQueue``.
BUILD_CONCURRENCY = 4

# ---------------------------------------------------------------------------
# Video first frames
# ---------------------------------------------------------------------------

#: A video decode costs a full container open plus one frame, so it gets its own
#: smaller budget: two at a time, and one of them cannot starve image requests.
VIDEO_CONCURRENCY = 2

#: How long a request may wait behind that queue. A photo decodes in tens of
#: milliseconds, so 30 s is hundreds of them; a frame takes up to
#: ``VIDEO_TIMEOUT_S``, so the video allowance covers a dozen. They exist only as
#: a safety valve: an endless pile-up should answer something rather than hold a
#: connection forever.
QUEUE_WAIT_IMAGE_S = 30.0
QUEUE_WAIT_VIDEO_S = 180.0

#: Wall-clock limit for one ffmpeg run. Generous enough for a 4K frame on slow
#: spinning media, short enough that a pathological file cannot hold a worker.
VIDEO_TIMEOUT_S = 15

#: Containers where ffmpeg must hunt past the payload for an index (a non-faststart
#: MP4 keeps its ``moov`` at the end). These bound that hunt instead of the file.
VIDEO_PROBE_BYTES = 8 * 1024 * 1024
VIDEO_PROBE_USEC = 5 * 1000 * 1000

_ffmpeg: Optional[str] = None
_ffmpeg_checked = False


def ffmpeg_binary() -> Optional[str]:
    """Path of the ffmpeg executable, or None when the host has none.

    Looked up once per process: ``$PATH`` does not change under a running server,
    and the grid asks for every visible video on every repaint.
    """
    global _ffmpeg, _ffmpeg_checked
    if not _ffmpeg_checked:
        _ffmpeg = shutil.which("ffmpeg")
        _ffmpeg_checked = True
    return _ffmpeg


def ffmpeg_available() -> bool:
    return ffmpeg_binary() is not None


def _video_quality(jpeg_quality: int) -> int:
    """Map the variant's JPEG quality onto ffmpeg's inverted ``-q:v`` scale.

    ``-q:v`` runs 2 (best) to 31 (worst), so the arithmetic is backwards and
    clamped: a caller that trusts ``tile`` gets the same look as a photo.
    """
    return max(2, min(31, round(31 - 29 * jpeg_quality / 100)))


class DecodeQueue:
    """How many sources may be decoded at once, and who waits for the next slot.

    A request that finds the pool busy joins a queue instead of being turned
    away: ``anyio.Semaphore`` hands permits to its waiters in order, so a client
    is never starved by a burst that arrived behind it. Waiting costs a
    coroutine rather than a worker thread, so a deep queue cannot stall the rest
    of the API, and a browser that gives up mid-wait simply cancels its request.

    One instance lives on ``app.state``: every mount shares the same budget and
    each uvicorn worker keeps its own.
    """

    def __init__(self, images: int = BUILD_CONCURRENCY, videos: int = VIDEO_CONCURRENCY):
        self.image = anyio.Semaphore(images)
        self.video = anyio.Semaphore(videos)

    @asynccontextmanager
    async def slot(self, video: bool = False, timeout: Optional[float] = None):
        """Hold one decode slot, waiting for it to free."""
        sem = self.video if video else self.image
        if timeout is None:
            timeout = QUEUE_WAIT_VIDEO_S if video else QUEUE_WAIT_IMAGE_S
        with anyio.move_on_after(timeout) as deadline:
            await sem.acquire()
        if deadline.cancelled_caught:
            # Only reachable once the queue itself has outlived its budget.
            raise ThumbnailBusy("Too many thumbnails are being generated")
        try:
            yield
        finally:
            sem.release()


class ThumbError(Exception):
    """A thumbnail that cannot be produced, with the status worth returning.

    ``reason`` is the token the endpoint logs: the browser only sees a status
    code, so "waited too long in the queue" and "ffmpeg ran out of time" have to
    survive in the terminal instead.
    """

    status = 500
    reason = "error"
    headers: Optional[dict] = None


class UnknownVariant(ThumbError):
    status = 400


class ThumbnailsDisabled(ThumbError):
    status = 501


class UnsupportedSource(ThumbError):
    status = 415


class SourceTooLarge(ThumbError):
    status = 413


class ThumbnailBusy(ThumbError):
    """The queue never freed a slot within its budget (see ``DecodeQueue``)."""

    status = 503
    reason = "queued"
    headers = {"Retry-After": "5"}


class ThumbnailTimeout(ThumbError):
    """ffmpeg ran out of its wall-clock budget; the file is not worth retrying soon."""

    status = 503
    reason = "timeout"
    headers = {"Retry-After": "5"}


def resolve_variant(name: Optional[str]) -> ThumbVariant:
    variant = THUMB_VARIANTS.get((name or DEFAULT_VARIANT).strip().lower())
    if variant is None:
        raise UnknownVariant(f"Unknown thumbnail type: {name}")
    return variant


# ---------------------------------------------------------------------------
# In-memory LRU
# ---------------------------------------------------------------------------


class ThumbCache:
    """LRU bounded by both entry count and encoded bytes."""

    def __init__(self, max_items: int = 512, max_bytes: int = 32 * 1024 * 1024):
        self.max_items = max_items
        self.max_bytes = max_bytes
        self._entries: "OrderedDict[tuple, Tuple[bytes, str]]" = OrderedDict()
        self._bytes = 0
        self._lock = threading.Lock()
        self.hits = 0
        self.misses = 0
        self.built = 0

    def get(self, key: tuple) -> Optional[Tuple[bytes, str]]:
        with self._lock:
            entry = self._entries.get(key)
            if entry is None:
                self.misses += 1
                return None
            self._entries.move_to_end(key)
            self.hits += 1
            return entry

    def put(self, key: tuple, data: bytes, media_type: str) -> Tuple[bytes, str]:
        with self._lock:
            previous = self._entries.pop(key, None)
            if previous is not None:
                self._bytes -= len(previous[0])
            self._entries[key] = (data, media_type)
            self._bytes += len(data)
            self.built += 1
            while self._entries and (
                len(self._entries) > self.max_items or self._bytes > self.max_bytes
            ):
                _, (dropped, _) = self._entries.popitem(last=False)
                self._bytes -= len(dropped)
        return (data, media_type)

    def __len__(self) -> int:
        with self._lock:
            return len(self._entries)

    def stats(self) -> dict:
        with self._lock:
            return {
                "items": len(self._entries),
                "bytes": self._bytes,
                "hits": self.hits,
                "misses": self.misses,
                "built": self.built,
            }


# ---------------------------------------------------------------------------
# Building
# ---------------------------------------------------------------------------


def check_source(
    target: Path, variant_name: Optional[str], size: int, *, video: bool = False
) -> ThumbVariant:
    """Cheap refusals, run before anything is decoded or looked up in cache."""
    variant = resolve_variant(variant_name)
    if video:
        # A first frame costs one container open, whatever the file size, so the
        # byte and pixel gates that protect image decoding do not apply here.
        if ffmpeg_binary() is None:
            raise ThumbnailsDisabled("Video thumbnails require ffmpeg")
        return variant
    if not AVAILABLE:
        raise ThumbnailsDisabled("Thumbnails require Pillow")
    if file_ext(target.name) in UNSUPPORTED_EXTS:
        raise UnsupportedSource(f"No thumbnail backend for .{file_ext(target.name)}")
    if size > MAX_SOURCE_BYTES:
        raise SourceTooLarge("Image is too large to preview")
    probe = probe_image(target, file_ext(target.name))
    if probe is not None and probe.width * probe.height > MAX_SOURCE_PIXELS:
        raise SourceTooLarge("Image has too many pixels to preview")
    return variant


def _has_alpha(img) -> bool:
    if "A" in img.getbands():
        return True
    return img.mode == "P" and "transparency" in getattr(img, "info", {})


def _encode(img, variant: ThumbVariant) -> Tuple[bytes, str]:
    buffer = io.BytesIO()
    if _has_alpha(img):
        img.convert("RGBA").save(buffer, "PNG", optimize=True, compress_level=6)
        return buffer.getvalue(), "image/png"
    img.convert("RGB").save(
        buffer, "JPEG", quality=variant.jpeg_quality, optimize=True
    )
    return buffer.getvalue(), "image/jpeg"


def build_thumbnail(target: Path, variant: ThumbVariant) -> Tuple[bytes, str]:
    """Decode, straighten and scale one source image. Call inside a slot."""
    try:
        with Image.open(target) as img:
            # Ask the decoder for a reduced scale up front: on a photo directory
            # this is by far the largest CPU saving.
            img.draft(None, (variant.box, variant.box))
            if getattr(img, "n_frames", 1) > 1:
                img.seek(0)
            try:
                # Phone JPEGs are stored rotated; skipping this tilts the grid.
                img = ImageOps.exif_transpose(img)
            except Exception:  # pragma: no cover - broken EXIF blocks
                pass
            img.thumbnail((variant.box, variant.box), _RESAMPLING.LANCZOS)
            return _encode(img, variant)
    except _PIL_ERROR as exc:
        raise SourceTooLarge("Image is too large to preview") from exc
    except (OSError, ValueError) as exc:
        raise UnsupportedSource(f"Cannot read image: {exc}") from exc


def video_command(binary: str, target: Path, variant: ThumbVariant) -> list:
    """The ffmpeg argv for one first frame, written to stdout as JPEG.

    Nothing is created on disk: the ``pipe:1`` output means a read-only mount
    stays read-only, and the arguments never pass through a shell.
    """
    return [
        binary,
        "-hide_banner",
        "-loglevel",
        "error",
        "-nostdin",
        "-probesize",
        str(VIDEO_PROBE_BYTES),
        "-analyzeduration",
        str(VIDEO_PROBE_USEC),
        "-i",
        str(target),
        "-frames:v",
        "1",
        # ffmpeg honours the container's rotation flag by itself, so a portrait
        # phone clip comes out upright without a transpose filter. ``min()`` keeps
        # a small video small, matching Pillow's ``thumbnail`` never upscaling.
        "-vf",
        f"scale='min({variant.box},iw)':'min({variant.box},ih)'"
        ":force_original_aspect_ratio=decrease",
        "-f",
        "image2",
        "-c:v",
        "mjpeg",
        "-q:v",
        str(_video_quality(variant.jpeg_quality)),
        "pipe:1",
    ]


def build_video_frame(target: Path, variant: ThumbVariant) -> Tuple[bytes, str]:
    """Decode a video's first frame. Call inside a slot."""
    binary = ffmpeg_binary()
    if binary is None:
        raise ThumbnailsDisabled("Video thumbnails require ffmpeg")
    try:
        done = subprocess.run(
            video_command(binary, target, variant),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=VIDEO_TIMEOUT_S,
        )
    except subprocess.TimeoutExpired as exc:
        raise ThumbnailTimeout("Video took too long to preview") from exc
    except OSError as exc:
        raise UnsupportedSource(f"Cannot run ffmpeg: {exc}") from exc
    if done.returncode != 0 or not done.stdout:
        # ``-loglevel error`` keeps the last line worth showing; ffmpeg names the
        # input in it, and the caller redacts mount paths.
        lines = done.stderr.decode("utf-8", "replace").strip().splitlines()
        reason = lines[-1] if lines else "no frame decoded"
        raise UnsupportedSource(f"Cannot read video: {reason}")
    return done.stdout, "image/jpeg"


def thumb_key(target: Path, mtime_ns: int, size: int, variant_name: Optional[str]) -> tuple:
    """A key that changes whenever the source or the requested variant does."""
    return (str(target), mtime_ns, size, (variant_name or DEFAULT_VARIANT).lower())
