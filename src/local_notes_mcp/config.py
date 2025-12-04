"""
Tiny configuration helpers for the Local Notes MCP server.

Right now we only care about where the notes live on disk.
Later, if the project grows, this is a nice place to add more settings.
"""

from __future__ import annotations

import os
from pathlib import Path

# Name of the environment variable we look at.
NOTES_ROOT_ENV_VAR = "NOTES_ROOT"

# Default path used when NOTES_ROOT is not set.
# /notes is container-friendly and matches what we'll use in Docker later.
DEFAULT_NOTES_ROOT = Path("/notes")


def _normalize_path(raw: str) -> Path:
    """
    Take a raw path string from the user and turn it into a nice absolute Path.

    We support:
    - ~ (home directories)
    - relative paths (we resolve them against the current working directory)
    """
    expanded = os.path.expanduser(raw)
    return Path(expanded).resolve()


def get_notes_root() -> Path:
    """
    Return the directory where notes live.

    Priority:
    1. NOTES_ROOT env var, if set
    2. The DEFAULT_NOTES_ROOT (/notes)
    """
    raw = os.getenv(NOTES_ROOT_ENV_VAR)
    if not raw:
        return DEFAULT_NOTES_ROOT

    return _normalize_path(raw)


# Convenience: most of the code can just import this constant.
# If you ever need to re-read the environment at runtime, call get_notes_root().
NOTES_ROOT: Path = get_notes_root()
