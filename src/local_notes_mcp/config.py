from __future__ import annotations

import logging
import os
from pathlib import Path

logger = logging.getLogger(__name__)

# Project root is two levels up from this file (src/local_notes_mcp/config.py)
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEMO_NOTES_ROOT = PROJECT_ROOT / "demo-notes"

# This is the "Docker default" – where the container expects notes to be mounted.
DEFAULT_DOCKER_NOTES_ROOT = Path("/notes")


def _env_path(var_name: str) -> Path | None:
    """Return a resolved Path from an env var, or None if not set/empty.

    We’re intentionally pretty forgiving here – if the path does not exist,
    we still return it and let the rest of the app deal with that.
    """
    raw = os.environ.get(var_name)
    if not raw:
        return None

    try:
        return Path(raw).expanduser().resolve()
    except (OSError, RuntimeError) as exc:
        logger.warning(
            "Ignoring invalid %s value %r (%s)", var_name, raw, exc
        )
        return None


def get_notes_root() -> Path:
    """Resolve the root directory for notes.

    Resolution order (first non-None value wins):

    1. $NOTES_ROOT
       - This is the main way to point the server at a notes directory.
       - In Docker, this is expected to be `/notes` (and we set that as a
         default in the Dockerfile), with a read-only volume mounted there.

    2. $LOCAL_NOTES_MCP_NOTES_ROOT (dev convenience)
       - Handy for local development without touching global env or Docker.

    3. `demo-notes/` directory inside the repo (if present)
       - This makes "clone and run" work out of the box: you immediately get
         a small set of example notes.

    4. `/notes` (DEFAULT_DOCKER_NOTES_ROOT)
       - Final fallback, mainly relevant when running inside a container
         where `/notes` is a mounted volume.
    """
    # 1. Primary: NOTES_ROOT
    env_notes_root = _env_path("NOTES_ROOT")
    if env_notes_root is not None:
        return env_notes_root

    # 2. Dev convenience: LOCAL_NOTES_MCP_NOTES_ROOT
    dev_notes_root = _env_path("LOCAL_NOTES_MCP_NOTES_ROOT")
    if dev_notes_root is not None:
        return dev_notes_root

    # 3. Repo demo-notes (for "clone and run")
    if DEMO_NOTES_ROOT.exists():
        return DEMO_NOTES_ROOT

    # 4. Docker default
    return DEFAULT_DOCKER_NOTES_ROOT


# This is what the rest of the code uses.
NOTES_ROOT: Path = get_notes_root()
