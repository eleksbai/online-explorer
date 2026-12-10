"""Hatchling build hook: unpack the bundled ripgrep binaries into the wheel.

The four official ripgrep executables are committed as a single archive under
``vendor/ripgrep/*.zip`` (see that folder's README for provenance and license).
At build time this hook extracts them into ``src/online_explorer/_bin/`` so the
wheel ships loose, directly-executable binaries; ``_bin`` is a VCS-ignored build
artifact, declared under ``[tool.hatch.build.targets.wheel] artifacts``.

If the vendor archive is absent the hook is a no-op and ``/api/grep`` simply
falls back to a system ``rg``/``grep`` or the built-in Python walker.
"""

from __future__ import annotations

import os
import stat
import zipfile

from hatchling.builders.hooks.plugin.interface import BuildHookInterface


class RipgrepBundleHook(BuildHookInterface):
    PLUGIN_NAME = "ripgrep-bundle"

    def initialize(self, version, build_data):  # noqa: ARG002 - signature fixed by hatchling
        vendor = os.path.join(self.root, "vendor", "ripgrep")
        if not os.path.isdir(vendor):
            return
        archives = sorted(f for f in os.listdir(vendor) if f.lower().endswith(".zip"))
        if not archives:
            return
        archive = os.path.join(vendor, archives[-1])
        dest = os.path.join(self.root, "src", "online_explorer", "_bin")
        os.makedirs(dest, exist_ok=True)
        with zipfile.ZipFile(archive) as zf:
            for name in zf.namelist():
                if not name.startswith("bin/") or name.endswith("/"):
                    continue
                target = os.path.join(dest, os.path.basename(name))
                with open(target, "wb") as handle:
                    handle.write(zf.read(name))
                if not name.lower().endswith(".exe"):
                    # Preserve the executable bit; wheels do not carry it and the
                    # binaries land in site-packages, which may be read-only later.
                    try:
                        mode = os.stat(target).st_mode
                        os.chmod(target, mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
                    except OSError:
                        pass
