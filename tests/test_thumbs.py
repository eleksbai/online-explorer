"""Thumbnail endpoint and cache behaviour (``GET /api/thumb``)."""

from __future__ import annotations

import io
import shutil
import subprocess
from pathlib import Path

import anyio
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from online_explorer import build_mounts, create_app
from online_explorer import thumbs as thumbs_mod
from online_explorer.thumbs import ThumbCache

BOX = thumbs_mod.THUMB_VARIANTS["tile"].box
FFMPEG = shutil.which("ffmpeg")

#: Video frames come from a system binary, not a Python package: hosts without
#: ffmpeg must still pass the image half of the suite and skip the other half.
needs_ffmpeg = pytest.mark.skipif(FFMPEG is None, reason="requires the ffmpeg binary")


def write_image(path: Path, *, mode: str = "RGB", size=(900, 600), color=(200, 30, 30)) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new(mode, size, color).save(path)


def write_video(path: Path, *, size: str = "320x240") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            FFMPEG,
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            f"testsrc=size={size}:rate=10:duration=0.4",
            "-pix_fmt",
            "yuv420p",
            "-y",
            str(path),
        ],
        check=True,
    )


@pytest.fixture()
def root(tmp_path: Path) -> Path:
    base = tmp_path / "pics"
    base.mkdir()
    write_image(base / "photo.jpg")
    write_image(base / "logo.png", mode="RGBA", size=(60, 40), color=(0, 128, 0, 128))
    (base / "notes.txt").write_text("plain text\n", encoding="utf-8")
    (base / "vector.svg").write_text('<svg width="10" height="10"></svg>', encoding="utf-8")
    (base / "hidden").mkdir()
    write_image(base / "hidden" / "secret.jpg")
    return base


@pytest.fixture()
def client(root: Path) -> TestClient:
    return TestClient(create_app(build_mounts([root]), ignore=["hidden"]))


@pytest.fixture()
def video_client(tmp_path: Path) -> TestClient:
    base = tmp_path / "clips"
    base.mkdir()
    write_video(base / "clip.mp4")
    write_video(base / "wide.mp4", size="1280x400")
    write_video(base / "tall.mp4", size="240x320")
    write_image(base / "photo.jpg")
    (base / "broken.mp4").write_bytes(b"this is not a container\n")
    (base / "song.mp3").write_bytes(b"not really audio\n")
    return TestClient(create_app(build_mounts([base])))


def mtime(client: TestClient, path: str, root: str = "pics") -> str:
    data = client.get("/api/stat", params={"root": root, "path": path}).json()
    return f"{float(data['mtime']):.3f}"


def get(client: TestClient, path: str, root: str = "pics", **extra):
    params = {"root": root, "path": path, "v": mtime(client, path, root)}
    params.update(extra)
    return client.get("/api/thumb", params=params)


def busy_pool(client: TestClient, monkeypatch, *, video: bool = False) -> None:
    """Take away every slot of one pool and shorten the wait a request may spend.

    The budget is what makes an exhausted pool observable in a test: the request
    has to queue first and only answer 503 once that queue itself ran out of time.
    """
    name = "video" if video else "image"
    monkeypatch.setattr(client.app.state.thumb_queue, name, anyio.Semaphore(0))
    monkeypatch.setattr(thumbs_mod, f"QUEUE_WAIT_{name.upper()}_S", 0.05)


def test_thumbnail_scales_to_the_server_variant(client: TestClient) -> None:
    res = get(client, "photo.jpg")
    assert res.status_code == 200
    assert res.headers["content-type"].startswith("image/jpeg")
    image = Image.open(io.BytesIO(res.content))
    assert max(image.size) <= BOX
    assert min(image.size) == round(BOX * 600 / 900)


def test_thumbnail_keeps_alpha_as_png(client: TestClient) -> None:
    res = get(client, "logo.png")
    assert res.status_code == 200
    assert res.headers["content-type"].startswith("image/png")
    assert Image.open(io.BytesIO(res.content)).mode == "RGBA"


def test_thumbnail_is_immutable_only_for_the_pinned_version(client: TestClient) -> None:
    assert "immutable" in get(client, "photo.jpg").headers["cache-control"]
    stale = get(client, "photo.jpg", v="1.0")
    assert stale.headers["cache-control"] == "private, no-cache"
    assert "immutable" not in client.get(
        "/api/thumb", params={"root": "pics", "path": "photo.jpg"}
    ).headers["cache-control"]


def test_thumbnail_ignores_client_size_requests(client: TestClient) -> None:
    """Size and quality belong to the server; asking for more changes nothing."""
    version = mtime(client, "photo.jpg")
    base = {"root": "pics", "path": "photo.jpg", "v": version}
    plain = client.get("/api/thumb", params=base).content
    assert plain
    for extra in ({"size": "100000"}, {"width": "4000", "height": "4000"}, {"box": "9"}):
        assert client.get("/api/thumb", params={**base, **extra}).content == plain
    # Asking without a type lands on the same server-owned variant.
    assert client.get("/api/thumb", params={"root": "pics", "path": "photo.jpg"}).content == plain


def test_thumbnail_rejects_unknown_type(client: TestClient) -> None:
    assert get(client, "photo.jpg", type="jumbo").status_code == 400


def test_thumbnail_rejects_non_images(client: TestClient) -> None:
    assert get(client, "notes.txt").status_code == 415


def test_thumbnail_rejects_unsupported_formats(client: TestClient) -> None:
    # The UI never asks for these: SVG is shown straight from /raw.
    assert get(client, "vector.svg").status_code == 415


def test_thumbnail_rejects_directories(client: TestClient) -> None:
    res = client.get(
        "/api/thumb", params={"root": "pics", "path": "", "v": "1"}
    )
    assert res.status_code == 400


def test_thumbnail_unknown_root_and_path(client: TestClient) -> None:
    assert client.get("/api/thumb", params={"root": "nope", "path": "photo.jpg"}).status_code == 404
    assert client.get(
        "/api/thumb", params={"root": "pics", "path": "gone.png", "v": "1"}
    ).status_code == 404


def test_thumbnail_respects_ignore(client: TestClient) -> None:
    # Hidden paths are invisible, not merely forbidden.
    res = client.get(
        "/api/thumb",
        params={"root": "pics", "path": "hidden/secret.jpg", "v": "1"},
    )
    assert res.status_code == 404


def test_thumbnail_gates_oversized_sources(client, monkeypatch) -> None:
    monkeypatch.setattr(thumbs_mod, "MAX_SOURCE_BYTES", 16)
    res = get(client, "photo.jpg")
    assert res.status_code == 413
    monkeypatch.setattr(thumbs_mod, "MAX_SOURCE_BYTES", 10 * 1024 * 1024)
    monkeypatch.setattr(thumbs_mod, "MAX_SOURCE_PIXELS", 10)
    assert get(client, "photo.jpg").status_code == 413


def test_thumbnail_rejects_undecodable_image(client: TestClient) -> None:
    (client.app.state.mounts["pics"].path / "broken.png").write_bytes(
        b"\x89PNG\r\n\x1a\n" + b"\x00" * 40
    )
    assert client.get(
        "/api/thumb",
        params={"root": "pics", "path": "broken.png", "v": "1"},
    ).status_code == 415


def test_answers_from_cache_when_slots_are_busy(client, monkeypatch) -> None:
    get(client, "photo.jpg")  # warm the cache
    busy_pool(client, monkeypatch)
    assert get(client, "photo.jpg").status_code == 200
    res = get(client, "logo.png")
    assert res.status_code == 503
    assert res.headers["retry-after"] == "5"


def test_decode_queue_serves_its_waiters_in_order() -> None:
    """A full pool is waited out, not refused, and nobody is starved."""
    queue = thumbs_mod.DecodeQueue(images=1, videos=1)
    order: list = []

    async def worker(index: int) -> None:
        async with queue.slot(timeout=5):
            order.append(index)
            await anyio.sleep(0.02)

    async def scenario() -> None:
        async with anyio.create_task_group() as group:
            for index in range(3):
                group.start_soon(worker, index)
                await anyio.sleep(0.005)  # register the waiters one by one

    anyio.run(scenario)
    assert order == [0, 1, 2]


def test_decode_queue_gives_up_only_after_its_budget() -> None:
    queue = thumbs_mod.DecodeQueue(images=0, videos=0)

    async def scenario() -> None:
        async with queue.slot(timeout=0.02):
            raise AssertionError("a slot was handed out although none existed")

    with pytest.raises(thumbs_mod.ThumbnailBusy):
        anyio.run(scenario)


def test_head_answers_without_transferring(client, monkeypatch) -> None:
    """``HEAD`` says what a ``GET`` would return, and waits for a slot like one."""
    head = client.head(
        "/api/thumb",
        params={"root": "pics", "path": "photo.jpg", "v": mtime(client, "photo.jpg")},
    )
    assert head.status_code == 200
    assert not head.content
    assert head.headers["content-type"].startswith("image/jpeg")
    assert int(head.headers["content-length"]) == len(get(client, "photo.jpg").content)
    # A path that will never work says so, so the client stops retrying.
    assert client.head(
        "/api/thumb", params={"root": "pics", "path": "notes.txt", "v": "1"}
    ).status_code == 415
    # A busy server asks for a delay instead of a defeat.
    busy_pool(client, monkeypatch)
    busy = client.head(
        "/api/thumb",
        params={"root": "pics", "path": "logo.png", "v": mtime(client, "logo.png")},
    )
    assert busy.status_code == 503
    assert int(busy.headers["retry-after"]) > 0


def test_cache_holds_one_entry_per_file_version(client: TestClient) -> None:
    cache = client.app.state.thumbs
    assert len(cache) == 0
    get(client, "photo.jpg")
    get(client, "photo.jpg")
    stats = cache.stats()
    assert len(cache) == 1
    assert stats["built"] == 1
    assert stats["hits"] >= 1


def test_cache_invalidates_when_the_file_changes(client: TestClient) -> None:
    cache = client.app.state.thumbs
    path = client.app.state.mounts["pics"].path / "photo.jpg"
    get(client, "photo.jpg")
    assert len(cache) == 1
    path.touch()
    get(client, "photo.jpg")
    assert len(cache) == 2  # the stale version lingers until the LRU drops it
    assert cache.stats()["built"] == 2


def test_capabilities_declare_the_variant() -> None:
    client = TestClient(create_app(build_mounts([Path(__file__).parent])))
    data = client.get("/api/capabilities").json()
    assert data["thumbs"]["enabled"] is thumbs_mod.AVAILABLE
    assert data["thumbs"]["type"] == "tile"
    assert data["thumbs"]["video"] is thumbs_mod.ffmpeg_available()


def test_thumb_cache_evicts_by_items_and_bytes() -> None:
    items = ThumbCache(max_items=3, max_bytes=10 * 1024 * 1024)
    for index in range(5):
        items.put(("k", index), b"x" * 100, "image/jpeg")
    assert len(items) == 3
    assert items.get(("k", 0)) is None
    assert items.get(("k", 4)) is not None

    sized = ThumbCache(max_items=100, max_bytes=250)
    for index in range(5):
        sized.put(("k", index), b"x" * 100, "image/jpeg")
    assert len(sized) == 2
    assert sized.stats()["bytes"] <= 250


# ---------------------------------------------------------------------------
# Video first frames
# ---------------------------------------------------------------------------


@needs_ffmpeg
def test_video_first_frame_is_a_jpeg_tile(video_client: TestClient) -> None:
    res = get(video_client, "clip.mp4", root="clips")
    assert res.status_code == 200
    assert res.headers["content-type"].startswith("image/jpeg")
    assert res.headers["cache-control"].startswith("private, max-age=31536000")
    assert Image.open(io.BytesIO(res.content)).size == (320, 240)


@needs_ffmpeg
def test_video_frame_fits_the_box_without_upscaling(video_client: TestClient) -> None:
    wide = Image.open(io.BytesIO(get(video_client, "wide.mp4", root="clips").content))
    assert wide.size == (480, 150)
    # Pillow's thumbnail() never enlarges either, so a small source stays small.
    assert Image.open(io.BytesIO(get(video_client, "tall.mp4", root="clips").content)).size == (
        240,
        320,
    )


@needs_ffmpeg
def test_video_frame_is_cached_like_an_image(video_client: TestClient) -> None:
    cache = video_client.app.state.thumbs
    get(video_client, "clip.mp4", root="clips")
    get(video_client, "clip.mp4", root="clips")
    assert len(cache) == 1
    assert cache.stats()["built"] == 1


@needs_ffmpeg
def test_video_frame_rebuilds_after_the_file_changes(video_client: TestClient) -> None:
    cache = video_client.app.state.thumbs
    target = video_client.app.state.mounts["clips"].path / "clip.mp4"
    get(video_client, "clip.mp4", root="clips")
    target.touch()
    get(video_client, "clip.mp4", root="clips")
    assert cache.stats()["built"] == 2


@needs_ffmpeg
def test_broken_video_answers_415_without_leaking_paths(video_client: TestClient) -> None:
    res = get(video_client, "broken.mp4", root="clips")
    assert res.status_code == 415
    # ffmpeg quotes the input in its error text; the browser must not learn it.
    assert str(video_client.app.state.mounts["clips"].path) not in res.json()["detail"]


@needs_ffmpeg
def test_non_media_kinds_are_still_refused(video_client: TestClient) -> None:
    assert get(video_client, "song.mp3", root="clips").status_code == 415
    assert get(video_client, "photo.jpg", root="clips").status_code == 200


@needs_ffmpeg
def test_missing_ffmpeg_reports_thumbnails_disabled(video_client: TestClient, monkeypatch) -> None:
    monkeypatch.setattr(thumbs_mod, "ffmpeg_binary", lambda: None)
    res = get(video_client, "clip.mp4", root="clips")
    assert res.status_code == 501
    assert "ffmpeg" in res.json()["detail"]


@needs_ffmpeg
def test_slow_decode_backs_off(video_client: TestClient, monkeypatch) -> None:
    def hang(*_args, **_kwargs):
        raise subprocess.TimeoutExpired(["ffmpeg"], thumbs_mod.VIDEO_TIMEOUT_S)

    monkeypatch.setattr(subprocess, "run", hang)
    res = get(video_client, "clip.mp4", root="clips")
    assert res.status_code == 503
    assert res.headers["retry-after"] == "5"


@needs_ffmpeg
def test_a_saturated_video_pool_leaves_images_alone(video_client: TestClient, monkeypatch) -> None:
    busy_pool(video_client, monkeypatch, video=True)
    assert get(video_client, "clip.mp4", root="clips").status_code == 503
    assert get(video_client, "photo.jpg", root="clips").status_code == 200


def test_video_command_outputs_to_stdout_only() -> None:
    variant = thumbs_mod.THUMB_VARIANTS["tile"]
    cmd = thumbs_mod.video_command("ffmpeg", Path("/mnt/media/clip.mp4"), variant)
    assert cmd[-1] == "pipe:1"
    assert cmd.count("-i") == 1 and cmd[cmd.index("-i") + 1] == "/mnt/media/clip.mp4"
    assert "-nostdin" in cmd and "-frames:v" in cmd
    assert f"min({variant.box},iw)" in " ".join(cmd)


def test_video_quality_follows_the_variant() -> None:
    assert thumbs_mod._video_quality(100) == 2
    assert thumbs_mod._video_quality(0) == 31
    assert thumbs_mod._video_quality(50) > thumbs_mod._video_quality(90)
