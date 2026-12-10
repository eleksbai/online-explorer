"""Tests for password sessions and path-containment guarantees."""

from __future__ import annotations

import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from online_explorer import build_mounts, create_app
from online_explorer.auth import COOKIE_NAME


@pytest.fixture()
def root(tmp_path: Path) -> Path:
    base = tmp_path / "docs"
    base.mkdir()
    (base / "hello.txt").write_text("hello world\n", encoding="utf-8")
    sub = base / "sub"
    sub.mkdir()
    (sub / "note.md").write_text("# note\n", encoding="utf-8")
    (tmp_path / "outside.txt").write_text("top secret\n", encoding="utf-8")
    return base


def make_client(root: Path, **kwargs) -> TestClient:
    return TestClient(create_app(build_mounts([root]), **kwargs))


# ---------------------------------------------------------------------------
# Sessions
# ---------------------------------------------------------------------------


def test_session_endpoint_is_open_without_password(root: Path) -> None:
    client = make_client(root)
    data = client.get("/api/session").json()
    assert data == {"required": False, "authenticated": True}
    assert client.get("/api/roots").status_code == 200


def test_password_blocks_api_and_raw(root: Path) -> None:
    client = make_client(root, password="s3cret")
    session = client.get("/api/session").json()
    assert session == {"required": True, "authenticated": False}

    for url in (
        "/api/capabilities",
        "/api/roots",
        "/api/list?root=docs&path=",
        "/api/thumb?root=docs&path=pixel.png",
        "/raw/docs/hello.txt",
    ):
        assert client.get(url).status_code == 401, url

    # The shell and static assets stay reachable so the login screen can load.
    assert client.get("/").status_code == 200
    static = client.get("/static/app.js")
    assert static.status_code == 200
    assert static.headers["cache-control"] == "no-cache"


def test_login_flow_and_logout(root: Path) -> None:
    client = make_client(root, password="s3cret")

    wrong = client.post("/api/session", json={"password": "nope"})
    assert wrong.status_code == 401
    assert COOKIE_NAME not in client.cookies

    ok = client.post("/api/session", json={"password": "s3cret"})
    assert ok.status_code == 200
    assert client.cookies.get(COOKIE_NAME)

    cookie_header = ok.headers["set-cookie"].lower()
    assert "httponly" in cookie_header
    assert "samesite=strict" in cookie_header
    assert "max-age" not in cookie_header  # session cookie, dies with the browser

    assert client.get("/api/session").json() == {"required": True, "authenticated": True}
    assert client.get("/api/roots").status_code == 200
    assert client.get("/raw/docs/hello.txt").text.startswith("hello world")

    assert client.delete("/api/session").status_code == 200
    assert client.get("/api/roots").status_code == 401
    assert client.get("/api/session").json()["authenticated"] is False


def test_unicode_password(root: Path) -> None:
    client = make_client(root, password="中文口令")
    assert client.post("/api/session", json={"password": "中文"}).status_code == 401
    assert client.post("/api/session", json={"password": "中文口令"}).status_code == 200
    assert client.get("/api/roots").status_code == 200


def test_session_expires(root: Path) -> None:
    client = make_client(root, password="pw", session_ttl=0.2)
    assert client.post("/api/session", json={"password": "pw"}).status_code == 200
    assert client.get("/api/roots").status_code == 200

    time.sleep(0.35)
    assert client.get("/api/roots").status_code == 401
    assert client.get("/api/session").json()["authenticated"] is False


def test_sessions_are_isolated(root: Path) -> None:
    first = make_client(root, password="pw")
    second = make_client(root, password="pw")
    first.post("/api/session", json={"password": "pw"})
    second.post("/api/session", json={"password": "pw"})

    first.delete("/api/session")
    assert first.get("/api/roots").status_code == 401
    assert second.get("/api/roots").status_code == 200


def test_editing_still_requires_a_session(root: Path) -> None:
    client = make_client(root, password="pw", allow_edit=True)
    payload = {"content": "changed\n"}
    params = {"root": "docs", "path": "hello.txt"}

    assert client.put("/api/text", params=params, json=payload).status_code == 401
    assert client.post("/api/session", json={"password": "pw"}).status_code == 200
    assert client.put("/api/text", params=params, json=payload).status_code == 200
    assert (root / "hello.txt").read_text(encoding="utf-8") == "changed\n"


# ---------------------------------------------------------------------------
# Public files (relaxed mode)
# ---------------------------------------------------------------------------


def test_public_files_opens_only_existing_raw_files(root: Path) -> None:
    (root / "hidden.log").write_text("hidden\n", encoding="utf-8")
    client = make_client(root, password="pw", public_files=True, ignore=["*.log"])

    # Direct links to files work without a session.
    assert client.get("/raw/docs/hello.txt").text.startswith("hello world")
    assert client.get("/raw/docs/sub/note.md").text.startswith("# note")

    # Everything else still needs the password.
    for url in (
        "/api/capabilities",
        "/api/roots",
        "/api/list?root=docs&path=",
        "/api/text?root=docs&path=hello.txt",
        "/api/thumb?root=docs&path=pixel.png",  # derived previews are not file links
        "/raw/docs/sub",  # a directory is not a leaf file
        "/raw/docs/missing.txt",  # missing files stay behind the password
        "/raw/docs/hidden.log",  # --ignore paths never leak
        "/raw/nope/hello.txt",  # unknown root
    ):
        assert client.get(url).status_code == 401, url

    # Logging in restores the full API.
    assert client.post("/api/session", json={"password": "pw"}).status_code == 200
    assert client.get("/api/roots").status_code == 200


def test_public_files_is_ignored_without_a_password(root: Path) -> None:
    client = make_client(root, public_files=True)
    assert client.get("/raw/docs/hello.txt").status_code == 200
    assert client.get("/api/roots").status_code == 200


# ---------------------------------------------------------------------------
# Path containment
# ---------------------------------------------------------------------------


def test_raw_traversal_is_rejected(root: Path) -> None:
    client = make_client(root)
    for url in (
        "/raw/docs/%2E%2E/%2E%2E/outside.txt",
        "/raw/docs/..%2Foutside.txt",
        "/raw/docs/sub/%2E%2E/%2E%2E/outside.txt",
    ):
        res = client.get(url)
        assert res.status_code in (400, 404), url
        assert "top secret" not in res.text


def test_escaping_symlink_is_hidden_and_blocked(root: Path, tmp_path: Path) -> None:
    link = root / "leak.txt"
    try:
        link.symlink_to(tmp_path / "outside.txt")
    except (OSError, NotImplementedError):
        pytest.skip("symlinks are not permitted on this platform")

    client = make_client(root)
    names = [
        item["name"]
        for item in client.get("/api/list", params={"root": "docs", "path": ""}).json()["items"]
    ]
    assert "leak.txt" not in names

    assert client.get("/api/stat", params={"root": "docs", "path": "leak.txt"}).status_code == 400
    assert client.get("/raw/docs/leak.txt").status_code in (400, 404)
    found = client.get("/api/search", params={"root": "docs", "q": "leak"}).json()
    assert found["items"] == []


def test_symlink_inside_mount_still_works(root: Path) -> None:
    link = root / "alias.md"
    try:
        link.symlink_to(root / "sub" / "note.md")
    except (OSError, NotImplementedError):
        pytest.skip("symlinks are not permitted on this platform")

    client = make_client(root)
    names = [
        item["name"]
        for item in client.get("/api/list", params={"root": "docs", "path": ""}).json()["items"]
    ]
    assert "alias.md" in names
    assert client.get("/raw/docs/alias.md").text.startswith("# note")
