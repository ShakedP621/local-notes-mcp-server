from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

import os

from .config import NOTES_ROOT


# Central list of allowed note file extensions
# we keep them lowercased and with the leading dot.
ALLOWED_EXTENSIONS: tuple[str, ...] = (".md", ".txt", ".rst", ".org")


@dataclass(slots=True)
class NoteSummary:
    """
    Small summary of a note living under NOTES_ROOT.

    - path: relative to NOTES_ROOT, using forward slashes
    - name: filename without extension
    - extension: file extension, including the dot (e.g. ".md")
    - size_bytes: file size in bytes
    - modified_iso: last modification time in ISO 8601 (UTC)
    """
    path: str
    name: str
    extension: str
    size_bytes: int
    modified_iso: str


# Resolve NOTES_ROOT once so we have a canonical base path.
_NOTES_ROOT_RESOLVED = NOTES_ROOT.resolve()


def _normalize_extension(ext: str) -> str:
    """Normalize an extension string to '.ext' lowercase form."""
    ext = ext.strip().lower()
    if not ext.startswith("."):
        ext = f".{ext}"
    return ext


def _ensure_inside_notes_root(path: Path) -> Path:
    """
    Make sure the given path is inside NOTES_ROOT.

    We resolve the path and then check that NOTES_ROOT is a parent.
    If not, we raise ValueError instead of letting callers wander off.
    """
    resolved = path.resolve()
    try:
        resolved.relative_to(_NOTES_ROOT_RESOLVED)
    except ValueError as exc:
        raise ValueError(f"Path {path!r} escapes NOTES_ROOT") from exc
    return resolved


def _resolve_subdir(subdir: Optional[str]) -> Path:
    """
    Resolve an optional subdir under NOTES_ROOT safely.

    - Rejects attempts to escape NOTES_ROOT (e.g. '../..').
    - Ensures the resulting path exists and is a directory.
    """
    base = _NOTES_ROOT_RESOLVED if not subdir else _NOTES_ROOT_RESOLVED / subdir
    base = _ensure_inside_notes_root(base)

    if not base.exists():
        raise FileNotFoundError(f"Subdir {subdir!r} does not exist under NOTES_ROOT")
    if not base.is_dir():
        raise NotADirectoryError(f"Subdir {subdir!r} is not a directory under NOTES_ROOT")

    return base


def _make_summary(path: Path) -> NoteSummary:
    """
    Build a NoteSummary for a given file path under NOTES_ROOT.
    """
    path = _ensure_inside_notes_root(path)

    if not path.is_file():
        raise FileNotFoundError(f"{path} is not a file")

    stat = path.stat()
    rel_path = path.relative_to(_NOTES_ROOT_RESOLVED).as_posix()
    ext = path.suffix.lower()
    name = path.stem

    modified_iso = datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat()

    return NoteSummary(
        path=rel_path,
        name=name,
        extension=ext,
        size_bytes=stat.st_size,
        modified_iso=modified_iso,
    )


def list_notes(
    subdir: Optional[str] = None,
    extension: Optional[str] = None,
) -> List[NoteSummary]:
    """
    List notes under NOTES_ROOT (optionally under a subdir).

    - Only files with ALLOWED_EXTENSIONS are included.
    - If `extension` is provided, it's used as an extra filter.
      (e.g. ".md" or "md" both work; case-insensitive.)
    - All returned NoteSummary.path values are relative to NOTES_ROOT
      and use forward slashes.
    """
    base = _resolve_subdir(subdir)

    ext_filter = None
    if extension is not None:
        ext_filter = _normalize_extension(extension)
        # If the caller asks for something outside ALLOWED_EXTENSIONS,
        # we just won't find any matches.
        if ext_filter not in ALLOWED_EXTENSIONS:
            return []

    results: List[NoteSummary] = []

    for dirpath, dirnames, filenames in os.walk(base):
        # Don't descend into symlinked directories; keeps things simple and safe.
        dirnames[:] = [
            d for d in dirnames
            if not (Path(dirpath) / d).is_symlink()
        ]

        for filename in filenames:
            full_path = Path(dirpath) / filename

            # Skip symlinked files to avoid weird edge cases.
            if full_path.is_symlink():
                continue

            ext = full_path.suffix.lower()
            if ext not in ALLOWED_EXTENSIONS:
                continue
            if ext_filter is not None and ext != ext_filter:
                continue

            summary = _make_summary(full_path)
            results.append(summary)

    # Sort for deterministic output (by relative path).
    results.sort(key=lambda n: n.path)
    return results


def search_notes(
    query: str,
    subdir: Optional[str] = None,
    extension: Optional[str] = None,
    max_results: int = 50,
) -> List[NoteSummary]:
    """
    Search notes by filename only (case-insensitive substring match).

    - `query` is matched against the filename (with extension).
    - Optional `subdir` to limit the search area.
    - Optional `extension` filter, same rules as list_notes.
    - `max_results` limits how many matches we return (best-effort).
    """
    if max_results <= 0:
        return []

    query_cf = query.casefold()

    # For now we keep it simple and reuse list_notes; if the tree becomes
    # huge, this is where we'd optimize.
    notes = list_notes(subdir=subdir, extension=extension)
    results: List[NoteSummary] = []

    for note in notes:
        filename = f"{note.name}{note.extension}"
        if query_cf in filename.casefold():
            results.append(note)
            if len(results) >= max_results:
                break

    return results


def load_note_content(rel_path: str) -> str:
    """
    Load a single note's content by relative path (e.g. 'python/asyncio.md').

    - `rel_path` must be relative to NOTES_ROOT.
    - Attempts to escape NOTES_ROOT (e.g. '../..') are rejected.
    - Only ALLOWED_EXTENSIONS are accepted.
    - Content is read as UTF-8 with replacement for bad bytes.
    """
    candidate = _NOTES_ROOT_RESOLVED / rel_path
    candidate = _ensure_inside_notes_root(candidate)

    if candidate.is_dir():
        raise IsADirectoryError(f"{rel_path!r} is a directory, not a file")

    if candidate.is_symlink():
        # Keeping it simple: no symlinked notes.
        raise ValueError("Symlinked notes are not supported")

    if not candidate.exists():
        raise FileNotFoundError(f"Note {rel_path!r} does not exist under NOTES_ROOT")

    ext = candidate.suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(f"Extension {ext!r} is not allowed for notes")

    # Read as UTF-8; if the file has odd bytes we just replace them.
    return candidate.read_text(encoding="utf-8", errors="replace")


__all__ = [
    "NoteSummary",
    "ALLOWED_EXTENSIONS",
    "list_notes",
    "search_notes",
    "load_note_content",
]
