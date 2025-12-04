from __future__ import annotations

from local_notes_mcp.config import NOTES_ROOT
from local_notes_mcp.filesystem import list_notes, load_note_content


def test_notes_root_is_directory() -> None:
    # Basic sanity: our configured notes root should exist and be a directory.
    assert NOTES_ROOT.is_dir(), f"NOTES_ROOT should be a directory, got: {NOTES_ROOT}"


def test_list_notes_returns_at_least_one_note() -> None:
    # We expect at least one note in the configured notes folder.
    notes = list_notes()
    assert notes, "Expected at least one note from list_notes()."

    first = notes[0]
    file_path = NOTES_ROOT / first.path
    assert file_path.is_file(), f"Underlying file does not exist for {first.path}"


def test_load_note_content_is_not_empty() -> None:
    # Pick the first note and make sure we can read non-empty content.
    notes = list_notes()
    assert notes, "Expected at least one note to test load_note_content()."

    first = notes[0]
    content = load_note_content(first.path)

    assert isinstance(content, str)
    assert content.strip(), "Note content should not be empty."
