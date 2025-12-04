from __future__ import annotations

from local_notes_mcp.server import main


def run() -> None:
    """Small wrapper so the package can be run as a module."""
    main()


if __name__ == "__main__":
    run()
