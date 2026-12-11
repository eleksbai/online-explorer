#!/usr/bin/env python3
"""Run Online Explorer from this source tree, without installing it first."""

import sys
from pathlib import Path

_SRC = str(Path(__file__).resolve().parent / "src")
if sys.path[0] != _SRC:
    sys.path.insert(0, _SRC)

try:
    from online_explorer.cli import main
except ImportError as exc:  # pragma: no cover - depends on the host interpreter
    sys.exit(
        f"{exc}\n\n"
        "The dependencies are missing in this interpreter. Use one of:\n"
        "  uv sync && uv run python main.py\n"
        "  pip install -e . && python main.py\n"
        "  pip install fastapi 'uvicorn[standard]' python-multipart pillow\n"
    )

if __name__ == "__main__":
    main()
