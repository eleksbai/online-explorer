"""End-to-end tests for the full-text content search endpoint (``/api/grep``)."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from online_explorer import api, build_mounts, create_app

BINARY_BYTES = b"\x89PNG\r\n\x1a\n\x00\x01\x02\x03\x04\x05"


@pytest.fixture()
def root(tmp_path: Path) -> Path:
    base = tmp_path / "docs"
    base.mkdir()
    (base / "hello.txt").write_text("Hello World\nsecond HELLO line\n", encoding="utf-8")
    (base / "code.py").write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
    (base / "regex.txt").write_text("foo.bar baz\n", encoding="utf-8")
    (base / "crlf.txt").write_bytes(b"crlf next\r\ntrailing\r\n")
    # A BOM-less legacy file: an ASCII keyword matches its bytes, 你好 only matches
    # once the bytes are decoded as gb18030.
    (base / "gbk.txt").write_bytes("needle 你好\n".encode("gb18030"))
    sub = base / "sub"
    sub.mkdir()
    (sub / "note.md").write_text("# Title\n\nbeta\n", encoding="utf-8")
    (base / "pixel.png").write_bytes(BINARY_BYTES)
    noise = base / "node_modules"
    noise.mkdir()
    (noise / "dep.js").write_text("needle noise\n", encoding="utf-8")
    hidden = base / ".cache"
    hidden.mkdir()
    (hidden / "keep.txt").write_text("needle hidden\n", encoding="utf-8")
    (base / "debug.log").write_text("needle ignored\n", encoding="utf-8")
    return base


@pytest.fixture()
def client(root: Path) -> TestClient:
    return TestClient(create_app(build_mounts([root]), ignore=["*.log"]))


def grep(client: TestClient, pattern: str, **params) -> dict:
    res = client.get("/api/grep", params={"root": "docs", "pattern": pattern, **params})
    assert res.status_code == 200, res.text
    return res.json()


def hits(data: dict) -> set:
    return {(item["path"], item["line"]) for item in data["matches"]}


def skip_without_rg(client: TestClient) -> None:
    """Guard the tests whose whole point is how ripgrep behaves."""
    if grep(client, "beta")["backend"] != "rg":
        pytest.skip("ripgrep is not the engine in use here")


def test_regex_literal_and_case(client: TestClient) -> None:
    assert hits(grep(client, r"a \+ b")) == {("code.py", 2)}
    assert hits(grep(client, "a + b", literal=True)) == {("code.py", 2)}
    assert hits(grep(client, "HELLO")) == {("hello.txt", 2)}
    assert hits(grep(client, "hello", ignore_case=True)) == {
        ("hello.txt", 1),
        ("hello.txt", 2),
    }


def test_match_shape(client: TestClient) -> None:
    data = grep(client, "Hello")
    assert data["mode"] == "fast"
    assert data["returned"] == 1
    assert data["files_matched"] == 1
    assert data["truncated"] is False
    assert data["matches"][0]["kind"] == "text"
    assert data["matches"][0]["text"] == "Hello World"


def test_path_limits_the_search(client: TestClient) -> None:
    assert hits(grep(client, "Title", path="sub")) == {("sub/note.md", 1)}
    assert hits(grep(client, "Title")) == {("sub/note.md", 1)}
    assert hits(grep(client, "beta")) == {("sub/note.md", 3)}


def test_skips_binary_noise_hidden_and_ignored(client: TestClient) -> None:
    assert hits(grep(client, "needle")) == {("gbk.txt", 1)}


def test_limit_truncates(client: TestClient) -> None:
    data = grep(client, "hello", ignore_case=True, limit=1)
    assert data["returned"] == 1
    assert data["truncated"] is True


def test_results_never_leak_absolute_paths(client: TestClient, root: Path) -> None:
    res = client.get("/api/grep", params={"root": "docs", "pattern": "needle"})
    assert str(root) not in res.text


def test_bad_requests_are_rejected(client: TestClient) -> None:
    def status(**params) -> int:
        return client.get("/api/grep", params={"root": "docs", **params}).status_code

    assert status(pattern="") == 400
    assert status(pattern="(") == 400  # invalid regex
    assert status(pattern="x", path="../") == 400
    assert status(pattern="x", path="sub/note.md") == 400  # not a directory
    assert status(pattern="x", mode="sloppy") == 400
    assert client.get("/api/grep", params={"root": "nope", "pattern": "x"}).status_code == 404
    assert status(pattern="zzz") == 200


def test_ascii_pattern_agrees_across_modes_and_backends(client: TestClient, monkeypatch) -> None:
    """Where byte matching is provably equivalent, every path must agree."""
    for pattern in ("needle", "beta", "HELLO"):
        fast = hits(grep(client, pattern))
        strict = hits(grep(client, pattern, mode="strict"))
        monkeypatch.setenv("OE_GREP_BACKEND", "python")
        walker = hits(grep(client, pattern))
        monkeypatch.delenv("OE_GREP_BACKEND")
        assert fast == strict == walker, pattern


def test_non_ascii_pattern_needs_strict_for_legacy_encodings(client: TestClient) -> None:
    skip_without_rg(client)
    assert hits(grep(client, "你好")) == set()

    data = grep(client, "你好", mode="strict")
    assert hits(data) == {("gbk.txt", 1)}
    assert data["backend"] == "python"


def test_strict_decodes_the_lines_it_reports(client: TestClient) -> None:
    skip_without_rg(client)
    assert "\ufffd" in grep(client, "needle")["matches"][0]["text"]

    data = grep(client, "needle", mode="strict")
    assert data["backend"] == "rg+python"
    assert data["matches"][0]["text"] == "needle 你好"


def test_crlf_lines_are_matched_like_the_walker(client: TestClient) -> None:
    skip_without_rg(client)
    for mode in ("fast", "strict"):
        data = grep(client, "next$", mode=mode)
        assert hits(data) == {("crlf.txt", 1)}, mode
        assert data["matches"][0]["text"] == "crlf next"


def test_pattern_the_engine_rejects_falls_back_to_the_walker(client: TestClient) -> None:
    skip_without_rg(client)
    data = grep(client, r"foo(?=\.bar)")
    assert data["backend"] == "python"
    assert hits(data) == {("regex.txt", 1)}


def test_oversized_files_are_skipped(client: TestClient, root: Path, monkeypatch) -> None:
    (root / "huge.txt").write_text("needle huge\n" + "y" * 400 + "\n", encoding="utf-8")
    monkeypatch.setattr(api, "GREP_MAX_FILE_SIZE", 100)
    assert hits(grep(client, "needle")) == {("gbk.txt", 1)}


def test_symlinks_outside_the_mount_are_not_searched(client: TestClient, root: Path) -> None:
    link = root / "escape.txt"
    try:
        link.symlink_to(Path("/etc/passwd"))
    except OSError:  # Windows without permissions
        pytest.skip("cannot create a symlink here")
    assert grep(client, "root")["matches"] == []


def test_strict_never_uses_the_grep_engine(client: TestClient, monkeypatch) -> None:
    """grep has no --crlf and skips BOM-less legacy files, so strict cannot trust it."""
    monkeypatch.setenv("OE_GREP_BACKEND", "grep")
    if grep(client, "beta")["backend"] != "grep":
        pytest.skip("no grep on PATH")
    for pattern in ("needle", "next$"):
        data = grep(client, pattern, mode="strict")
        assert data["backend"] == "python", pattern
    assert hits(grep(client, "needle", mode="strict")) == {("gbk.txt", 1)}
    assert hits(grep(client, "next$", mode="strict")) == {("crlf.txt", 1)}


def test_only_an_unintended_fallback_is_warned(client: TestClient, monkeypatch, caplog) -> None:
    import logging

    monkeypatch.setattr(api, "_GREP_WARNED_PYTHON", False)
    monkeypatch.setenv("OE_GREP_BACKEND", "python")
    with caplog.at_level(logging.WARNING, logger="online_explorer"):
        grep(client, "beta")
    assert "fell back" not in caplog.text

    monkeypatch.delenv("OE_GREP_BACKEND")
    monkeypatch.setattr(api, "_grep_backend", lambda: (None, None))
    with caplog.at_level(logging.WARNING, logger="online_explorer"):
        grep(client, "beta")
    assert "fell back" in caplog.text


def test_mode_default_comes_from_the_environment(client: TestClient, monkeypatch) -> None:
    monkeypatch.setenv("OE_GREP_MODE", "strict")
    assert grep(client, "beta")["mode"] == "strict"
    assert grep(client, "beta", mode="fast")["mode"] == "fast"
