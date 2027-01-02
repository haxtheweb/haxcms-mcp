# Changelog

All notable changes to this project are documented in this file. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to
[Conventional Commits](https://www.conventionalcommits.org/). This changelog was
hand-written from `git log` for the initial release (PLAN T9.6).

## [Unreleased]

### Added

- `create_site_from_platform` takes `include`, the kinds of content to bring over (for example
  only pages and quizzes), for an importer plugin that lets a person choose
  (https://github.com/haxtheweb/issues/issues/3585).
- Plugins can offer operations to agents: `list_plugin_operations` lists what the plugins that
  are on for a site let an agent do (operations marked `x-hax-mcp`), `read_plugin_operation`
  calls one that reads and `run_plugin_operation` one that writes (refused in Read-Only Mode).
  A plugin that is off offers nothing. Events are the first to use it
  (https://github.com/haxtheweb/issues/issues/3524).

### Fixed

- The instance's MCP policy stays in force while the instance does not answer: an outage no
  longer lifts `mcp.enabled: false` or `mcp.readOnly: true`.
- The failed sign-in limit counts only requests that carried a refused bearer token, and
  `AUTH_FAILURES_PER_MINUTE` defaults to `0` with an `https` `PUBLIC_URL`, where a reverse proxy
  gives every caller the same address. Limit refused sign-ins at the proxy there.

### Changed

- Vendored HAXcms specs re-synced to haxcms-nodejs main (f6e76b7a4). Opened by the nightly upstream-drift job.
- Vendored HAXcms specs re-synced to haxcms-nodejs main (1b9b927d5). Opened by the nightly upstream-drift job.
- Vendored HAXcms specs re-synced to haxcms-nodejs main (88196f95c): client routes added: getSchedules, runSchedule.
- Vendored HAXcms specs re-synced to haxcms-nodejs main (d3af6484a): client routes added: getMailSettings, removeMailSettings, saveMailSettings, sessionMagicLinkRequest, testMailSettings, userEmail, userEmailRemove, userEmailSet, userEmailVerify. Opened by the nightly upstream-drift job.
- Vendored HAXcms specs re-synced to haxcms-nodejs main (0d7c4f336): client routes added: addRedirect, deleteRedirects, listRedirects, sessionAssurance, sessionReauthenticate, sessionReauthenticateOptions, userPasskeysAdd, userPasskeysList, userPasskeysOptions, userPasskeysRemove, userPasskeysRename, userPassword; client routes removed: getDisplayResultsAlias, getViewById, getViewResults, listDisplaysAlias, listViews. Opened by the nightly upstream-drift job.
- Vendored HAXcms specs re-synced to haxcms-nodejs main (62ba678fb). Opened by the nightly upstream-drift job.
- Vendored HAXcms specs re-synced to haxcms-nodejs main (9daba6a10): client routes added: getSitePluginPackageFile. Opened by the nightly upstream-drift job.
- Vendored HAXcms specs re-synced to haxcms-nodejs main (603cbaa6c). Opened by the nightly upstream-drift job.
- Vendored HAXcms specs re-synced to haxcms-nodejs main (b29bf2ab0).
- Vendored HAXcms specs re-synced to haxcms-nodejs main (3d38ce7ed). Opened by the nightly upstream-drift job.
- Vendored HAXcms specs re-synced to haxcms-nodejs main (9e0ba3870). Opened by the nightly upstream-drift job.

## [26.12.2] - 2026-12-23

### Changed

- The 37 typed `add_<block>` tools are opt-in (`HAXCMS_MCP_TYPED_BLOCK_TOOLS=true`):
  `tools/list` drops from 129 tools to 111 including the new ones. The prompts use `add_block`.
- MCP 2026-07-28: list results carry a one-hour `ttlMs` (site resource reads stay `0`), and
  `subscriptions/listen` is off, so `listChanged` / `resources.subscribe` are no longer
  advertised: nothing ever changed or notified.
- `delete_page` describes the trash (children move up one level; 30 days to restore) and
  returns `trash_id`; `archive_site` points at `restore_archived_site`.
- Specs re-synced from haxcms-nodejs main (`/x/api/v1/publishing`, `haxiamListUserAccess`;
  `build.plugins` on site creation; plugin `enableScopes` and `offered`).
- Specs re-synced from haxcms-nodejs main (changing a site's address, `settingsEditable`, plugin
  pages).
- Dependencies: fastmcp 4.2.10, opentelemetry-api 1.46.2, authlib 1.9.12, pyyaml 6.0.5.
- `get_theme_settings` on a theme with no settings form returns an empty form instead of
  NOT_FOUND, following HAXcms (haxtheweb/issues#3542 E6); an unknown theme is still NOT_FOUND.

### Fixed

- The protected-resource metadata names the authorization server exactly as HAXcms publishes its
  issuer (no slash added to a bare origin), so clients that compare the two can sign in.

### Added

- `create_site_from_skeleton` takes `plugins`: which of the plugins a Kit names to turn on
  (`[]` for none, all of them when left out). The result says which are on, and why any aren't
  (haxtheweb/issues#3521).
- Site upkeep tools (haxtheweb/issues#3553): `list_trash`, `restore_deleted_page`,
  `purge_deleted_page`, `empty_trash`; `list_archived_sites`, `restore_archived_site`;
  `list_jobs`, `get_job`, `cancel_job`; `list_plugins`, `enable_plugin`, `disable_plugin`,
  `get_plugin_settings`, `save_plugin_settings` (secret fields are refused: secrets never pass
  through an agent); `check_links`, `get_site_lineage`, `compare_page_revisions`,
  `replace_text_in_site` (preview first, never touches locked pages) and `find_block_usage`.
- `import_document` and `create_site_from_document` take Markdown (`.md`, `.markdown`, `.txt`)
  and OpenDocument (`.odt`, `.odp`) files.
- Server `instructions`, `websiteUrl` and icons; argument completion for the resource
  templates (`{site}`, `{id_or_slug}`, `{tag}`).
- Real `outputSchema`s for the tools that return one record (pages, sites, settings, files,
  exports, imports, blocks, templates, regions and every new tool). FastMCP clients now get a
  typed object in `.data`; the JSON in `structuredContent` is unchanged.

- `update_author_info` takes `attribution` (opt in to credit when the site is remixed;
  haxtheweb/issues#2743) and `get_site_settings` reports it. HAXcms keeps it on while the site
  holds a lineage. Specs re-synced from haxcms-nodejs main (`setAttribution`, listSites
  `status.remixedFrom`).
- Every HAXcms call sends `X-HAX-Client: haxcms-mcp/<version>` beside `X-HAX-Actor`, so HAXcms
  traces name haxcms-mcp as the client a transaction came from (haxcms-plugins spec/06, Traces,
  "Where it came from"; haxtheweb/issues#3486). HAXcms records it only on traces; it changes
  nothing a call may do.
- Theme settings tools (haxtheweb/issues#3467): `get_theme_settings` (read-only: the theme's
  settings form and the values in effect, the Site's own theme by default) and
  `save_theme_settings` (only the settings to change; null or "" puts one back to its default),
  through `/x/api/v1/themes/{themeName}/settings`. HAXcms checks each value against the theme's
  form; a setting it doesn't have or a value it refuses is INVALID_ARGUMENT. Specs re-synced
  from haxcms-nodejs main.
- Saved Template tools (haxtheweb/issues#3052): `list_templates` and `get_template` (read-only),
  `save_template` (a group of blocks from `html`, or a whole `page` minus its page details),
  `rename_template` and `delete_template`, through the `template` entity routes. `scope` is
  `site` (this Site's `_config`, the default) or `user` (My templates); a host without a per-user
  folder (HAXiam) refuses `user`, and `list_templates` then lists `site` only.
- Region record tools (haxtheweb/issues#3408): `list_regions` and `get_region` (read-only),
  `save_region` (add, or replace with `region_id`; `visibility` everywhere / page /
  pageAndChildren) and `delete_region`, through the `region` entity routes.
- `list_importers` (read-only): the platforms `create_site_from_platform` takes, plus the importer
  plugins a HAXcms instance offers to MCP (`GET plugins/contributions?surface=mcp`), each with what
  it asks for (`input`) and the file types it takes (`uploads`). On a backend without the plugin
  platform it reports `plugin_platform: false` and lists only the built-in platforms.
- `create_site_from_platform` runs importer plugins: `platform` takes a plugin id from
  `list_importers` (`importer-hugo`, or just `hugo`), and a new `source` argument uploads a file
  (path, URL or `base64:<name>:<payload>`) for importers that take uploads, such as a Hugo `.zip`
  or a Common Cartridge `.imscc`. Each plugin is held to the inputs and file types it lists;
  `url` is now optional, with exactly one of `url` or `source` required.

### Changed

- Vendored HAXcms specs re-synced to haxcms-nodejs main (af87d7c2d): client routes added: getPerformanceSettings, getPerformanceSettingsPost, savePerformanceSettingsPatch. Opened by the nightly upstream-drift job.
- The nightly upstream-drift workflow now opens (or refreshes) one pull request from
  `auto/sync-vendored-specs` when the vendored specs drift from haxcms-nodejs main
  (`scripts/open_spec_sync_pr.sh`): re-synced specs, regenerated client, a CHANGELOG line, a
  Verified commit, and CI + CodeQL dispatched on the branch. It opens as a draft when a plain
  regenerate breaks mypy or the unit tests. CI and CodeQL gained `workflow_dispatch` for this.
- Vendored HAXcms specs re-synced to haxcms-nodejs main (641503937): the plugin element registry
  routes `getSystemPluginElements` and `getSitePluginElements` (client routes generated; no tools
  yet), listThemes' `acceptsDesignSystems`, the plugin bundle's `merlin` and `admin` lists, and the
  `system-optional` plugin tier. This clears the live spec compatibility check that failed on main.
- Vendored HAXcms specs re-synced to haxcms-nodejs main (37b74bf44): the template routes
  `useTemplate` and `carryTemplateFiles` (client routes generated; no tools yet) and the remixed
  badge's spec text (haxtheweb/issues#2743). This clears the live spec compatibility check that
  failed on main.
- `elmsln` is no longer a core platform: HAXcms moved ELMS:LN import into the `importer-elmsln` plugin
  (haxtheweb/issues#3364). `create_site_from_platform` with `elmsln` reaches that plugin when it is
  enabled, and still sends `elmsln` to an older HAXcms that converts it itself; `list_importers` no
  longer lists it among the built-in platforms.

- `set_theme_regions` now fails UNSUPPORTED: HAXcms retired page-list regions and ignores them
  on the appearance save, so the tool would have reported a change that never happened. Use
  `save_region`.
- Vendored HAXcms specs re-synced from haxcms-nodejs `main` (91aec6a62): the retired
  `/x/api/v1/regions` routes are gone, and templates carry `templateType`.
- The release workflow publishes `server.json` to the official MCP Registry after PyPI, with
  GitHub OIDC and no stored token. A `registry-only` mode republishes the entry for a version
  already on PyPI.
- README install commands use the PyPI package (`uvx haxcms-mcp`); installing from git stays
  the way to get the latest `main`.
- Vendored HAXcms specs synced from haxcms-nodejs `main` (948a6466), which now carries the plugin
  platform routes (`plugins/contributions` and the rest).
- Vendored HAXcms specs re-synced from haxcms-nodejs `main` (7c8048fd): the entity record routes
  (`x/api/v1/entities/{type}` list and create, `{type}/{key}` get, save and delete, used by regions
  and templates) and the plugin listing's `settingsForm` and `admin` fields. The server no longer
  reports a spec mismatch against current HAXcms. No tools change.

### Fixed

- `haxcms-mcp --version`, `server_info` and the MCP handshake report the installed package
  version. They said 0.1.0 (a placeholder) and, in the handshake, FastMCP's own 4.2.7.
- `server.json` (the MCP registry entry) carries 26.12.0; the 26.12.0 release bumped `pyproject.toml` but left it at 26.11.0.

## [26.12.0] - 2026-12-04

### Added

- `create_site_from_skeleton` takes `choices`: answers to the questions a skeleton asks when it is offered as a Kit (text, select, boolean, pages, theme), keyed by choice id. HAXcms fills them into the skeleton and refuses a wrong or missing required answer with INVALID_ARGUMENT before anything is written. `get_skeleton` returns the skeleton's `choices` (https://github.com/haxtheweb/issues/issues/3434).

### Changed

- Vendored HAXcms specs synced from haxcms-nodejs `main` (127a9f44): `build.choices` on site creation and skeleton `choices` listings, the single-field `updateSiteDetails` site route, and the `subfolder` field on file uploads.

## [26.11.0] - 2026-11-25

### Security

- **Behavior change:** a `.env` file in the working directory is no longer read. A stdio
  server starts in whatever folder the agent has open, so that folder could set anything the
  operator left unset (`INPUT_ROOTS`, `URL_SOURCES_PROXY`, `BASE_URL`, ...). Name the file
  with `HAXCMS_MCP_ENV_FILE` to keep using one; environment variables still win over it.
- The page resource's `BEGIN/END PAGE CONTENT` markers can no longer be closed from inside
  the page: marker look-alikes in the content are rewritten before it is wrapped.
- `.` and `..` are refused (`INVALID_ARGUMENT`) as a page id or slug, file uuid, skeleton
  name or any other route parameter; the HTTP client used to collapse them, sending the call
  to a different route. The `haxcms://sites/{site}...` resources validate the site name the
  way tools do.
- The filename taken from a URL source is decoded before its last path segment is taken, so
  an encoded slash cannot put a path into an upload's filename.
- The outbound HTML filter also removes `<base>` and `<meta http-equiv>` elements and
  `srcdoc`, and drops `formaction`, `xlink:href`, `<object data>` and `srcset` values with a
  refused scheme.
- `HAXCMS_MCP_PASSWORD` is held as a secret: it no longer appears in the settings' `repr`.
- On the authenticated HTTP transport, `get_server_info` omits `base_url`, and an unexpected
  failure of the spec check reports only the error type.
- Control characters in log messages are written as `\xNN`, so caller-supplied text (a
  username, a tool name) cannot forge a log line.

### CI

- The live suites run against haxcms-nodejs on Node.js 22, 24 and 26 and against haxcms-php on PHP
  8.3, 8.4, 8.5 and 8.6 (8.6 report-only until its GA), the versions those backends support; unit,
  lint and mypy also run on Python 3.14.
- A CycloneDX SBOM of the runtime dependencies (from `uv.lock`) is built on dependency changes and
  attached to each release; OSSF Scorecard runs weekly and on pushes to `main`.

### Fixed

- Vendored HAXcms specs re-synced to haxcms-nodejs `main` (eb6c198db: new import-md/odt/odp and
  odt/odp-to-html actions, optional site `title`, imported page `created`/`updated`), so the
  server no longer reports a spec mismatch against current HAXcms. An upload with a disallowed
  extension now comes back as `INVALID_ARGUMENT` (HAXcms answers 400, not 500), and
  `convert_pptx_to_html` returns one `<h1>` per slide with no `data-slide-number` wrapper.
- `whoami` no longer forwards the HAXcms session body verbatim: that body echoes the bearer
  token (`jwt`), so the tool put a live credential into the model context. `session` is now
  `{authenticated, user}` only.
- The instance's MCP policy (`config.mcp`) is enforced in `NO_AUTH` mode too. The policy is
  published on the open discovery route and needs no credentials, so an instance running with
  `HAXCMS_DISABLE_JWT_CHECKS` no longer lets the server bypass `mcp.enabled: false` or
  `mcp.readOnly: true`.

### Added

- A manual **Release to PyPI** workflow (`.github/workflows/release.yml`) publishes the package
  with PyPI trusted publishing once a maintainer sets up the publisher; see
  `docs/registries.md`. Nothing runs it automatically.
- `server.json` describes the server for MCP registries, and `docs/registries.md` lists the
  steps to publish a listing. The install commands in the README now carry the repository URL
  instead of a placeholder, and there is a copy-paste `mcpServers` entry for other agents.
- The package declares its license (`Apache-2.0`) in its metadata, so installers and license
  scanners no longer report it as unknown.
- CI checks dependency licenses (`scripts/check_licenses.py`) and known advisories
  (`pip-audit`), and runs CodeQL on the Python source and the workflows.

### Changed

- Minimum versions for three packages FastMCP pulls in (`authlib`, `joserfc`, `dnspython`), so
  an install resolves to releases with no known advisory.
- Vendored specs re-synced from haxcms-nodejs `main` (5efebfc8; identical to haxcms-php): adds
  the magic-link session routes and `replaceFileContent`, and `listEntityDescriptors` now
  declares the site-token auth it enforces. No tool behavior changes.
- `scripts/gen_tools.py` takes the spec version in the generated header from `specs/VERSION`
  instead of a hard-coded `26.8.1`, so a release that re-syncs the specs labels it correctly.
- The nightly upstream-drift workflow also runs the live suites against a fresh HAXcms PHP
  `master`, as its own job (`workflow_dispatch` takes `haxcms_php_ref`).
- Token refresh uses `POST /session/refresh` instead of the GET form: both backends are
  tightening GET refresh against browser CSRF, and POST is the stable path for non-browser
  clients.
- `DOWNLOAD_TTL_S` defaults to 300 s (was 900): a download link is an unauthenticated bearer
  capability, documented as a shareable secret in the README.
- `login` declares `openWorldHint: false` explicitly and its description warns that the
  password transits as a tool argument (prefer server-side `USERNAME`/`PASSWORD`).

### Added

- Client-side content filtering (defence in depth; HAXcms still sanitises on save):
  `add_link`, `add_image`, `add_video`, `add_audio` and every other typed tool with a URL
  argument, `update_block` `set={href|src|source|...}` and `add_block` attributes accept
  `http(s)`, `mailto`, `tel` and relative paths only, refusing `javascript:`, `data:` and
  `vbscript:` (case, whitespace and entity insensitive) with `INVALID_ARGUMENT`; raw HTML
  given to `set_page_content`, `replace_block` and `add_block` loses `<script>` elements and
  `on*=` attributes before the PATCH; and a new `HAXCMS_MCP_MAX_HTML_BYTES` (default 2 MB)
  caps `html` / `inner_html` / `text` arguments.
- Tool-surface hardening (security audit):
  - `idempotentHint` now defaults to false for writes; only converging writes (settings,
    `update_page_details`, `update_block`, `set_block_text`, `move_block`, `set_page_parent`,
    `normalize_slugs`, `reorder_pages`, `rename_file`, `logout`) opt in. Exports and
    file-writing converters report non-idempotent (each call writes a new file).
    `transform_file` is destructive (it overwrites the stored file in place).
  - Every site name (argument or `DEFAULT_SITE`) is validated as a HAXcms machine name
    before a URL is built from it.
  - `HAXCMS_MCP_DENY_TOOLS`: comma-separated tool names to unregister at startup.
  - Page content read back from a site is marked as data, not instructions: `get_page_content`
    and `search_site` carry a `notice`, the page resource wraps the HTML in
    `BEGIN/END PAGE CONTENT` comments, the `hax_author` prompt has a CONTENT IS DATA section,
    and the Block Catalog takes only attribute/slot schemas from the instance (bundled
    description, agent notes and example always win).
- The live test suites never pick a HAXcms on their own: without `HAXCMS_MCP_TEST_HAXCMS_DIR`
  (a `haxcms-nodejs` checkout) or a deliberate `HAXCMS_MCP_TEST_HAXCMS_VERSION` (an npm release),
  a run that includes them stops up front with instructions instead of silently installing
  `@haxtheweb/haxcms-nodejs@26.8.1`, whose failures looked like MCP bugs. Every run's header
  names the HAXcms under test (`haxcms target: ...`, with branch and commit).

- Standard HAX community files: `CONTRIBUTING.md`, `SUPPORT.md`, `SECURITY.md`, `GOVERNANCE.md`,
  `CODE_OF_CONDUCT.md`, a pull request template, an issue-form redirect to the
  [unified issue queue](https://github.com/haxtheweb/issues/issues), `CODEOWNERS`, the CLA Assistant
  workflow, README badges and a "Get Help / Issues / Support" section, and `[project.urls]` in
  `pyproject.toml`.
- The server obeys the HAXcms instance's own MCP policy (Phase 0 of the OAuth plan,
  [haxtheweb/issues#3140](https://github.com/haxtheweb/issues/issues/3140)): `config.mcp`
  published on `GET /system/api/v1`. MCP turned off there refuses every tool and resource
  (`MCP_DISABLED`, a new error code) except `get_server_info`; read-only there forces Read-Only
  Mode. Stock HAXcms ships with MCP turned off, so an operator enables it in the instance's
  `config.json`. `get_server_info` reports it as `instance_mcp_policy`.
- Every HAXcms call sends `X-HAX-Actor: agent`, so changes made through the MCP server are
  recorded as agent changes (`[A:<operationId>:<txn>] ...`) in the site's git history and
  revision panel (haxtheweb/issues#3191). Informational only; it changes no permissions.
- Security follow-ups:
  - Site zips and exports are streamed from HAXcms under `DOWNLOAD_MAX_MB` (decoded size, so
    compressed bombs are caught) instead of being read whole into memory; a `_published`
    link from HAXcms is only followed on the instance's own `/_published/` mount.
  - Per-caller HTTP mode: every user has their own outbound budget, and
    `RATE_LIMIT_TOTAL_RPS` caps all users together.
  - `URL_SOURCES_PROXY`: an explicit egress proxy for URL sources (for networks where the
    server only reaches the internet through a proxy).
  - The last hand-built API paths (login, refresh, logout, connection-settings, the spec
    check, token verification) use the generated routes too (ADR-0005).

- Security hardening from the October 2026 audit (local sources):
  - `INPUT_ROOTS` defaults to none: local-path sources are off until the operator names a
    folder (the working directory used to be the default, and it holds the server's `.env`).
  - Hidden files/folders and key/credential files are refused even inside a root.
  - Every URL source uses the guarded streaming fetch; with private addresses allowed (stdio)
    link-local and cloud-metadata addresses are still refused.
- Security hardening from the October 2026 audit (HTTP transport):
  - Host/Origin validation on every HTTP request (DNS-rebinding protection; `421`/`403`),
    with `HTTP_ALLOWED_HOSTS` / `HTTP_ALLOWED_ORIGINS` for extra names.
  - Per-caller mode: token verification uses its own outbound budget and caches refusals;
    `AUTH_FAILURES_PER_MINUTE` throttles addresses that keep presenting refused tokens; a
    non-loopback bind requires an `https://` `PUBLIC_URL`; error details are masked.
  - Per-caller results go to per-user folders with a quota and expiry, and are returned as
    signed, short-lived `download_url`s (`GET /downloads/<token>`) instead of server paths.
  - URL fetches: total deadline and a concurrency cap; refusals no longer reveal resolved
    addresses; connection errors no longer name the internal HAXcms host.
- Security hardening from the October 2026 audit (annotations, shared state, CI):
  - Tool annotations: the three converters that write a file (`convert_html_to_docx`,
    `convert_html_to_pdf`, `convert_docx_to_pdf`) are no longer read-only, so Read-Only Mode
    refuses them; every tool that takes a `source` (which may be a URL) is open-world;
    settings writers and other tools that overwrite existing values are destructive.
  - The block-catalog cache is scoped per caller, bounded, and remembers failures for 30 s
    instead of 10 minutes; the site-lock table is bounded.
  - CI: least-privilege `permissions: contents: read`, actions pinned to commit SHAs,
    `persist-credentials: false`, and Dependabot for actions and the uv lock.

- Generated route layer ([haxtheweb/issues#3137](https://github.com/haxtheweb/issues/issues/3137)
  stretch, ADR-0005): `scripts/gen_routes.py` writes one builder per spec operation
  (`generated/system_routes.py`, `generated/site_routes.py`). `system_api.py` and
  `site_api.py` take method, path and required auth from them through `client.call()`. CI
  checks drift, and the nightly workflow regenerates from `haxcms-nodejs` `main` and
  type-checks the client.
- Per-caller auth for the HTTP transport ([haxtheweb/issues#3140](https://github.com/haxtheweb/issues/issues/3140),
  ADR-0004, proposed):
  - `HAXCMS_MCP_HTTP_AUTH=haxcms` requires each caller's own HAXcms access token. Tokens are
    verified against HAXcms, and each caller gets an isolated session.
  - OAuth protected-resource metadata names HAXcms as the authorization server.
  - `login`/`logout` answer `UNSUPPORTED` in this mode.
- The HTTP transport refuses to bind beyond loopback without auth (fail closed).
- SSRF guard for URL sources over HTTP: public addresses only, DNS pinning, redirects
  re-validated, streamed size cap. Local-path sources are refused over HTTP. Both have
  operator overrides.
- HAXcms PHP support ([haxtheweb/issues#3139](https://github.com/haxtheweb/issues/issues/3139)):
  the live suites run against a PHP checkout with `HAXCMS_MCP_TEST_BACKEND=php` (PHP built-in
  server plus a router standing in for `.htaccess`, installed through the real `install.php`),
  and CI runs them against haxcms-php `master`. Known upstream parity gaps are listed in the README.
- Errors are mapped by the stable `data.code` first (`AUTH_INVALID_CREDENTIALS`,
  `AUTH_RATE_LIMITED`); a 401 on `session/login` is always `AUTH_FAILED`.
- The spec compatibility hash is computed over the parsed document (minus `info.version` and
  `servers`), so PHP's JSON rendering of the spec matches the vendored YAML.
- Nightly `upstream-drift` workflow: vendored specs vs `haxcms-nodejs` `main`, plus the live
  suites against a fresh `main` checkout ([haxtheweb/issues#3137](https://github.com/haxtheweb/issues/issues/3137)).
- `scripts/sync_specs.py --check --from <checkout>` prints a unified diff and exits 1 on drift;
  syncing also generates `src/haxcms_mcp/generated/spec_info.py` (spec hashes).
- Startup compatibility check: the instance's `GET system/api/v1/openapi` is hashed and compared
  with the vendored spec; a mismatch is logged once and reported by `get_server_info` as
  `spec_compatibility`. README documents the supported HAXcms range.
- `create_site_from_platform` accepts the `quarto` platform.

### Changed

- `no_retry` calls (probes, login, refresh, logout) no longer back off and retry on transport
  errors either; a retried refresh would replay a spent cookie.
- The spec compatibility hash ignores descriptions and summaries, so two backends whose prose
  differs (PHP and NodeJS today) still compare as the same contract.

- Dependencies: fastmcp 4.1.2; floors for opentelemetry-api 1.45.1 (CVE-2026-114603) and
  certifi 2026.10.19 (PYSEC-2026-4320); dev-only pillow 13.

- Vendored specs refreshed to HAXcms NodeJS `main` @ `ad82de48` (new `languages` routes, `idMap` on
  save responses, md site export, auth notes on exports).
- The Drupal importer id is `drupal` (HAXcms renamed it from `drupal-book`); the old name is still
  accepted and mapped.

## [0.1.0] - 2026-10-01

Initial release. An MCP server for a self-hosted HAXcms instance (NodeJS 26.8.1), built
with FastMCP: **117 tools** (33 read-only, 8 destructive), **6 `haxcms://` resources**
and **4 prompts** over the stdio and streamable-HTTP transports, wrapping a running
instance through a typed async HTTP client (ADR-0001 — the server never touches the
database or filesystem of the instance directly).

### Added

- **Core** (`feat(core)`, `feat(ratelimit)`) — pydantic-settings configuration with
  env-only credentials; error taxonomy formatted as `[CODE] message. hint`; structured
  logging that never records tokens or passwords; read-only, error and logging
  middleware; outbound token-bucket budget (4 requests/s, burst 8) with `RETRY_MAX`
  handling; retry policy for 429 and transient failures; response-envelope unwrapping
  and error mapping; `HaxcmsClient` request pipeline with per-call timeouts; FastMCP
  server assembly and CLI (`--transport`, `--host`, `--port`, `--path`, `--version`);
  graceful shutdown closing the httpx client via the server lifespan.
- **Auth** (`feat(auth)`) — login, token refresh and site/user token acquisition;
  `login`, `logout`, `whoami` (with session age and budget stats) and
  `get_server_info` tools.
- **Sites** (`feat(sites)`) — create (blank, from skeleton, from document, from
  platform), clone, archive, list, get; theme listing and switching; site, theme and
  skeleton models with endpoint helpers.
- **Pages** (`feat(pages)`, `feat(outline)`) — outline tree with reorder, move and
  reparent; page create (single and bulk from manifests), details update (including
  the publish toggle), delete; revision list, read and restore; search; tags.
- **Content & Blocks** (`feat(content)`, `feat(blocks)`, `feat(catalog)`,
  `feat(resources)`) — block parser/serializer with text anchors and `occurrence`
  disambiguation; generic `add_block`/`replace_block`/`update_block`/`remove_block`/
  `move_block` tools; typed tools for the core blocks (paragraph, heading, image,
  video, link, list, quote, place-holder and more); bundled core block catalog with
  live merge and validation; `haxcms://catalog/blocks` and
  `haxcms://catalog/blocks/{tag}` resources.
- **Files** (`feat(files)`) — uploads from local paths (confined to `INPUT_ROOTS`),
  URLs and base64; transform, rename and delete; `add_image_from_file` composite
  (upload + place + save in one call) populating `metadata.images`/`metadata.files`.
- **Settings** (`feat(settings)`) — site info, author, theme, regions, SEO, editor,
  block permissions, platform settings and git publishing tools.
- **Imports & converters** (`feat(imports)`, `feat(converters)`,
  `build(converters)`) — document and platform import composites; converter tools
  generated from the vendored HAXcms 26.8.1 OpenAPI specs (generator drift-checked in
  CI).
- **Exports** (`feat(exports)`) — site and page export to zip, markdown, skeleton,
  html and (with Chrome on the instance) pdf/docx/epub; site templates and reusable
  skeletons; Output Directory write rules returning `{path, bytes, mimetype}`
  records — never bytes over the wire.
- **Prompts** (`feat(prompts)`) — `hax_author` (persona, save discipline, anchor
  rules, accessibility duties) and three journey prompts: `build_page_from_brief`,
  `scaffold_course_from_outline`, `import_and_polish_document`.
- **Site resources** (`feat(resources)`) — `haxcms://sites`, `haxcms://sites/{site}`,
  `haxcms://sites/{site}/outline` and `haxcms://sites/{site}/pages/{slug}`.
- **Docs** (`docs`) — README with installation (`uv tool install` / `uvx`), the full
  configuration table, Claude Code and Claude Desktop setup, HTTP mode, security
  notes and troubleshooting; generated tool reference (`docs/tools.md`, CI-checked);
  PLAN/CONTEXT/PROGRESS workspace; three ADRs; vendored OpenAPI specs; fastmcp API
  notes.
- **Tests** (`test`) — 875 tests: unit (offline, respx-mocked), integration and
  functional suites against a spawned real HAXcms 26.8.1, regression snapshots (tool
  schemas, prompt texts, request payloads), the whole-registry read-only matrix, and
  an end-to-end replay of the tutorial ("A Designerly Engagement with the World")
  over real stdio and HTTP subprocess transports; harnesses for spawning HAXcms and
  MCP subprocesses on both platforms.
- **CI** (`ci`) — GitHub Actions: lint, strict mypy and unit tests with an 80%
  coverage gate on Python 3.12 + 3.13; integration/functional/regression against a
  live HAXcms on Node 22 with a cached runtime; e2e on pull requests; drift checks
  for generated converters and tool docs.

### Fixed

Fixes landed during development, before this first release:

- client timeout enforcement and aligned pytest event-loop scopes (`be9e841`)
- `create_page` appends after its new siblings (`30750b3`)
- `are-disabled` 403 gates mapped to `FEATURE_DISABLED` (`982960f`)
- settings manifest extras guarded; author name no longer shadowed (`2c7f35b`)
- hardening pass: graceful shutdown, PLAN §5 DEBUG request line, timeout guards, log
  redaction test, read-only matrix (`ede675f`)

[0.1.0]: https://github.com/Cloudhoppr/haxcms-mcp/releases/tag/v0.1.0
