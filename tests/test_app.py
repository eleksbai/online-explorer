"""End-to-end tests for the HTTP API."""

from __future__ import annotations

import os
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from online_explorer import build_mounts, create_app

PNG_HEADER = (
    b"\x89PNG\r\n\x1a\n"
    + (13).to_bytes(4, "big")
    + b"IHDR"
    + (640).to_bytes(4, "big")
    + (480).to_bytes(4, "big")
    + b"\x08\x06\x00\x00\x00"
    + b"\x00" * 8
)


@pytest.fixture()
def root(tmp_path: Path) -> Path:
    base = tmp_path / "docs"
    base.mkdir()
    (base / "hello.txt").write_text("hello world\nsecond line\n", encoding="utf-8")
    (base / "pixel.png").write_bytes(PNG_HEADER)
    sub = base / "sub"
    sub.mkdir()
    (sub / "note.md").write_text("# Title\n\nbody\n", encoding="utf-8")
    (base / "secret.bin").write_bytes(b"\x00\x01\x02\x03")
    return base


@pytest.fixture()
def client(root: Path) -> TestClient:
    return TestClient(create_app(build_mounts([root])))


def test_index_is_served(client: TestClient) -> None:
    res = client.get("/")
    assert res.status_code == 200
    assert "Online Explorer" in res.text
    assert "/static/app.js" in res.text


def test_spa_deep_link_serves_shell(client: TestClient) -> None:
    res = client.get("/r/docs/sub/note.md")
    assert res.status_code == 200
    assert 'id="viewport"' in res.text


def test_capabilities_are_readonly_by_default(client: TestClient) -> None:
    data = client.get("/api/capabilities").json()
    assert data["edit"] is False
    assert data["upload"] is False
    assert data["grep_mode"] == "fast"
    assert isinstance(data["thumbs"]["enabled"], bool)
    assert data["thumbs"]["type"] == "tile"
    assert "title" not in data


def test_content_search_has_a_ui_entry(client: TestClient) -> None:
    assert 'data-kind="content"' in client.get("/").text
    assert "/api/grep" in client.get("/static/app.js").text


def test_grid_view_has_a_ui_entry(client: TestClient) -> None:
    script = client.get("/static/app.js").text
    assert 'data-view="${view}"' in script
    assert 'id="tile-size"' in script
    assert "/api/thumb" in script
    # The client never asks for pixels: size and quality are server constants.
    thumb_builder = script.split("function thumbUrl(item)")[1].split("\n  }")[0]
    assert "size" not in thumb_builder.lower()


def test_roots(client: TestClient) -> None:
    data = client.get("/api/roots").json()
    # Absolute paths stay on the server unless explicitly exposed.
    assert data["roots"] == [{"name": "docs"}]


def test_fastapi_native_telemetry_is_disabled(client: TestClient) -> None:
    """Keep FastAPI's unused OTel hooks off (opentelemetry-api 1.46 breaks them).

    FastAPI 0.165+ instruments every request by default and calls
    ``opentelemetry._logs.get_logger()`` positionally, which raises TypeError
    once opentelemetry-api 1.46 makes those arguments keyword-only.
    """
    config = getattr(client.app, "_telemetry", None)
    if config is None:  # pragma: no cover - FastAPI < 0.165 has no telemetry
        pytest.skip("installed FastAPI has no native telemetry")
    assert config["tracing"] is False
    assert config["metrics"] is False
    assert config["logs"] is False
    assert config["auto_configure"] is False


def test_absolute_paths_are_hidden_by_default(client: TestClient) -> None:
    stat = client.get("/api/stat", params={"root": "docs", "path": "hello.txt"}).json()
    assert "abs_path" not in stat


def test_expose_absolute_paths_opt_in(root: Path) -> None:
    client = TestClient(create_app(build_mounts([root]), expose_absolute_paths=True))
    assert client.get("/api/roots").json()["roots"] == [
        {"name": "docs", "path": str(root)}
    ]
    stat = client.get("/api/stat", params={"root": "docs", "path": "hello.txt"}).json()
    assert stat["abs_path"] == str(root / "hello.txt")


def test_error_details_hide_absolute_paths(root: Path, monkeypatch) -> None:
    from online_explorer import api

    def deny(path):
        raise OSError(13, "Permission denied", str(path))

    monkeypatch.setattr(api.os, "scandir", deny)
    client = TestClient(create_app(build_mounts([root])))
    detail = client.get("/api/list", params={"root": "docs", "path": ""}).json()["detail"]
    assert str(root) not in detail
    # OSError renders filenames with repr(), doubling backslashes on Windows.
    assert str(root).replace("\\", "\\\\") not in detail

    exposed = TestClient(create_app(build_mounts([root]), expose_absolute_paths=True))
    exposed_detail = exposed.get(
        "/api/list", params={"root": "docs", "path": ""}
    ).json()["detail"]
    assert str(root).replace("\\", "\\\\") in exposed_detail


def test_list_sorts_dirs_first(client: TestClient) -> None:
    data = client.get("/api/list", params={"root": "docs", "path": ""}).json()
    names = [item["name"] for item in data["items"]]
    assert names[0] == "sub"
    assert {"hello.txt", "pixel.png", "sub"} <= set(names)
    kinds = {item["name"]: item["kind"] for item in data["items"]}
    assert kinds["pixel.png"] == "image"
    assert kinds["sub"] == "dir"
    assert kinds["hello.txt"] == "text"


def test_list_unknown_root(client: TestClient) -> None:
    assert client.get("/api/list", params={"root": "nope", "path": ""}).status_code == 404


def test_stat_image_dimensions(client: TestClient) -> None:
    data = client.get("/api/stat", params={"root": "docs", "path": "pixel.png"}).json()
    assert data["image"] == {"width": 640, "height": 480, "format": "PNG"}
    assert data["kind"] == "image"


def test_stat_text_metadata(client: TestClient) -> None:
    data = client.get("/api/stat", params={"root": "docs", "path": "hello.txt"}).json()
    assert data["text"]["lines"] == 2
    assert data["text"]["encoding"] == "utf-8"
    assert data["path"] == "hello.txt"


def test_read_text(client: TestClient) -> None:
    data = client.get("/api/text", params={"root": "docs", "path": "hello.txt"}).json()
    assert data["content"].startswith("hello world")
    assert data["lines"] == 2
    assert data["truncated"] is False


def test_read_text_truncates_at_fixed_limit(client: TestClient, monkeypatch) -> None:
    """The 2MB cap is a constant now, so /api/text never needs a setting."""
    from online_explorer import api

    monkeypatch.setattr(api, "TEXT_PREVIEW_LIMIT", 5)
    data = client.get("/api/text", params={"root": "docs", "path": "hello.txt"}).json()
    assert data["truncated"] is True
    assert data["limit"] == 5
    assert data["content"] == "hello"


def test_read_binary_as_text_fails(client: TestClient) -> None:
    assert client.get("/api/text", params={"root": "docs", "path": "secret.bin"}).status_code == 415


def test_text_chunks_are_line_aligned(client: TestClient, root: Path) -> None:
    big = root / "big.log"
    big.write_text(
        "".join(f"line {i:05d} " + "x" * 80 + "\n" for i in range(1, 5001)),
        encoding="utf-8",
    )
    mtime = big.stat().st_mtime
    params = {"root": "docs", "path": "big.log", "lines": 2000, "v": mtime}
    first_res = client.get("/api/text/chunk", params={**params, "offset": 0})
    first = first_res.json()
    assert first["chunked"] is True
    assert first["encoding"] == "utf-8"
    assert first["lines"] == 2000
    assert first["content"].startswith("line 00001 ")
    assert first["eof"] is False
    cached = client.get(
        "/api/text/chunk",
        params={**params, "offset": 0},
        headers={"If-None-Match": first_res.headers["etag"]},
    )
    assert cached.status_code == 304

    second = client.get(
        "/api/text/chunk",
        params={
            **params,
            "offset": first["next_offset"],
            "encoding": first["encoding"],
        },
    ).json()
    assert second["content"].startswith("line 02001 ")
    assert second["offset"] == first["next_offset"]

    last = client.get(
        "/api/text/chunk",
        params={
            **params,
            "offset": second["next_offset"],
            "encoding": first["encoding"],
        },
    ).json()
    assert last["eof"] is True
    assert last["content"].rstrip("\r\n").endswith("line 05000 " + "x" * 80)


def test_text_chunk_splits_long_lines_on_character_boundaries(client: TestClient, root: Path) -> None:
    payload = ("中" * 300000 + "\n").encode("utf-8")
    big = root / "long.txt"
    big.write_bytes(payload)
    first = client.get(
        "/api/text/chunk",
        params={"root": "docs", "path": "long.txt", "offset": 0, "encoding": "utf-8"},
    ).json()
    assert first["partial_line"] is True
    assert "\ufffd" not in first["content"]

    second = client.get(
        "/api/text/chunk",
        params={
            "root": "docs",
            "path": "long.txt",
            "offset": first["next_offset"],
            "encoding": first["encoding"],
        },
    ).json()
    assert first["content"] + second["content"] == payload.decode("utf-8")


def test_text_chunk_rejects_stale_mtime(client: TestClient, root: Path) -> None:
    big = root / "changing.log"
    big.write_text("one\ntwo\n", encoding="utf-8")
    mtime = big.stat().st_mtime
    first = client.get(
        "/api/text/chunk",
        params={"root": "docs", "path": "changing.log", "offset": 0, "v": mtime},
    ).json()
    wrong_size = client.get(
        "/api/text/chunk",
        params={
            "root": "docs",
            "path": "changing.log",
            "offset": 0,
            "v": mtime,
            "size": 1,
        },
    )
    assert wrong_size.status_code == 409
    os.utime(big, (mtime + 5, mtime + 5))
    stale = client.get(
        "/api/text/chunk",
        params={
            "root": "docs",
            "path": "changing.log",
            "offset": first["next_offset"],
            "encoding": "utf-8",
            "v": mtime,
        },
    )
    assert stale.status_code == 409


def test_text_chunk_falls_back_for_utf16(client: TestClient, root: Path) -> None:
    (root / "utf16.txt").write_text("hello\nworld\n", encoding="utf-16")
    data = client.get(
        "/api/text/chunk", params={"root": "docs", "path": "utf16.txt", "offset": 0}
    ).json()
    assert data["chunked"] is False
    assert data["encoding"] == "utf-16"


def test_text_chunk_binary_and_missing_encoding(client: TestClient) -> None:
    binary = client.get(
        "/api/text/chunk", params={"root": "docs", "path": "secret.bin", "offset": 0}
    )
    assert binary.status_code == 415
    missing = client.get(
        "/api/text/chunk", params={"root": "docs", "path": "hello.txt", "offset": 1}
    )
    assert missing.status_code == 400


@pytest.mark.parametrize(
    "bad_path",
    ["../outside.txt", "sub/../../outside.txt", "C:/Windows/win.ini", "\\\\server\\share"],
)
def test_path_traversal_is_rejected(client: TestClient, bad_path: str) -> None:
    res = client.get("/api/text", params={"root": "docs", "path": bad_path})
    assert res.status_code in (400, 404)


def test_edit_disabled_by_default(client: TestClient) -> None:
    res = client.put(
        "/api/text",
        params={"root": "docs", "path": "hello.txt"},
        json={"content": "nope"},
    )
    assert res.status_code == 403


def test_edit_writes_file(root: Path) -> None:
    client = TestClient(create_app(build_mounts([root]), allow_edit=True))
    res = client.put(
        "/api/text",
        params={"root": "docs", "path": "hello.txt"},
        json={"content": "changed\n", "encoding": "utf-8"},
    )
    assert res.status_code == 200
    assert (root / "hello.txt").read_text(encoding="utf-8") == "changed\n"


def test_edit_conflict_on_stale_mtime(root: Path) -> None:
    client = TestClient(create_app(build_mounts([root]), allow_edit=True))
    res = client.put(
        "/api/text",
        params={"root": "docs", "path": "hello.txt"},
        json={"content": "x", "if_mtime": 1.0},
    )
    assert res.status_code == 409


def test_upload_disabled_by_default(client: TestClient) -> None:
    res = client.post(
        "/api/upload",
        params={"root": "docs", "path": ""},
        files={"files": ("new.txt", b"data")},
    )
    assert res.status_code == 403


def test_upload_creates_nested_paths(root: Path) -> None:
    client = TestClient(create_app(build_mounts([root]), allow_upload=True))
    res = client.post(
        "/api/upload",
        params={"root": "docs", "path": "sub"},
        files=[("files", ("deep/tree/new.txt", b"hi"))],
    )
    assert res.status_code == 200
    assert (root / "sub" / "deep" / "tree" / "new.txt").read_bytes() == b"hi"


def test_upload_check_reports_existing_targets(root: Path) -> None:
    client = TestClient(create_app(build_mounts([root]), allow_upload=True))
    (root / "sub" / "deep").mkdir(parents=True, exist_ok=True)
    (root / "sub" / "deep" / "taken.txt").write_text("old", encoding="utf-8")
    res = client.post(
        "/api/upload/check",
        params={"root": "docs", "path": "sub"},
        json={"paths": ["deep/taken.txt", "deep/free.txt"]},
    )
    assert res.status_code == 200
    assert res.json()["conflicts"] == ["sub/deep/taken.txt"]

    readonly = TestClient(create_app(build_mounts([root])))
    blocked = readonly.post(
        "/api/upload/check",
        params={"root": "docs", "path": "sub"},
        json={"paths": ["deep/taken.txt"]},
    )
    assert blocked.status_code == 403


def test_upload_rejects_traversal(root: Path) -> None:
    client = TestClient(create_app(build_mounts([root]), allow_upload=True))
    res = client.post(
        "/api/upload",
        params={"root": "docs", "path": ""},
        files=[("files", ("../evil.txt", b"hi"))],
    )
    # ".." segments are stripped, so this lands in the root as evil.txt
    assert res.status_code == 200
    assert (root / "evil.txt").exists()
    assert not (root.parent / "evil.txt").exists()


def test_raw_file_inline_and_download(client: TestClient) -> None:
    inline = client.get("/raw/docs/hello.txt")
    assert inline.status_code == 200
    assert inline.text.startswith("hello world")
    assert inline.headers["content-type"].startswith("text/plain")
    assert "content-disposition" not in inline.headers

    download = client.get("/raw/docs/hello.txt", params={"download": "1"})
    assert download.status_code == 200
    assert download.headers["content-disposition"].startswith("attachment")


def test_raw_missing_file(client: TestClient) -> None:
    assert client.get("/raw/docs/missing.txt").status_code == 404


def test_raw_revalidates_and_tracks_changes(client: TestClient, root: Path) -> None:
    first = client.get("/raw/docs/hello.txt")
    assert "no-cache" in first.headers["cache-control"]
    etag = first.headers["etag"]

    cached = client.get("/raw/docs/hello.txt", headers={"If-None-Match": etag})
    assert cached.status_code == 304
    assert cached.content == b""

    (root / "hello.txt").write_text("hello again\n", encoding="utf-8")
    changed = client.get("/raw/docs/hello.txt", headers={"If-None-Match": etag})
    assert changed.status_code == 200
    assert changed.text.startswith("hello again")


def test_raw_versioned_url_is_immutable_when_current(client: TestClient) -> None:
    data = client.get("/api/stat", params={"root": "docs", "path": "hello.txt"}).json()
    version = f"{data['mtime']:.3f}"
    current = client.get("/raw/docs/hello.txt", params={"v": version})
    assert "immutable" in current.headers["cache-control"]

    stale = client.get("/raw/docs/hello.txt", params={"v": "1.0"})
    assert "no-cache" in stale.headers["cache-control"]


def test_static_assets_revalidate_and_version(client: TestClient) -> None:
    shell = client.get("/")
    assert shell.headers["cache-control"] == "no-store"
    assert "/static/app.js?v=" in shell.text

    asset = client.get("/static/app.js")
    assert asset.headers["cache-control"] == "no-cache"
    etag = asset.headers["etag"]
    cached = client.get("/static/app.js", headers={"If-None-Match": etag})
    assert cached.status_code == 304
    assert cached.content == b""

    token = re.search(r"/static/app\.js\?v=(\w+)", shell.text).group(1)
    pinned = client.get("/static/app.js", params={"v": token})
    assert "immutable" in pinned.headers["cache-control"]


def test_static_if_modified_since_is_honoured(client: TestClient) -> None:
    asset = client.get("/static/style.css")
    res = client.get(
        "/static/style.css",
        headers={"If-Modified-Since": asset.headers["last-modified"]},
    )
    assert res.status_code == 304
    assert res.content == b""


def test_list_etag_tracks_directory_changes(client: TestClient, root: Path) -> None:
    params = {"root": "docs", "path": ""}
    first = client.get("/api/list", params=params)
    assert "no-cache" in first.headers["cache-control"]
    etag = first.headers["etag"]

    cached = client.get("/api/list", params=params, headers={"If-None-Match": etag})
    assert cached.status_code == 304

    (root / "added.txt").write_text("new\n", encoding="utf-8")
    changed = client.get("/api/list", params=params, headers={"If-None-Match": etag})
    assert changed.status_code == 200
    assert "added.txt" in [item["name"] for item in changed.json()["items"]]


def test_text_etag_tracks_file_changes(root: Path) -> None:
    client = TestClient(create_app(build_mounts([root]), allow_edit=True))
    params = {"root": "docs", "path": "hello.txt"}
    first = client.get("/api/text", params=params)
    etag = first.headers["etag"]
    cached = client.get("/api/text", params=params, headers={"If-None-Match": etag})
    assert cached.status_code == 304

    client.put(
        "/api/text",
        params=params,
        json={"content": "updated\n", "encoding": "utf-8"},
    )
    changed = client.get("/api/text", params=params, headers={"If-None-Match": etag})
    assert changed.status_code == 200
    assert changed.json()["content"] == "updated\n"


def test_search(client: TestClient) -> None:
    data = client.get("/api/search", params={"root": "docs", "q": "hello"}).json()
    assert [item["name"] for item in data["items"]] == ["hello.txt"]
    empty = client.get("/api/search", params={"root": "docs", "q": "zzz"}).json()
    assert empty["items"] == []


def test_rename_disabled_by_default(client: TestClient) -> None:
    res = client.post(
        "/api/rename",
        params={"root": "docs"},
        json={"path": "hello.txt", "name": "greeting.txt"},
    )
    assert res.status_code == 403


def test_rename_moves_files_and_directories(root: Path) -> None:
    client = TestClient(create_app(build_mounts([root]), allow_edit=True))
    renamed = client.post(
        "/api/rename",
        params={"root": "docs"},
        json={"path": "hello.txt", "name": "greeting.txt"},
    )
    assert renamed.status_code == 200
    assert renamed.json()["path"] == "greeting.txt"
    assert (root / "greeting.txt").is_file()
    assert not (root / "hello.txt").exists()

    moved_dir = client.post(
        "/api/rename",
        params={"root": "docs"},
        json={"path": "sub", "name": "notes"},
    )
    assert moved_dir.status_code == 200
    assert moved_dir.json()["path"] == "notes"
    assert (root / "notes" / "note.md").is_file()


def test_rename_same_name_is_a_noop(root: Path) -> None:
    client = TestClient(create_app(build_mounts([root]), allow_edit=True))
    res = client.post(
        "/api/rename",
        params={"root": "docs"},
        json={"path": "hello.txt", "name": "hello.txt"},
    )
    assert res.status_code == 200
    assert res.json()["path"] == "hello.txt"
    assert (root / "hello.txt").is_file()


def test_rename_can_change_only_the_case(root: Path) -> None:
    client = TestClient(create_app(build_mounts([root]), allow_edit=True))
    res = client.post(
        "/api/rename",
        params={"root": "docs"},
        json={"path": "hello.txt", "name": "HELLO.TXT"},
    )
    assert res.status_code == 200
    assert "HELLO.TXT" in os.listdir(root)


def test_rename_rejects_conflicts_and_bad_names(root: Path) -> None:
    client = TestClient(create_app(build_mounts([root]), allow_edit=True))
    conflict = client.post(
        "/api/rename",
        params={"root": "docs"},
        json={"path": "hello.txt", "name": "pixel.png"},
    )
    assert conflict.status_code == 409

    root_rename = client.post(
        "/api/rename",
        params={"root": "docs"},
        json={"path": "", "name": "renamed"},
    )
    assert root_rename.status_code == 400

    for bad in ("../x", "a/b", "a\\b", "a:b", "..", " padded"):
        res = client.post(
            "/api/rename",
            params={"root": "docs"},
            json={"path": "hello.txt", "name": bad},
        )
        assert res.status_code == 400, bad


def test_mkdir_disabled_by_default(client: TestClient) -> None:
    res = client.post(
        "/api/mkdir", params={"root": "docs"}, json={"path": "", "name": "new"}
    )
    assert res.status_code == 403
    assert not (client.app.state.mounts["docs"].path / "new").exists()


def test_mkdir_creates_folders(root: Path) -> None:
    client = TestClient(create_app(build_mounts([root]), allow_edit=True))
    res = client.post(
        "/api/mkdir", params={"root": "docs"}, json={"path": "", "name": "new folder"}
    )
    assert res.status_code == 200
    assert res.json() == {
        "ok": True,
        "path": "new folder",
        "name": "new folder",
        "type": "dir",
    }
    assert (root / "new folder").is_dir()

    nested = client.post(
        "/api/mkdir", params={"root": "docs"}, json={"path": "sub", "name": "deep"}
    )
    assert nested.status_code == 200
    assert nested.json()["path"] == "sub/deep"
    assert (root / "sub" / "deep").is_dir()


def test_mkdir_rejects_conflicts_bad_names_and_ignored(root: Path) -> None:
    client = TestClient(
        create_app(build_mounts([root]), allow_edit=True, ignore=["build"])
    )
    conflict = client.post(
        "/api/mkdir", params={"root": "docs"}, json={"path": "", "name": "sub"}
    )
    assert conflict.status_code == 409

    for bad in ("", "..", "a/b", "a\\b", "a:b", " padded"):
        res = client.post(
            "/api/mkdir", params={"root": "docs"}, json={"path": "", "name": bad}
        )
        assert res.status_code == 400, bad

    ignored = client.post(
        "/api/mkdir", params={"root": "docs"}, json={"path": "", "name": "build"}
    )
    assert ignored.status_code == 403
    assert not (root / "build").exists()

    missing = client.post(
        "/api/mkdir", params={"root": "docs"}, json={"path": "ghost", "name": "x"}
    )
    assert missing.status_code == 404

    file_parent = client.post(
        "/api/mkdir", params={"root": "docs"}, json={"path": "hello.txt", "name": "x"}
    )
    assert file_parent.status_code == 400


def test_ignore_hides_files_and_directories(root: Path) -> None:
    (root / "node_modules").mkdir()
    (root / "node_modules" / "dep.js").write_text("x\n", encoding="utf-8")
    (root / "debug.log").write_text("log\n", encoding="utf-8")
    client = TestClient(
        create_app(build_mounts([root]), ignore=["node_modules", "*.log"])
    )

    names = [
        item["name"]
        for item in client.get("/api/list", params={"root": "docs", "path": ""}).json()[
            "items"
        ]
    ]
    assert "node_modules" not in names
    assert "debug.log" not in names
    assert "hello.txt" in names

    assert (
        client.get("/api/stat", params={"root": "docs", "path": "debug.log"}).status_code
        == 404
    )
    assert (
        client.get(
            "/api/stat", params={"root": "docs", "path": "node_modules/dep.js"}
        ).status_code
        == 404
    )
    assert client.get("/raw/docs/debug.log").status_code == 404

    search = client.get("/api/search", params={"root": "docs", "q": "dep"}).json()
    assert search["items"] == []
    found = client.get("/api/search", params={"root": "docs", "q": "debug"}).json()
    assert found["items"] == []


def test_ignore_matches_relative_paths(root: Path) -> None:
    generated = root / "src" / "generated"
    generated.mkdir(parents=True)
    (generated / "api.ts").write_text("x\n", encoding="utf-8")
    client = TestClient(create_app(build_mounts([root]), ignore=["src/generated"]))

    assert client.get("/api/stat", params={"root": "docs", "path": "src"}).status_code == 200
    items = client.get("/api/list", params={"root": "docs", "path": "src"}).json()["items"]
    assert items == []
    assert (
        client.get("/api/stat", params={"root": "docs", "path": "src/generated"}).status_code
        == 404
    )


def test_ignored_names_cannot_be_uploaded_or_renamed(root: Path) -> None:
    client = TestClient(
        create_app(
            build_mounts([root]), allow_edit=True, allow_upload=True, ignore=["*.log"]
        )
    )
    uploaded = client.post(
        "/api/upload",
        params={"root": "docs", "path": ""},
        files=[("files", ("debug.log", b"x"))],
    )
    assert uploaded.status_code == 403
    assert not (root / "debug.log").exists()

    renamed = client.post(
        "/api/rename",
        params={"root": "docs"},
        json={"path": "hello.txt", "name": "hello.log"},
    )
    assert renamed.status_code == 403
    assert (root / "hello.txt").is_file()


def test_delete_disabled_by_default(client: TestClient) -> None:
    res = client.post("/api/delete", params={"root": "docs"}, json={"path": "hello.txt"})
    assert res.status_code == 403
    assert (client.app.state.mounts["docs"].path / "hello.txt").is_file()


def test_delete_removes_files_and_directories(root: Path) -> None:
    client = TestClient(create_app(build_mounts([root]), allow_edit=True))
    removed_file = client.post(
        "/api/delete", params={"root": "docs"}, json={"path": "hello.txt"}
    )
    assert removed_file.status_code == 200
    assert removed_file.json()["type"] == "file"
    assert removed_file.json()["parent"] == ""
    assert not (root / "hello.txt").exists()

    removed_dir = client.post(
        "/api/delete", params={"root": "docs"}, json={"path": "sub"}
    )
    assert removed_dir.status_code == 200
    assert removed_dir.json()["type"] == "dir"
    assert not (root / "sub").exists()


def test_delete_rejects_root_and_missing_paths(root: Path) -> None:
    client = TestClient(create_app(build_mounts([root]), allow_edit=True))
    assert (
        client.post("/api/delete", params={"root": "docs"}, json={"path": ""}).status_code
        == 400
    )
    assert (
        client.post(
            "/api/delete", params={"root": "docs"}, json={"path": "ghost.txt"}
        ).status_code
        == 404
    )
    assert root.is_dir()


def test_delete_handles_read_only_entries(root: Path) -> None:
    locked = root / "locked"
    locked.mkdir()
    inner = locked / "inner.txt"
    inner.write_text("x\n", encoding="utf-8")
    os.chmod(inner, 0o444)
    client = TestClient(create_app(build_mounts([root]), allow_edit=True))
    res = client.post("/api/delete", params={"root": "docs"}, json={"path": "locked"})
    assert res.status_code == 200
    assert not locked.exists()


def test_ignored_paths_cannot_be_deleted(root: Path) -> None:
    (root / "debug.log").write_text("log\n", encoding="utf-8")
    client = TestClient(create_app(build_mounts([root]), allow_edit=True, ignore=["*.log"]))
    res = client.post("/api/delete", params={"root": "docs"}, json={"path": "debug.log"})
    assert res.status_code == 404
    assert (root / "debug.log").is_file()


def test_mount_names_are_unique(tmp_path: Path) -> None:
    first = tmp_path / "a" / "shared"
    second = tmp_path / "b" / "shared"
    first.mkdir(parents=True)
    second.mkdir(parents=True)
    mounts = build_mounts([first, second])
    assert [mount.name for mount in mounts] == ["shared", "shared-2"]


def test_empty_mount_rejected(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        build_mounts([tmp_path / "missing"])
