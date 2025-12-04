from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError

from local_notes_mcp.config import get_notes_root
from local_notes_mcp.filesystem import (
    ALLOWED_EXTENSIONS,
    NoteSummary,
    load_note_content,
)
from local_notes_mcp.filesystem import (
    list_notes as fs_list_notes,
)
from local_notes_mcp.filesystem import (
    search_notes as fs_search_notes,
)

logger = logging.getLogger(__name__)

# This is the MCP server instance that tools attach to
mcp = FastMCP("Local Notes MCP Server")


# --- Structured output type for get_note ------------------------------------


@dataclass
class NoteContent:
    """Result returned by the get_note tool."""

    # Relative, POSIX-style path under the notes root
    path: str
    # File extension (e.g. ".md")
    extension: str
    # Full text content of the note
    content: str


# --- Internal helpers --------------------------------------------------------


def _normalize_extension(extension: str | None) -> str | None:
    """Normalize an extension like 'md' or '.md' to '.md', or return None.

    Real path handling, traversal checks, and root resolution are all delegated
    to the filesystem layer. This function just cleans up user input.
    """
    if extension is None:
        return None

    ext = extension.strip().lower()
    if not ext:
        return None

    if not ext.startswith("."):
        ext = f".{ext}"

    # Enforce the same extension policy as the filesystem module
    if ext not in ALLOWED_EXTENSIONS:
        raise ToolError(
            f"Unsupported extension '{ext}'. "
            f"Allowed extensions: {', '.join(ALLOWED_EXTENSIONS)}"
        )

    return ext


def configure_logging() -> None:
    """Set up a basic logger for local development.

    We keep this tiny and defensive so MCP clients can still override logging
    if they want.
    """
    root_logger = logging.getLogger()
    if root_logger.handlers:
        # Someone else (like an MCP client) already configured logging,
        # so we don't fight it.
        return

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )


# --- Tools -------------------------------------------------------------------


@mcp.tool()
def list_notes(
    subdir: str | None = None,
    extension: str | None = None,
) -> list[NoteSummary]:
    """List notes under the notes root (optionally within a subdirectory).

    Args:
        subdir: Optional relative subdirectory under the notes root.
        extension: Optional extension filter like "md" or ".md".
    """
    try:
        normalized_extension = _normalize_extension(extension) if extension else None
    except ToolError:
        # The message is already clean and user-facing
        raise

    try:
        # All path logic lives in filesystem.list_notes
        return fs_list_notes(subdir=subdir, extension=normalized_extension)
    except FileNotFoundError as exc:
        logger.warning("Subdirectory not found in list_notes: %s", subdir, exc_info=exc)
        raise ToolError(f"Subdirectory not found: {subdir}") from exc
    except Exception as exc:
        logger.exception("Unexpected error while listing notes (subdir=%r)", subdir)
        raise ToolError("Unexpected error while listing notes") from exc


@mcp.tool()
def search_notes(
    query: str,
    extension: str | None = None,
    max_results: int = 50,
) -> list[NoteSummary]:
    """Search notes by filename (case-insensitive substring).

    Args:
        query: Substring to search for in note filenames.
        extension: Optional extension filter like "md" or ".md".
        max_results: Maximum number of results to return (default 50).
    """
    cleaned_query = query.strip()
    if not cleaned_query:
        raise ToolError("Query must not be empty")

    if max_results <= 0:
        raise ToolError("max_results must be a positive integer")

    try:
        normalized_extension = _normalize_extension(extension) if extension else None
    except ToolError:
        raise

    try:
        # filesystem.search_notes should already do filename-only,
        # case-insensitive substring search.
        results = fs_search_notes(query=cleaned_query, extension=normalized_extension)
    except Exception as exc:
        logger.exception(
            "Unexpected error while searching notes (query=%r)",
            cleaned_query,
        )
        raise ToolError("Unexpected error while searching notes") from exc

    # Enforce max_results at the MCP layer
    return results[:max_results]


@mcp.tool()
def get_note(path: str) -> NoteContent:
    """Get the contents of a note by its relative path.

    Args:
        path: Relative, POSIX-style path under the notes root,
              e.g. "python/asyncio.md".
    """
    cleaned_path = path.strip()
    if not cleaned_path:
        raise ToolError("Path must not be empty")

    # Normalize to POSIX-style for consistency in the API,
    # but let the filesystem layer handle safety and root resolution.
    relative = Path(cleaned_path)
    normalized_path = relative.as_posix()

    try:
        content = load_note_content(normalized_path)
    except FileNotFoundError as exc:
        logger.warning(
            "Invalid note path in get_note: %s",
            normalized_path,
            exc_info=exc,
        )
        raise ToolError(f"Note not found: {normalized_path}") from exc
    except ValueError as exc:
        # Assuming filesystem.load_note_content uses ValueError for invalid paths, etc.
        logger.warning(
            "Invalid note path in get_note: %s", normalized_path, exc_info=exc
        )
        raise ToolError(str(exc)) from exc
    except Exception as exc:
        logger.exception("Unexpected error while loading note: %s", normalized_path)
        raise ToolError("Unexpected error while loading note") from exc

    extension = relative.suffix.lower()

    return NoteContent(
        path=normalized_path,
        extension=extension,
        content=content,
    )


# --- Entry point -------------------------------------------------------------


def main() -> None:
    """Entry point for running the MCP server over stdio.

    This is what gets called when running `python -m local_notes_mcp`
    or executing this module directly.
    """
    configure_logging()
    notes_root = get_notes_root()
    logger.info("Starting Local Notes MCP Server (notes_root=%s)", notes_root)

    try:
        # FastMCP will run until the MCP client disconnects or we get Ctrl+C.
        mcp.run()  # stdio is the default transport for FastMCP
    except KeyboardInterrupt:
        # This just keeps shutdown from spamming a big traceback.
        logger.info("Shutting down Local Notes MCP Server (KeyboardInterrupt)")


if __name__ == "__main__":
    main()
