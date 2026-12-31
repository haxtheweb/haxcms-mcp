[![Project Status: Active – The project has reached a stable, usable state and is being actively developed.](https://www.repostatus.org/badges/latest/active.svg)](https://www.repostatus.org/#active)
[![CI](https://github.com/haxtheweb/haxcms-mcp/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/haxtheweb/haxcms-mcp/actions/workflows/ci.yml?query=branch%3Amain)
[![OpenSSF Scorecard](https://api.securityscorecards.dev/projects/github.com/haxtheweb/haxcms-mcp/badge)](https://securityscorecards.dev/viewer/?uri=github.com/haxtheweb/haxcms-mcp)
[![License](https://img.shields.io/github/license/haxtheweb/haxcms-mcp)](https://github.com/haxtheweb/haxcms-mcp/blob/main/LICENSE)
[![Contributor Covenant](https://img.shields.io/badge/Contributor%20Covenant-2.1-4baaaa.svg)](/CODE_OF_CONDUCT.md)
[![Community Support](https://badgen.net/badge/support/community/cyan?icon=awesome)](/SUPPORT.md)
[![Discord](https://badgen.net/badge/icon/discord?icon=discord&label)](https://discord.gg/aCGxmRHEJP)
[![#HAXTheWeb](https://img.shields.io/badge/-HAXTheWeb-999999FF?style=flat&logo=data:image/svg%2bxml;base64,PHN2ZyBpZD0iZmVhMTExZTAtMjEwZC00Y2QwLWJhMWQtZGZmOTQyODc0Njg1IiBkYXRhLW5hbWU9IkxheWVyIDEiIHhtbG5zPSJodHRwOi8vd3d3LnczLm9yZy8yMDAwL3N2ZyIgdmlld0JveD0iMCAwIDE4NC40IDEzNS45NyI+PGRlZnM+PHN0eWxlPi5lMWJjMjAyNS0xODAwLTRkYzItODc4NS1jNDZlZDEwM2Y0OTJ7ZmlsbDojMjMxZjIwO308L3N0eWxlPjwvZGVmcz48cGF0aCBjbGFzcz0iZTFiYzIwMjUtMTgwMC00ZGMyLTg3ODUtYzQ2ZWQxMDNmNDkyIiBkPSJNNzguMDcsODMuNDVWNTVIODYuMnY4LjEzaDE2LjI2djQuMDdoNC4wN1Y4My40NUg5OC40VjY3LjE5SDg2LjJWODMuNDVaIi8+PHBvbHlnb24gcG9pbnRzPSIxNTMuMTMgNjMuNyAxNTMuMTMgNTEuMzkgMTQwLjU0IDUxLjM5IDE0MC41NCAzOS4wOSAxMjcuOTUgMzkuMDkgMTI3Ljk1IDI2Ljc5IDEwMi43OCAyNi43OSAxMDIuNzggMzkuMDkgMTE1LjM2IDM5LjA5IDExNS4zNiA1MS4zOSAxMjcuOTUgNTEuMzkgMTI3Ljk1IDYzLjcgMTQwLjU0IDYzLjcgMTQwLjU0IDc2IDEyNy4zNiA3NiAxMjcuMzYgODguMyAxMTQuNzggODguMyAxMTQuNzggMTAwLjYxIDEwMi4xOSAxMDAuNjEgMTAyLjE5IDExMi45MSAxMjcuMzYgMTEyLjkxIDEyNy4zNiAxMDAuNjEgMTM5Ljk1IDEwMC42MSAxMzkuOTUgODguMyAxNTIuNTQgODguMyAxNTIuNTQgNzYgMTY1LjcyIDc2IDE2NS43MiA2My43IDE1My4xMyA2My43Ii8+PHBvbHlnb24gcG9pbnRzPSIzMy4xMyA2My43IDMzLjEzIDUxLjM5IDQ1LjcyIDUxLjM5IDQ1LjcyIDM5LjA5IDU4LjMxIDM5LjA5IDU4LjMxIDI2Ljc5IDgzLjQ4IDI2Ljc5IDgzLjQ4IDM5LjA5IDcwLjg5IDM5LjA5IDcwLjg5IDUxLjM5IDU4LjMxIDUxLjM5IDU4LjMxIDYzLjcgNDUuNzIgNjMuNyA0NS43MiA3NiA1OC44OSA3NiA1OC44OSA4OC4zIDcxLjQ4IDg4LjMgNzEuNDggMTAwLjYxIDg0LjA3IDEwMC42MSA4NC4wNyAxMTIuOTEgNTguODkgMTEyLjkxIDU4Ljg5IDEwMC42MSA0Ni4zMSAxMDAuNjEgNDYuMzEgODguMyAzMy43MiA4OC4zIDMzLjcyIDc2IDIwLjU0IDc2IDIwLjU0IDYzLjcgMzMuMTMgNjMuNyIvPjwvc3ZnPg==)](https://haxtheweb.org/)

# haxcms-mcp

<!-- mcp-name: io.github.haxtheweb/haxcms-mcp -->

An MCP (Model Context Protocol) server that lets an AI agent operate a self-hosted
[HAXcms NodeJS](https://github.com/haxtheweb/haxcms-nodejs) instance the way a human author does
through the HAX dashboard and editor: create and manage sites, build outlines, author page content
with the full block catalog, upload files, change themes, import documents, convert formats, and
export artifacts.

It is a typed HTTP client of a **running** HAXcms instance (pinned 26.8.1) — the system API and
the per-site API are the contract ([ADR-0001](docs/adr/0001-http-wrapper-over-running-haxcms.md)).

**What the agent gets**

- **114 tools** — sites, outline, pages, blocks (the catalog-driven `add_block`, with 37 typed
  `add_*` tools for the Core Blocks available opt-in), files, settings, imports, twelve format
  converters, exports, and site upkeep: the 30-day page trash, archived sites, jobs, plugins
  and the operations they offer agents, link checks, lineage, revision compares, site-wide find and replace, and block usage. Full
  reference: [`docs/tools.md`](docs/tools.md).
- **Resources** — `haxcms://sites`, `haxcms://sites/{site}`, `haxcms://sites/{site}/outline`,
  `haxcms://sites/{site}/pages/{id_or_slug}`, `haxcms://catalog/blocks`,
  `haxcms://catalog/blocks/{tag}`.
- **Prompts** — `hax_author` (the authoring discipline) and three journey prompts:
  `build_page_from_brief`, `scaffold_course_from_outline`, `import_and_polish_document`.

## Install

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
# as a tool, from PyPI (the latest release)
uv tool install haxcms-mcp

# or run it once without installing
uvx haxcms-mcp

# or the latest main, ahead of the next release
uv tool install git+https://github.com/haxtheweb/haxcms-mcp

# or from a clone of this repo
git clone https://github.com/haxtheweb/haxcms-mcp && cd haxcms-mcp
uv tool install .
```

`uv tool install` puts the `haxcms-mcp` command on your PATH.

## Configure

All settings come from environment variables (prefix `HAXCMS_MCP_`). A `.env` file in the
working directory is **not** read: an agent starts the server from whatever folder it has open,
and that folder must not be able to reconfigure it. To keep settings in a file, name it with
`HAXCMS_MCP_ENV_FILE`.

| Variable | Default | Meaning |
|---|---|---|
| `ENV_FILE` | unset | Path of a dotenv file to read settings from (same `HAXCMS_MCP_` names). Real environment variables win over the file |
| `BASE_URL` | **required** | Instance root, e.g. `http://localhost:3000` (trailing slash optional) |
| `USERNAME`, `PASSWORD` | unset | Credentials for auto-login; if unset, the agent must call `login` |
| `DEFAULT_SITE` | unset | Site used by site-scoped tools when no `site` argument is passed |
| `NO_AUTH` | `false` | Instance runs with `HAXCMS_DISABLE_JWT_CHECKS`; send no auth headers |
| `READ_ONLY` | `false` | Read-Only Mode: every non-read-only tool is rejected |
| `TYPED_BLOCK_TOOLS` | `false` | List the 37 typed `add_<block>` tools (`add_video`, `add_multiple_choice`, ...). Off by default: `add_block` + `get_block_schema` cover the same blocks, and the typed tools are about a third of `tools/list`, which clients load into the model's context |
| `DENY_TOOLS` | none | Comma-separated tool names to unregister at startup (e.g. `archive_site,delete_page`); an unknown name fails startup. See [docs/tools.md](docs/tools.md) for the names |
| `RATE_LIMIT_RPS` | `4` | Outbound Budget refill rate (requests/second to HAXcms) |
| `RATE_LIMIT_BURST` | `8` | Outbound Budget capacity |
| `RATE_LIMIT_MAX_WAIT_S` | `30` | Longest a request waits for a budget token before `RATE_LIMITED` |
| `RETRY_MAX` | `3` | Retries on upstream 429 |
| `TIMEOUT_S` | `60` | HTTP timeout for normal calls |
| `EXPORT_TIMEOUT_S` | `300` | HTTP timeout for export/import/converter calls |
| `OUTPUT_DIR` | `./haxcms-mcp-output` | Where exports and converted files are written (on the **server** host) |
| `INPUT_ROOTS` | none (local paths off) | `os.pathsep`-separated folders local-path sources may come from. Unset means agents cannot upload files by path at all; hidden files/folders (`.env`, `.git`, `.ssh`, ...) and key/credential files are refused even inside a root |
| `MAX_INLINE_BASE64_MB` | `10` | Cap for inline `base64:` sources |
| `MAX_HTML_BYTES` | `2097152` (2 MB) | Largest `html` / `inner_html` / `text` (and other `*_html`) argument one tool call may carry, in UTF-8 bytes |
| `TRANSPORT` | `stdio` | `stdio` or `http` (CLI flags override) |
| `HTTP_HOST`, `HTTP_PORT`, `HTTP_PATH` | `127.0.0.1`, `8765`, `/mcp` | HTTP transport bind address |
| `HTTP_AUTH` | `none` | `haxcms`: every HTTP caller must send their own HAXcms access token (see [Serving over HTTP to other people](#serving-over-http-to-other-people)); required to bind beyond loopback |
| `PUBLIC_URL` | `http://<host>:<port>` | Public origin of this server, used in the OAuth protected-resource metadata |
| `AUTHORIZATION_SERVER_URL` | `BASE_URL` | OAuth authorization server advertised to clients |
| `ALLOW_PRIVATE_URL_SOURCES` | off over HTTP | Allow URL sources that resolve to loopback/private/link-local addresses |
| `ALLOW_LOCAL_SOURCES` | off over HTTP | Allow local-path sources (read from the server's disk) |
| `HTTP_ALLOWED_HOSTS`, `HTTP_ALLOWED_ORIGINS` | none | Extra `Host` names / browser origins the HTTP transport answers (comma-separated). Loopback, the bind address and the `PUBLIC_URL` host are always allowed; anything else gets `421`/`403` (DNS-rebinding protection) |
| `AUTH_FAILURES_PER_MINUTE` | `20`, or `0` with an `https` `PUBLIC_URL` | Per client address: after this many refused bearer tokens in a minute, answer `429` without asking HAXcms (`0` disables). An `https` `PUBLIC_URL` means a reverse proxy, where every caller shares one address: limit refused sign-ins at the proxy |
| `RATE_LIMIT_TOTAL_RPS` | `16` | Per-caller HTTP mode: `RATE_LIMIT_RPS`/`BURST` apply to each user, and this caps all users together |
| `DOWNLOAD_MAX_MB` | `500` | Largest site zip / export read from HAXcms (streamed; bigger is refused, compressed bodies are counted decoded) |
| `URL_SOURCES_PROXY` | none | Send URL sources through this egress proxy (`http://host:port`). The proxy then does DNS and must block internal addresses itself; only IP-literal URLs are still checked here |
| `OUTPUT_TTL_S`, `OUTPUT_CALLER_QUOTA_MB`, `DOWNLOAD_TTL_S` | `3600`, `200`, `300` | Per-caller HTTP mode: results expire after `OUTPUT_TTL_S`, each user may keep `OUTPUT_CALLER_QUOTA_MB` on the server, and download links live `DOWNLOAD_TTL_S` (a link is an unauthenticated bearer capability: anyone holding it can download the file until it expires, so treat it as a shareable secret) |
| `LOG_LEVEL` | `INFO` | stderr logging (stdout belongs to the stdio transport) |
| `CATALOG_LIVE_TTL_S` | `600` | Live block-catalog cache lifetime |

Test-only variables (`TEST_HAXCMS_DIR`, `TEST_HAXCMS_VERSION`, `TEST_KEEP_RUNTIME`) are documented
in [PLAN.md Section 4](PLAN.md) and under [Which HAXcms the tests run against](#which-haxcms-the-tests-run-against).

## Run

```bash
export HAXCMS_MCP_BASE_URL=http://localhost:3000
export HAXCMS_MCP_USERNAME=admin
export HAXCMS_MCP_PASSWORD=secret

haxcms-mcp                     # stdio transport (default)
haxcms-mcp --transport http --host 127.0.0.1 --port 8765 --path /mcp
haxcms-mcp --version
```

### Claude Code

stdio (the usual setup):

```bash
claude mcp add haxcms \
  --env HAXCMS_MCP_BASE_URL=http://localhost:3000 \
  --env HAXCMS_MCP_USERNAME=admin \
  --env HAXCMS_MCP_PASSWORD=secret \
  --env HAXCMS_MCP_INPUT_ROOTS="$HOME/haxcms-uploads" \
  -- haxcms-mcp
```

`INPUT_ROOTS` is optional: without it, agents can still upload from URLs and inline
`base64:`/`data:` sources, but not from local paths.

or against a server already running in HTTP mode:

```bash
claude mcp add --transport http haxcms http://127.0.0.1:8765/mcp
```

### Serving over HTTP to other people

Bound to loopback, the HTTP transport behaves like stdio: one HAXcms identity for the whole
process. It only answers requests whose `Host` is loopback (and refuses foreign browser
`Origin`s), so a web page cannot reach it through DNS rebinding. To serve anyone else, turn on per-caller auth. The server refuses to bind a
non-loopback host without it:

```bash
export HAXCMS_MCP_BASE_URL=https://haxcms.example.org
export HAXCMS_MCP_HTTP_AUTH=haxcms
export HAXCMS_MCP_PUBLIC_URL=https://mcp.example.org
haxcms-mcp --transport http --host 0.0.0.0 --port 8765 --path /mcp   # no USERNAME/PASSWORD
```

Each request must carry `Authorization: Bearer <HAXcms access token>`. The server checks the
token with HAXcms and then acts as that user, with that user's permissions. Unauthenticated
requests get `401` plus OAuth protected-resource metadata naming HAXcms as the authorization
server ([ADR-0004](docs/adr/0004-haxcms-is-the-oauth-authorization-server.md)). Over HTTP:

- URL sources must resolve to public addresses (SSRF guard, redirects re-checked, at most 4
  fetches at once, 120 s per fetch).
- Local-path sources are refused.
- `login` and `logout` are unavailable.
- Read-Only Mode still applies.
- Exports and converter files land in the caller's own folder (quota, expiry) and come back
  as a short-lived signed `download_url` served by this server, not as a server path. The
  link itself is the credential (no login needed to fetch it, 5 minutes by default): share
  it only with whoever should have the file.
- A non-loopback bind needs `PUBLIC_URL=https://...`: put TLS in front of the server.
- Repeatedly refused tokens from one address are throttled (`429`), and token checks have
  their own budget, so made-up tokens cannot use up the budget real callers' tools draw on.
- Unexpected errors reach callers without internal detail (hosts, paths, resolved IPs).

Browser sign-in works when the instance has its OAuth and MCP access plugins on (a HAXcms that
includes them). In MCP access, set the server URL to this server's address
(`https://mcp.example.org/mcp`); in OAuth, set the issuer to the instance's own address, and
either add the client there or let apps register themselves. The person signs in to HAXcms,
sees what the client asks for, and can take the approval back in Plugins, OAuth. A token
issued this way works only for this server, reads by default, and changes things only when the
instance allows it and the person approved it. A script can use a token made on the same screen.

Without those plugins, only clients that can send a static header (`claude mcp add --transport
http --header "Authorization: Bearer <jwt>" ...`) can connect, with a HAXcms token that expires
after 15 minutes and is not bound to this server.

### Claude Desktop

Add to `claude_desktop_config.json` (stdio; env carries the credentials):

```json
{
  "mcpServers": {
    "haxcms": {
      "command": "haxcms-mcp",
      "env": {
        "HAXCMS_MCP_BASE_URL": "http://localhost:3000",
        "HAXCMS_MCP_USERNAME": "admin",
        "HAXCMS_MCP_PASSWORD": "secret"
      }
    }
  }
}
```

If `haxcms-mcp` is not on the PATH Desktop sees, use the absolute path (`uv tool dir` shows where
tools live) or `"command": "uvx", "args": ["haxcms-mcp"]`.

### Other agents

Any MCP client that starts a stdio server takes the same command and environment. The usual
`mcpServers` entry (Cursor, VS Code, Windsurf, Cline and others use this shape):

```json
{
  "mcpServers": {
    "haxcms": {
      "command": "uvx",
      "args": ["haxcms-mcp"],
      "env": {
        "HAXCMS_MCP_BASE_URL": "http://localhost:3000",
        "HAXCMS_MCP_USERNAME": "admin",
        "HAXCMS_MCP_PASSWORD": "secret"
      }
    }
  }
}
```

[`server.json`](server.json) describes the server for MCP registries;
[`docs/registries.md`](docs/registries.md) says where it is listed and how a listing is made.

## Supported HAXcms

This server is a typed client of the HAXcms HTTP API (NodeJS and PHP) and is built against the OpenAPI
specs vendored in [`specs/`](specs) (identity in [`specs/VERSION`](specs/VERSION), currently
**26.8.1 @ `ad82de48`**, i.e. `haxtheweb/haxcms-nodejs` `main` rather than the npm-published
26.8.1, which predates the file API).

| HAXcms NodeJS | Status |
|---|---|
| `main` at or after the vendored commit (spec hash matches) | supported, tested nightly |
| npm `@haxtheweb/haxcms-nodejs@26.8.1` | partly works: file upload and image-writing document imports fail |
| anything else (older builds, newer builds with API changes) | best effort; you will get a warning |
| HAXcms PHP `master` (same API contract) | supported with known gaps, see below ([haxtheweb/issues#3139](https://github.com/haxtheweb/issues/issues/3139)) |

On startup the server fetches the instance's `GET /system/api/v1/openapi` and compares its hash
with the vendored spec. A difference is logged once as a warning (stderr) and reported by
`get_server_info` under `spec_compatibility` (`match`, `mismatch` or `unavailable`). It never
blocks startup and never disables a tool: most upstream spec edits are descriptions and examples.

### The instance decides whether MCP may operate it

HAXcms has its own MCP setting in its `config.json` (both backends):

```json
"mcp": { "enabled": false, "readOnly": true }
```

That is the stock setting: **MCP is off on every HAXcms until its operator turns it on**
(a HAXcms plugin will later make this an explicit opt-in that says what it enables). To let this
server operate an instance, set `"enabled": true` in that instance's `config.json`.

It publishes that setting on the open discovery route (`GET /system/api/v1` → `data.mcp`), and
this server obeys it:

- `enabled: false`: every tool and resource is refused with `MCP_DISABLED`. Only
  `get_server_info` still answers, so you can see why. This is the default.
- `readOnly: true`: Read-Only Mode is on, whatever `HAXCMS_MCP_READ_ONLY` says. Enabling MCP
  keeps it read-only, so to let an agent edit your sites, also set `"readOnly": false` in the
  instance's `config.json`.
- The local `HAXCMS_MCP_READ_ONLY=true` can still make this server stricter than the instance,
  never looser.

`get_server_info` reports what the instance allows under `instance_mcp_policy`. A HAXcms that
predates this setting publishes nothing; the local settings apply, with a warning. The policy
is re-read every minute, so a config change takes effect without restarting this server. While
the instance does not answer, the last policy it published stays in force.

Every request also carries `X-HAX-Actor: agent`, so HAXcms records the agent as the author of
the commits it makes.

### HAXcms PHP

[HAXcms PHP](https://github.com/haxtheweb/haxcms-php) implements the same OpenAPI contract and
stable error codes (`data.code`), so the same tools work against it. The compatibility hash is
taken over the parsed spec, so PHP's JSON rendering (with its own `info.version` and `servers`)
compares equal to the vendored YAML. Errors are mapped by `data.code` first and the English
message second, because PHP words some errors differently (a failed login is a generic
`Access denied`, still reported as `AUTH_FAILED`).

Known differences (upstream parity gaps, not MCP behavior; the PHP test leg skips these):

- PHP builds before [haxtheweb/haxcms-php#704](https://github.com/haxtheweb/haxcms-php/pull/704)
  answer HTTP 500 to every page create (`HAXCMSSite::itemFromParams` metadata bug); use
  `master` or a release that includes it
- no login rate limiting (repeated wrong passwords never answer 429)
- converters and document imports produce different HTML/Markdown (heading style,
  pretty-printing, PDF/PPTX/DOCX structure), and file records carry no `uuid`

To run the live suites against PHP locally (needs only the `php` 8.3 binary with gd, curl,
mbstring, dom and zip; no Apache or Docker):

```bash
HAXCMS_MCP_TEST_BACKEND=php HAXCMS_MCP_TEST_HAXCMS_PHP_DIR=/path/to/haxcms-php \
  uv run pytest -m "integration or functional"
```

### Keeping up with HAXcms

A nightly workflow ([`upstream-drift.yml`](.github/workflows/upstream-drift.yml)) fails when the
vendored specs differ from `haxcms-nodejs` `main`, or when the live suites fail against a fresh
`haxcms-nodejs` `main` or a fresh `haxcms-php` `master` (separate jobs, so one backend failing
does not hide the other). When the specs drift, the same workflow re-syncs them and opens (or
refreshes) one pull request from the `auto/sync-vendored-specs` branch
([`scripts/open_spec_sync_pr.sh`](scripts/open_spec_sync_pr.sh)), with CI and CodeQL dispatched on
it; a maintainer reviews and merges. If a plain regenerate breaks the client (mypy or unit tests
fail), the pull request opens as a draft. To reconcile spec drift by hand:

```bash
uv run python scripts/sync_specs.py --from ../haxcms-nodejs   # specs/, VERSION, generated spec_info.py
uv run python scripts/gen_routes.py                           # client routes (ADR-0005)
uv run python scripts/gen_tools.py                            # converters
uv run python scripts/gen_tool_docs.py                        # docs/tools.md
uv run python scripts/sync_specs.py --check --from ../haxcms-nodejs   # what the nightly runs
```

## Security notes

- **Credentials live in the environment only** — never in tool arguments or results.
  Access tokens are held in memory only, and no token or password ever reaches a log line
  (all logging goes to stderr).
- **The instance's own MCP policy wins** (`config.mcp` in HAXcms): MCP turned off there
  refuses everything; read-only there forces Read-Only Mode here. This holds in `NO_AUTH`
  mode too: the policy comes from the open discovery route, so no credentials are needed to
  read it and disabling JWT checks on the instance does not bypass it.
- **Content is filtered before it is sent** (defence in depth; HAXcms's own save-time
  sanitiser remains the authority): link and media-source arguments accept `http(s)`,
  `mailto`, `tel` and site-relative paths only (`javascript:`, `data:`, `vbscript:` are refused
  as `INVALID_ARGUMENT`); raw HTML passed to `set_page_content`, `replace_block` and
  `add_block` has `<script>`, `<base>` and `<meta http-equiv>` elements, `on*=` handlers and
  `srcdoc` removed, and URL attributes with a refused scheme dropped (`formaction`,
  `xlink:href`, `<object data>` and `srcset` included); and content arguments are capped at
  `MAX_HTML_BYTES`.
- **Content read back from a site is data, not instructions.** `get_page_content`,
  `search_site` and the page resource flag or delimit the page HTML they return, the
  `hax_author` prompt says so, and the Block Catalog takes only attribute/slot schemas from
  the instance: a block's description, agent notes and example always come from the
  bundled catalog in this repository.
- **Tool annotations are conservative**: `idempotentHint` is false for every write unless
  the tool opts in because repeating it converges (settings, renames, attribute updates);
  transforms that overwrite a stored file are destructive. `DENY_TOOLS` removes tools an
  operator never wants an agent to see.
- **Read-Only Mode** (`HAXCMS_MCP_READ_ONLY=true`) rejects every tool that is not annotated
  read-only, at the middleware level — a hard guarantee, not a convention. Converters that write a
  file (`convert_html_to_docx`, `convert_html_to_pdf`, `convert_docx_to_pdf`) count as writes.
- **Outbound Budget** rate-limits all traffic to the HAXcms instance (token bucket, default
  4 rps / burst 8) so a runaway agent cannot hammer the server; excess calls wait, then fail
  as `RATE_LIMITED`.
- **Local file reads are off by default** and, once enabled, confined to `INPUT_ROOTS`; hidden
  files and key/credential files are never read. URL sources always go through the guarded
  fetch (streamed size cap, total deadline, redirects re-checked); over stdio LAN and
  loopback addresses are reachable, link-local and cloud-metadata addresses never are.
  Exports and conversions are written under
  `OUTPUT_DIR` on the machine running the MCP server, and tools return `{path, bytes, mimetype}`
  records — file bytes never travel through the model context.

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| `[AUTH_REQUIRED]` / `[AUTH_FAILED]`, upstream 403 | Missing or expired session. Call `login`, or set `USERNAME`/`PASSWORD` for auto-login; check the account works in the HAX dashboard. On an instance started with `HAXCMS_DISABLE_JWT_CHECKS`, set `NO_AUTH=true` instead. |
| `[RATE_LIMITED]`, upstream 429 | The Outbound Budget (or HAXcms itself) throttled the call. Retries are automatic up to `RETRY_MAX`; raise `RATE_LIMIT_RPS`/`RATE_LIMIT_BURST` or `RATE_LIMIT_MAX_WAIT_S` if the agent legitimately needs more throughput. |
| `[UNSUPPORTED] ... No Chrome/Chromium executable found` | PDF exports (`export_site(format="pdf")`, `html_to_pdf`, ...) need Chrome **on the HAXcms server** (puppeteer-core). Install Chrome there or set `PUPPETEER_EXECUTABLE_PATH`; otherwise export as `html`, `docx` or `epub`, which need no Chrome. |
| `[ANCHOR_NOT_FOUND]` / `[ANCHOR_AMBIGUOUS]` | The anchor text does not (uniquely) match a block. Read `get_page_blocks` first and copy the anchor from the actual block text; disambiguate with `occurrence`. |
| `[INVALID_ARGUMENT]` on `create_site` | Site names are machine names: lowercase letters, digits, `-` and `_` only, no spaces. The call is rejected before anything is written; the hint restates the rules. |
| Server exits immediately with a configuration error | `BASE_URL` must be set and start with `http://` or `https://`. |

Errors always arrive as `[CODE] message. hint` — the hint names the next tool call or setting
in most cases.

## Development

```bash
git clone https://github.com/haxtheweb/haxcms-mcp && cd haxcms-mcp
uv sync

uv run pytest -m unit                              # fast, no Node required
uv run pytest -m "integration or functional"       # spawns a real HAXcms (needs Node + npm)
uv run pytest -m regression                        # snapshots + golden outputs
uv run pytest -m e2e                               # full tutorial over a stdio subprocess
uv run ruff check . && uv run ruff format --check . && uv run mypy src

uv run python scripts/gen_tools.py --check         # converter drift (ADR-0002)
uv run python scripts/gen_routes.py --check        # client route drift (ADR-0005)
uv run python scripts/gen_tool_docs.py             # regenerate docs/tools.md
uv run pytest --snapshot-update                    # update regression snapshots deliberately
```

### Which HAXcms the tests run against

The live suites (`integration`, `functional`, `e2e`) boot a real HAXcms and target current
**`haxtheweb/haxcms-nodejs` `main`**, not the npm-published release. The MCP relies on the
`files.json` datastore, the image file operations and the page-break rejection, none of which
`@haxtheweb/haxcms-nodejs@26.8.1` on npm has, so against that package 7 file-upload and
document-import tests fail.

```bash
git clone https://github.com/haxtheweb/haxcms-nodejs ../haxcms-nodejs
export HAXCMS_MCP_TEST_HAXCMS_DIR=$PWD/../haxcms-nodejs   # explicit; never picked up implicitly
uv run pytest -m "integration or functional"
```

The target is never picked for you. With the variable unset, a run that includes live tests
stops before it starts and says how to set one; `-m unit` runs need no target. To test a
published release on purpose, name it instead:

```bash
export HAXCMS_MCP_TEST_HAXCMS_VERSION=26.12.2   # installs @haxtheweb/haxcms-nodejs@26.12.2 from npm
```

Every run's header says which HAXcms it is testing (`haxcms target: ...`, with the checkout's
branch and commit). CI sets the variable to a fresh `main` checkout; the ref lives in
`HAXCMS_NODEJS_REF` at the top of `.github/workflows/ci.yml`.

The generated tool reference in [`docs/tools.md`](docs/tools.md) and the generated converters in
`src/haxcms_mcp/generated/converters.py` are checked for drift in CI.

## Get Help / Issues / Support

- Discord - https://discord.gg/aCGxmRHEJP
- Unified issue queue (pick **haxcms-mcp** as the project) - https://github.com/haxtheweb/issues/issues
- In any HAX space, open Merlin and type "Issue" to jump-start a report
- Security vulnerabilities: report privately, see [`SECURITY.md`](SECURITY.md)
- More ways to get help: [`SUPPORT.md`](SUPPORT.md)

## Contributing

Contributions are welcome at any hour. New to HAX? Start with the
[ecosystem onboarding guide](https://github.com/haxtheweb/issues/blob/master/CONTRIBUTING.md), then read
[`CONTRIBUTING.md`](CONTRIBUTING.md) for this repo's checks and pull request flow. All participation is
covered by the [Code of Conduct](CODE_OF_CONDUCT.md); first-time contributors sign the
[Contributor License Agreement](https://github.com/haxtheweb/cla/blob/main/CLA.md).

## More documentation

- [`docs/tools.md`](docs/tools.md) — every tool with annotations, parameters and defaults
- [`CONTEXT.md`](CONTEXT.md) — the domain model this server is built on
- [`PLAN.md`](PLAN.md) / [`PROGRESS.md`](PROGRESS.md) — the build plan and the session log
- ADRs: [0001 HTTP wrapper](docs/adr/0001-http-wrapper-over-running-haxcms.md),
  [0002 generated converters](docs/adr/0002-build-time-generated-converter-tools.md),
  [0003 text anchors](docs/adr/0003-text-anchor-block-addressing.md),
  [0004 OAuth via HAXcms](docs/adr/0004-haxcms-is-the-oauth-authorization-server.md) (proposed),
  [0005 generated routes](docs/adr/0005-generate-the-route-layer-not-the-client.md)
- [HAXcms NodeJS](https://github.com/haxtheweb/haxcms-nodejs) — the instance this operates
- [Model Context Protocol](https://modelcontextprotocol.io/) — the protocol it speaks
- [HAXTheWeb.org](https://haxtheweb.org/) — project home and documentation
- [YouTube](https://www.youtube.com/@haxtheweb) — watch and learn more about HAX
