# Small-ish Python base image
FROM python:3.12-slim

# Slightly nicer Python defaults in containers
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Default notes root inside the container.
# This matches what config.py expects in Docker.
ENV NOTES_ROOT=/notes

# App lives here inside the container
WORKDIR /app

# Copy project metadata first (better Docker cache behavior)
COPY pyproject.toml README.md ./

# Copy source code
COPY src ./src

# Install the package into the image
# (this will also pull in dependencies from pyproject.toml)
RUN pip install --no-cache-dir .

# By default, start the MCP server over stdio
CMD ["python", "-m", "local_notes_mcp"]
