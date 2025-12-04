from __future__ import annotations

from pathlib import Path
import os
import logging

logger = logging.getLogger(__name__)

# This file lives at: <project_root>/src/local_notes_mcp/config.py
# So:
# - PACKAGE_ROOT = <project_root>/src/local_notes_mcp
# - PROJECT_ROOT = <project_root>/src
PACKAGE_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = PACKAGE_ROOT.parent

# Our default notes folder inside the repo
DEFAULT_NOTES_ROOT = PROJECT_ROOT.parent / "demo-notes"


def get_notes_root() -> Path:
    """Return the root directory for notes.

    Precedence:
      1) LOCAL_NOTES_MCP_NOTES_ROOT environment variable, if set
      2) The repo's demo-notes directory.
    """
    env_value = os.getenv("LOCAL_NOTES_MCP_NOTES_ROOT")
    if env_value:
        root = Path(env_value).expanduser()
        logger.info("Using NOTES_ROOT from env: %s", root)
    else:
        root = DEFAULT_NOTES_ROOT
        logger.info("Using default NOTES_ROOT: %s", root)

    return root


# Public, importable notes root used by the rest of the project
NOTES_ROOT: Path = get_notes_root()
