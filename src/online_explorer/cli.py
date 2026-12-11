"""Command line interface: parse arguments, print a banner, serve the app."""

from __future__ import annotations

import argparse
import getpass
import os
import socket
import sys
from typing import List, Optional, Sequence

from . import __version__
from .app import create_app
from .fs import MountError, build_mounts, normalize_ignore
from .logs import configure_logging

#: Sentinel used by ``--password`` when no value is given (prompt instead).
_PASSWORD_PROMPT = object()


def _supports_color() -> bool:
    if os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("FORCE_COLOR"):
        return True
    return sys.stdout.isatty()


class Palette:
    def __init__(self, enabled: bool) -> None:
        self.enabled = enabled

    def _wrap(self, code: str, text: str) -> str:
        return f"\033[{code}m{text}\033[0m" if self.enabled else text

    def bold(self, text: str) -> str:
        return self._wrap("1", text)

    def dim(self, text: str) -> str:
        return self._wrap("2", text)

    def cyan(self, text: str) -> str:
        return self._wrap("36", text)

    def green(self, text: str) -> str:
        return self._wrap("32", text)

    def yellow(self, text: str) -> str:
        return self._wrap("33", text)

    def red(self, text: str) -> str:
        return self._wrap("31", text)


def _lan_ip() -> Optional[str]:
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.connect(("8.8.8.8", 80))
            return sock.getsockname()[0]
        finally:
            sock.close()
    except OSError:
        return None


def _format_url(host: str, port: int) -> str:
    shown = host
    if host in ("0.0.0.0", "::", ""):
        shown = _lan_ip() or "127.0.0.1"
    if ":" in shown and not shown.startswith("["):
        shown = f"[{shown}]"
    return f"http://{shown}:{port}"


def print_banner(
    mounts,
    host: str,
    port: int,
    allow_modify: bool,
    password_required: bool = False,
    public_files: bool = False,
    expose_absolute_paths: bool = False,
    ignore: Sequence[str] = (),
) -> None:
    colours = Palette(_supports_color())
    print()
    print(f"  {colours.bold('Online Explorer')} {colours.dim('v' + __version__)}")
    print()
    print(f"  {colours.green('Local')}   {colours.cyan(_format_url('127.0.0.1', port))}")
    if host not in ("127.0.0.1", "localhost"):
        lan = _lan_ip()
        if lan:
            print(f"  {colours.green('Network')} {colours.cyan(f'http://{lan}:{port}')}")
    print(f"  {colours.green('Roots')}")
    for mount in mounts:
        print(
            f"    {colours.bold(f'{mount.name:<14}')} "
            f"{colours.dim(str(mount.path))}"
        )
    if ignore:
        print(f"  {colours.green('Ignore')}  {colours.yellow(', '.join(ignore))}")
    mode = colours.green("enabled") if allow_modify else colours.dim("disabled")
    print(f"  {colours.green('Edit')}    {mode}   {colours.green('Upload')} {mode}")
    if expose_absolute_paths:
        print(f"  {colours.green('Paths')}   {colours.yellow('absolute paths exposed')}")
    if password_required:
        label = "password required"
        if public_files:
            label += " (direct file links open)"
        print(f"  {colours.green('Auth')}    {colours.green(label)}")
    else:
        print(f"  {colours.green('Auth')}    {colours.dim('disabled')}")
    if not allow_modify:
        print(colours.dim(
            "  Tip: pass -E/--edit to enable editing, creating folders, uploading "
            "and deleting."
        ))
    exposed = host not in ("127.0.0.1", "localhost", "::1")
    if exposed and password_required and not public_files:
        print(colours.dim("  Network access is protected by the access password."))
    if exposed and password_required and public_files:
        print(
            colours.yellow(
                "  Direct file links under /raw are open to anyone who knows the URL."
            )
        )
    if exposed and allow_modify and not password_required:
        print(
            colours.red(
                "  Warning: editing, uploading and deleting are enabled without a password."
            )
        )
    print(colours.dim("  Press Ctrl+C to stop."))
    print()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="online-explorer",
        description=(
            "Browse, preview, edit, upload, rename and delete files from a browser. "
            "A batteries-included replacement for `python -m http.server`."
        ),
        epilog=(
            "examples:\n"
            "  online-explorer\n"
            "  online-explorer ./docs ./assets -p 8080\n"
            "  online-explorer . --edit --password\n"
            "  online-explorer . --ignore node_modules --ignore '*.log'\n"
            "  python -m online_explorer ~/notes --host 0.0.0.0 -p 9000 -P s3cret\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "directories",
        nargs="*",
        metavar="DIR",
        help="directories to share (default: current directory); "
        "the first one is opened by default",
    )
    parser.add_argument(
        "-p", "--port", type=int, default=8000,
        help="port to listen on (default: 8000)",
    )
    parser.add_argument(
        "-H", "--host", default="0.0.0.0",
        help="interface to bind (default: 0.0.0.0, like `python -m http.server`; "
        "use 127.0.0.1 to restrict access to this machine)",
    )
    parser.add_argument(
        "-E", "--edit", action="store_true",
        help="allow editing, creating folders, uploading, renaming and deleting "
        "files from the browser (default: off)",
    )
    parser.add_argument(
        "-P", "--password", nargs="?", const=_PASSWORD_PROMPT, default=None,
        metavar="PASSWORD",
        help="require this password before browsing; omit the value to be prompted "
        "securely (the browser session expires when it is closed)",
    )
    parser.add_argument(
        "--public-files", action="store_true",
        help="relaxed auth: keep /raw/<root>/<file> links open without a password "
        "even when --password is set, so third-party tools can fetch files by "
        "direct URL; the API and directory browsing stay protected",
    )
    parser.add_argument(
        "--ignore", action="append", default=[], metavar="PATTERN",
        help="hide files and directories matching this glob pattern from the "
        "tree, listings and search; repeat the flag or separate patterns with "
        "commas (e.g. --ignore node_modules --ignore '*.log')",
    )
    parser.add_argument(
        "--absolute", action="store_true",
        help="send absolute paths of shared directories and files to the browser "
        "(default: hidden, only relative paths)",
    )
    parser.add_argument(
        "-v", "--verbose", action="store_true",
        help="print application events to stderr at DEBUG level (thumbnail "
        "rejections, search backend); warnings such as a thumbnail that could "
        "not be built show up either way. Nothing is written to disk",
    )
    parser.add_argument(
        "-V", "--version", action="version", version=f"%(prog)s {__version__}",
    )
    return parser


def main(argv: Optional[List[str]] = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)

    if not 0 < args.port < 65536:
        parser.error("port must be between 1 and 65535")

    directories = args.directories or ["."]
    try:
        mounts = build_mounts(directories)
    except MountError as exc:
        parser.error(str(exc))

    allow_edit = args.edit
    allow_upload = args.edit
    ignore = normalize_ignore(args.ignore)

    # Terminal-only logging: warnings by default, everything at DEBUG with -v.
    configure_logging(args.verbose)

    password = args.password
    if password is _PASSWORD_PROMPT:
        try:
            password = getpass.getpass("Access password: ")
        except (EOFError, KeyboardInterrupt):
            print("\nAborted.", file=sys.stderr)
            sys.exit(1)
        if not password:
            parser.error("password must not be empty")
    elif password is not None and not password.strip():
        parser.error("password must not be empty")

    app = create_app(
        mounts,
        allow_edit=allow_edit,
        allow_upload=allow_upload,
        password=password,
        public_files=args.public_files,
        expose_absolute_paths=args.absolute,
        ignore=ignore,
    )

    print_banner(
        mounts,
        args.host,
        args.port,
        args.edit,
        password_required=bool(password),
        public_files=args.public_files,
        expose_absolute_paths=args.absolute,
        ignore=ignore,
    )

    import uvicorn

    try:
        uvicorn.run(app, host=args.host, port=args.port, log_level="info")
    except KeyboardInterrupt:  # pragma: no cover
        pass
    except OSError as exc:  # pragma: no cover - port already in use etc.
        print(f"Failed to start the server: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":  # pragma: no cover
    main()
