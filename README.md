# Local Notes MCP Server

Small, proof-of-concept MCP server written in Python.

The server exposes local notes (under a configurable root directory) via
three read-only tools:

- `list_notes` – list available notes under the root (with nested directories)
- `search_notes` – filename-only search across the notes tree
- `get_note` – read the contents of a single note

The implementation is intentionally minimal and focused on clarity.

## Run locally

### 1. Create a virtual environment

From the project root:

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate