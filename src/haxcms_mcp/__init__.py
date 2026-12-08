"""HAXcms MCP: an MCP server for operating a self-hosted HAXcms NodeJS instance."""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version

try:
    # The installed distribution is the single source: pyproject.toml sets it and the release
    # workflow keeps server.json equal to it.
    __version__ = version("haxcms-mcp")
except PackageNotFoundError:  # running from a source tree that was never installed
    __version__ = "0.0.0+unknown"
