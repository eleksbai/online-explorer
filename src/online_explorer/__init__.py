"""Online Explorer - a colorful local file explorer in your browser.

An enhanced replacement for ``python -m http.server``: browse one or more
directories, preview common file types, edit and upload files (opt-in).
"""

from importlib.metadata import PackageNotFoundError, version

# The version comes from git tags through hatch-vcs (see pyproject.toml), so
# ``pyproject.toml`` no longer carries a hand-maintained version number.
try:
    __version__ = version("online-explorer")
except PackageNotFoundError:  # pragma: no cover - running from a source tree
    __version__ = "0.0.0"

from .app import create_app  # noqa: E402
from .fs import Mount, build_mounts  # noqa: E402

__all__ = ["create_app", "Mount", "build_mounts", "__version__"]
