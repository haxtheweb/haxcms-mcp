"""Settings for the HAXcms MCP server.

All settings come from environment variables (prefix ``HAXCMS_MCP_``), via pydantic-settings.
A dotenv file is read only when ``HAXCMS_MCP_ENV_FILE`` names one explicitly: a stdio server
is started from whatever folder the agent has open, so an implicit ``.env`` in the working
directory would let that folder reconfigure the server. See PLAN.md Section 4 for the table.
"""

from __future__ import annotations

import ipaddress
import os
from collections.abc import Sequence
from pathlib import Path
from typing import Annotated, Any, Literal
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import (
    BaseSettings,
    DotEnvSettingsSource,
    NoDecode,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
)

ENV_FILE_VARIABLE = "HAXCMS_MCP_ENV_FILE"


class Settings(BaseSettings):
    """Operator configuration for one HAXcms MCP process (one Instance)."""

    model_config = SettingsConfigDict(
        env_prefix="HAXCMS_MCP_",
        extra="ignore",
    )

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        """Security: never read `.env` from the working directory implicitly. Only the file
        the operator names in HAXCMS_MCP_ENV_FILE is loaded (real environment variables
        still win over it)."""
        sources: list[PydanticBaseSettingsSource] = [init_settings, env_settings]
        explicit = os.environ.get(ENV_FILE_VARIABLE, "").strip()
        if explicit:
            sources.append(
                DotEnvSettingsSource(settings_cls, env_file=explicit, env_file_encoding="utf-8")
            )
        sources.append(file_secret_settings)
        return tuple(sources)

    # --- Connection -------------------------------------------------------
    base_url: str = Field(description="Instance root, e.g. http://localhost:3000")
    username: str | None = None
    # SecretStr (security): the password never shows up in repr(), logs or validation errors
    password: SecretStr | None = None
    default_site: str | None = None
    no_auth: bool = False

    # --- Behaviour ----------------------------------------------------------
    read_only: bool = False
    # Tool names to unregister at startup (comma-separated), e.g. "archive_site,delete_page":
    # an operator can narrow the surface an agent sees without forking the server.
    deny_tools: Annotated[list[str], NoDecode] = Field(default_factory=list)
    # The 37 typed add_<block> tools (add_video, add_multiple_choice, ...) repeat what
    # add_block + get_block_schema already do and are about a third of tools/list, which
    # every client loads into the model's context. Off by default; set true to expose them.
    typed_block_tools: bool = False
    rate_limit_rps: float = 4.0
    rate_limit_burst: int = 8
    rate_limit_max_wait_s: float = 30.0
    # Per-caller HTTP mode: RATE_LIMIT_RPS/BURST apply per user; this caps all users together.
    rate_limit_total_rps: float = 16.0
    retry_max: int = 3
    timeout_s: float = 60.0
    export_timeout_s: float = 300.0
    catalog_live_ttl_s: int = 600

    # --- File sources and outputs -------------------------------------------
    output_dir: Path = Path("haxcms-mcp-output")
    # Folders local-path sources may come from. Empty (the default) turns local-path sources
    # off: the working directory is often $HOME or / and holds this server's own .env
    # (security audit). Dotfiles and key files are refused even inside a root.
    input_roots: Annotated[list[Path], NoDecode] = Field(default_factory=list)
    max_inline_base64_mb: int = 10
    # Largest `html` / `inner_html` / `text` (and other *_html) argument one tool call may
    # carry, in UTF-8 bytes (security audit): bounds what the lxml pipeline parses.
    max_html_bytes: int = 2 * 1024 * 1024

    # --- Transport ------------------------------------------------------------
    transport: Literal["stdio", "http"] = "stdio"
    http_host: str = "127.0.0.1"
    http_port: int = 8765
    http_path: str = "/mcp"
    log_level: str = "INFO"

    # --- HTTP transport security (#3140, docs/adr/0004) -------------------------
    # "none": one process-wide HAXcms identity (env credentials / login tool), loopback only.
    # "haxcms": every MCP request must carry `Authorization: Bearer <HAXcms access token>`;
    # each caller acts as their own HAXcms user and env credentials are never used.
    http_auth: Literal["none", "haxcms"] = "none"
    # Public URL of this MCP endpoint's origin (OAuth protected-resource metadata, RFC 9728).
    public_url: str | None = None
    # Authorization server advertised to clients; defaults to the HAXcms instance (option A).
    authorization_server_url: str | None = None
    # None = decided by transport: private/loopback URL sources and local-path sources are
    # allowed over stdio and refused over HTTP.
    allow_private_url_sources: bool | None = None
    allow_local_sources: bool | None = None
    # Send URL sources through this egress proxy (http://host:port). The proxy then does DNS
    # and decides what is reachable, so it must block internal addresses itself; only
    # IP-literal URLs are still checked here. Unset: direct, DNS-pinned connections.
    url_sources_proxy: str | None = None
    # DNS-rebinding protection (security audit): the HTTP transport only answers requests whose
    # Host is loopback, the bind address, the PUBLIC_URL host, or one of these; a browser
    # Origin must be loopback, same-origin, or one of HTTP_ALLOWED_ORIGINS. Comma-separated.
    http_allowed_hosts: Annotated[list[str], NoDecode] = Field(default_factory=list)
    http_allowed_origins: Annotated[list[str], NoDecode] = Field(default_factory=list)
    # Per client address: after this many refused bearer tokens in a minute, answer 429
    # without asking HAXcms (0 disables). Unset: see `auth_failure_limit`.
    auth_failures_per_minute: int | None = None
    # Per-caller mode: results expire, are capped per user, and are fetched via signed links.
    output_ttl_s: int = 3600
    output_caller_quota_mb: int = 200
    # Download links are unauthenticated bearer capabilities (output_store.py): keep them short.
    download_ttl_s: int = 300
    # Largest HAXcms response read as a binary download (site zips, exports), streamed.
    download_max_mb: int = 500

    # --- Test-only -------------------------------------------------------------
    test_haxcms_dir: Path | None = None
    test_haxcms_version: str = "26.12.2"
    test_keep_runtime: bool = False

    @field_validator("base_url")
    @classmethod
    def _normalise_base_url(cls, value: str) -> str:
        """Require an http(s) URL and strip any trailing slash."""
        stripped = value.strip()
        if not stripped:
            raise ValueError("HAXCMS_MCP_BASE_URL must not be empty")
        if not stripped.startswith(("http://", "https://")):
            raise ValueError(
                f"HAXCMS_MCP_BASE_URL must start with http:// or https:// (got {stripped!r})"
            )
        return stripped.rstrip("/")

    @field_validator("input_roots", mode="before")
    @classmethod
    def _split_input_roots(cls, value: Any) -> Any:
        """Accept an os.pathsep-separated string from the environment."""
        if isinstance(value, str):
            return [p.strip() for p in value.split(os.pathsep) if p.strip()]
        if isinstance(value, Sequence) and not isinstance(value, str | bytes):
            return list(value)
        return value

    @field_validator("http_allowed_hosts", "http_allowed_origins", "deny_tools", mode="before")
    @classmethod
    def _split_csv(cls, value: Any) -> Any:
        if isinstance(value, str):
            return [part.strip() for part in value.split(",") if part.strip()]
        return value

    @field_validator("log_level")
    @classmethod
    def _upper_log_level(cls, value: str) -> str:
        return value.strip().upper()

    @model_validator(mode="after")
    def _fail_closed_http(self) -> Settings:
        """Never serve HTTP beyond loopback without per-caller auth (#3140)."""
        if self.transport != "http" or self.http_auth != "none":
            return self
        if not is_loopback_host(self.http_host):
            raise ValueError(
                f"refusing to serve the HTTP transport on {self.http_host!r} without "
                "authentication: set HAXCMS_MCP_HTTP_AUTH=haxcms (each caller then acts as "
                "their own HAXcms user), or bind to 127.0.0.1"
            )
        return self

    @model_validator(mode="after")
    def _require_tls_when_exposed(self) -> Settings:
        """Bearer tokens from other hosts must not travel in clear text (security audit)."""
        if not self.per_caller_auth or is_loopback_host(self.http_host):
            return self
        if not (self.public_url or "").lower().startswith("https://"):
            raise ValueError(
                "HAXCMS_MCP_HTTP_AUTH=haxcms on a non-loopback bind needs "
                "HAXCMS_MCP_PUBLIC_URL=https://... (terminate TLS in front of this server): "
                "callers send their HAXcms access token on every request"
            )
        return self

    # --- derived -------------------------------------------------------------------
    @property
    def per_caller_auth(self) -> bool:
        """True when each MCP caller brings their own HAXcms token (HTTP + http_auth)."""
        return self.transport == "http" and self.http_auth != "none"

    @property
    def transport_guard(self) -> dict[str, Any]:
        """Host/Origin validation kwargs for FastMCP's HTTP transport (DNS rebinding)."""
        hosts = list(self.http_allowed_hosts)
        origins = list(self.http_allowed_origins)
        if self.public_url:
            public = urlsplit(self.public_url)
            if public.hostname:
                hosts.append(public.netloc)
                hosts.append(public.hostname)
                origins.append(f"{public.scheme}://{public.netloc}")
        return {
            "host_origin_protection": True,
            "allowed_hosts": hosts,
            "allowed_origins": origins,
        }

    @property
    def auth_failure_limit(self) -> int:
        """Refused bearers per minute and address before a 429; 0 is no limit.

        Security: an https PUBLIC_URL means a reverse proxy holds TLS, and every caller then
        arrives from the proxy's address. One shared count would let any one of them lock out
        everybody, so the limit is off there unless it is set.
        """
        if self.auth_failures_per_minute is not None:
            return self.auth_failures_per_minute
        return 0 if (self.public_url or "").lower().startswith("https://") else 20

    @property
    def ssrf_guard_enabled(self) -> bool:
        if self.allow_private_url_sources is not None:
            return not self.allow_private_url_sources
        return self.transport == "http"

    @property
    def local_sources_enabled(self) -> bool:
        if self.allow_local_sources is not None:
            return self.allow_local_sources
        return self.transport != "http"


def is_loopback_host(host: str) -> bool:
    """`localhost` or a loopback IP literal (`0.0.0.0` / `::` bind everything: not loopback)."""
    value = host.strip().strip("[]").lower()
    if value == "localhost":
        return True
    try:
        return ipaddress.ip_address(value).is_loopback
    except ValueError:
        return False


def load_settings(**overrides: Any) -> Settings:
    """Load settings from the environment (and HAXCMS_MCP_ENV_FILE) with keyword overrides."""
    return Settings(**overrides)
