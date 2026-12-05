"""Unit tests for the dependency-free filesystem helpers."""

from __future__ import annotations

from pathlib import Path

import pytest

from online_explorer.cli import build_parser
from online_explorer.fs import (
    build_mounts,
    count_lines,
    decode_text,
    encode_text,
    file_ext,
    human_size,
    is_ignored,
    kind_for,
    looks_binary,
    mime_for,
    normalize_ignore,
)


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("main.py", "py"),
        ("README", ""),
        (".gitignore", ""),
        ("archive.tar.gz", "gz"),
        ("UPPER.TXT", "txt"),
        ("sub/dir/file.Js", "js"),
    ],
)
def test_file_ext(name: str, expected: str) -> None:
    assert file_ext(name) == expected


@pytest.mark.parametrize(
    ("name", "kind"),
    [
        ("a.png", "image"),
        ("a.mp4", "video"),
        ("a.mp3", "audio"),
        ("a.pdf", "pdf"),
        ("a.md", "markdown"),
        ("a.html", "html"),
        ("a.csv", "csv"),
        ("a.json", "json"),
        ("a.docx", "office"),
        ("a.zip", "archive"),
        ("a.ttf", "font"),
        ("a.py", "code"),
        ("a.txt", "text"),
        ("Dockerfile", "text"),
        ("a.exe", "binary"),
        ("a.unknownext", "binary"),
    ],
)
def test_kind_for(name: str, kind: str) -> None:
    assert kind_for(name) == kind


def test_kind_for_directory() -> None:
    assert kind_for("whatever", is_dir=True) == "dir"


def test_mime_for() -> None:
    assert mime_for("a.md") == "text/markdown"
    assert mime_for("a.png") == "image/png"
    assert mime_for("a.unknown") == "application/octet-stream"


def test_decode_utf8_and_bom() -> None:
    text, encoding, bom = decode_text("héllo".encode("utf-8"))
    assert (text, encoding, bom) == ("héllo", "utf-8", False)

    text, encoding, bom = decode_text(b"\xef\xbb\xbfhello")
    assert (text, encoding, bom) == ("hello", "utf-8", True)


def test_decode_gbk_fallback() -> None:
    text, encoding, _ = decode_text("中文内容".encode("gb18030"))
    assert text == "中文内容"
    assert encoding == "gb18030"


def test_encode_roundtrip() -> None:
    data = encode_text("中文", "gb18030")
    assert data.decode("gb18030") == "中文"
    assert encode_text("hello", "utf-8", True).startswith(b"\xef\xbb\xbf")


def test_encode_falls_back_to_utf8() -> None:
    assert encode_text("中文", "ascii") == "中文".encode("utf-8")


def test_looks_binary() -> None:
    assert looks_binary(b"\x00\x01\x02")
    assert not looks_binary(b"plain text\n")
    assert not looks_binary(b"\xff\xfeh\x00i\x00")


def test_count_lines() -> None:
    assert count_lines("") == 0
    assert count_lines("one") == 1
    assert count_lines("one\n") == 1
    assert count_lines("one\ntwo") == 2


def test_human_size() -> None:
    assert human_size(0) == "0 B"
    assert human_size(999) == "999 B"
    assert human_size(2048) == "2 KB"
    assert human_size(1536) == "1.5 KB"


def test_build_mounts_defaults_to_cwd(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.chdir(tmp_path)
    mounts = build_mounts([])
    assert len(mounts) == 1
    assert mounts[0].path == tmp_path.resolve()


def test_mount_resolve_blocks_escape(tmp_path: Path) -> None:
    base = tmp_path / "base"
    base.mkdir()
    mount = build_mounts([base])[0]
    with pytest.raises(ValueError):
        mount.resolve("../outside")
    assert mount.resolve("sub/../file.txt") == base / "file.txt"


def test_cli_defaults_match_http_server() -> None:
    """Like `python -m http.server`: all interfaces on port 8000."""
    args = build_parser().parse_args([])
    assert args.host == "0.0.0.0"
    assert args.port == 8000


def test_cli_edit_flag_covers_upload() -> None:
    """A single -E/--edit switch enables both editing and uploading."""
    parser = build_parser()
    assert parser.parse_args(["--edit"]).edit is True
    assert parser.parse_args(["-E"]).edit is True


def test_cli_ignore_is_repeatable() -> None:
    parser = build_parser()
    args = parser.parse_args(["--ignore", "node_modules", "--ignore", "*.log,dist"])
    assert args.ignore == ["node_modules", "*.log,dist"]


def test_normalize_ignore_splits_and_cleans() -> None:
    assert normalize_ignore(["node_modules,*.log", "./dist/", "node_modules"]) == (
        "node_modules",
        "*.log",
        "dist",
    )
    assert normalize_ignore(None) == ()


def test_is_ignored_matches_names_and_paths() -> None:
    patterns = normalize_ignore(["node_modules", "*.log", "src/generated", "**/tmp"])
    assert is_ignored(patterns, "node_modules")
    assert is_ignored(patterns, "a/node_modules/pkg/index.js")
    assert is_ignored(patterns, "logs/debug.log")
    assert is_ignored(patterns, "src/generated/api.ts")
    assert is_ignored(patterns, "x/tmp")
    assert not is_ignored(patterns, "src/app.py")
    assert not is_ignored(patterns, "")
    assert not is_ignored((), "node_modules")


@pytest.mark.parametrize(
    "flag", ["--allow-edit", "--allow-upload", "--allow-all", "--open", "--title", "--max-preview-size"]
)
def test_cli_simplified_options_are_gone(flag: str) -> None:
    with pytest.raises(SystemExit):
        build_parser().parse_args([flag])
