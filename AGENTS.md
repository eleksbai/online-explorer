# Agent notes

Online Explorer is a self-hosted web file browser: a FastAPI backend plus a plain
HTML/CSS/JS frontend, packaged into a single wheel and served from it.

## Prefer the simplest design

Pick the design with the fewest moving parts that still solves the problem, and
say no to the rest. This is a small tool people install on a machine they own; its
readability is why anyone trusts it with their files.

- **Put work where it costs least.** The test is simple logic and an unloaded
  server: the browser keeps what it can do for free, the server keeps what must be
  authoritative or shared. Whichever side it lands on, it lands on one —
  half-solutions that have to stay in sync are the usual starting point of a bug.
- **No machinery without a proven need.** No abstraction with a single
  implementation, no config knob nobody asked for, no retry ladder, cache layer or
  state machine invented for a failure that has not happened. When a change starts
  growing that, simplify the approach instead of building it out.
- **Prefer deleting to guarding**, and a direct call to a framework around it.

## Frontend and backend are one artifact

`app.py` serves `static/` out of the same package, so a server never answers a page
it was not built with. Change both sides in the same commit; do not write
status-code fallbacks, dual code paths or version checks for an older or newer
server. The only legitimate negotiation is `GET /api/capabilities`, which describes
the **host environment** — flags, an optional Pillow, an `ffmpeg` binary — not the
shape or version of the API.

## Conventions

- **No build step.** `static/` is hand-written and served as-is: no bundler,
  framework or committed generated artifacts.
- **Every user-visible change touches three docs**: `README.md`, `README.zh-CN.md`
  (kept paragraph-for-paragraph in sync) and `llms.txt`.
- **Never write next to the user's files.** Thumbnails live in an in-memory LRU and
  video frames go through a pipe; uploads and saves are the only writers, and only
  inside the mount.
- **Path safety is a feature.** Anything touching the filesystem goes through
  `fs.py`, which keeps it inside its mount and applies `--ignore`. Absolute paths
  stay out of responses unless the server runs with `--absolute`.
- **Logs go to the terminal only.** `logs.py` installs one stderr handler: no log
  files, no rotation, `-v` for DEBUG.

## Working in the repo

```bash
uv sync                 # dependencies, including the dev group
uv run pytest           # tests
uv run python -m online_explorer . --edit
```

`python main.py [DIR]` runs a source checkout without installing. The version comes
from git tags through hatch-vcs — never put one in `pyproject.toml`.
