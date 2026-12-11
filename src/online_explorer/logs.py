"""Terminal logging: one stderr handler, no files.

The server is a local tool started from a shell, so records go straight to the
terminal that launched it and nothing is ever written to disk. The handler sits
on the root logger while ``online_explorer`` keeps propagating, which leaves
``caplog`` in the tests working unchanged.
"""

from __future__ import annotations

import logging
import sys

#: Name of the application logger; every module logs under it.
LOGGER_NAME = "online_explorer"

_FORMAT = "%(asctime)s %(levelname)-7s %(name)s: %(message)s"
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

#: Tag on our handler so a second ``configure_logging`` updates it in place
#: instead of printing every line twice.
_HANDLER_ATTR = "_online_explorer_handler"


def configure_logging(verbose: bool = False) -> logging.Logger:
    """Send application records to stderr and return the ``online_explorer`` logger.

    Warnings — a thumbnail that could not be built, the search backend falling
    back to the Python walker — are printed either way, because they answer
    "why is this page wrong" without any flag. ``verbose`` drops the level to
    DEBUG, which adds the client-side rejections and per-request detail that
    would only be noise in normal use.
    """
    level = logging.DEBUG if verbose else logging.INFO
    root = logging.getLogger()
    handler = next(
        (item for item in root.handlers if getattr(item, _HANDLER_ATTR, False)),
        None,
    )
    if handler is None:
        handler = logging.StreamHandler(sys.stderr)
        setattr(handler, _HANDLER_ATTR, True)
        handler.setFormatter(logging.Formatter(_FORMAT, _DATE_FORMAT))
        root.addHandler(handler)
    handler.setLevel(level)
    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(level)
    return logger
