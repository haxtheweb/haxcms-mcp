# Listing haxcms-mcp in MCP registries

Agents and their users find MCP servers through registries. This page says what a listing needs
and how a release reaches it. One manual workflow publishes the package to PyPI and then the
registry entry.

## What is in the repository

- [`server.json`](../server.json): the server's registry entry (name, description, package,
  transport, the environment variables a person must set). `tests/unit/test_registry_metadata.py`
  keeps its version equal to `pyproject.toml` and checks the README carries the ownership line.
- The README contains `<!-- mcp-name: io.github.haxtheweb/haxcms-mcp -->`. The official registry
  reads the package's README from PyPI and looks for that line to prove the package and the
  registry name belong together.

## The official MCP Registry

<https://registry.modelcontextprotocol.io> stores metadata only; the installable package has to
be somewhere it can check. For a Python server that is PyPI.

haxcms-mcp is listed as
[`io.github.haxtheweb/haxcms-mcp`](https://registry.modelcontextprotocol.io/v0/servers?search=io.github.haxtheweb/haxcms-mcp)
and published to PyPI as [`haxcms-mcp`](https://pypi.org/project/haxcms-mcp/) (first release
26.12.0).

### Releasing

[`.github/workflows/release.yml`](../.github/workflows/release.yml) runs only by hand, from the
Actions tab. Tags and GitHub Releases (including the HAX ubiquity tags) do not trigger it.

1. Make sure `pyproject.toml` and both versions in `server.json` hold the new version.
2. Run **Release to PyPI and the MCP Registry**, type that version and leave *What to publish* on
   `pypi-and-registry`. The workflow refuses if the three versions disagree, runs lint and unit
   tests, builds, and checks that the package README carries the `mcp-name` line.
3. Approve the `pypi` deployment when the run pauses (Settings > Environments > `pypi` lists the
   reviewers). The package goes to PyPI with trusted publishing.
4. The registry job then waits until PyPI serves the version, logs in with GitHub OIDC and
   publishes `server.json`. No token is stored for either step.

PyPI never lets a version be replaced: a fix after publishing needs a new version number. If the
registry step fails after PyPI succeeded, run the workflow again with the same version and
*What to publish* set to `registry-only`; it skips PyPI and only republishes `server.json`.

### Setup this depends on

- A PyPI trusted publisher for owner `haxtheweb`, repository `haxcms-mcp`, workflow
  `release.yml`, environment `pypi`. It is bound to the file name: renaming `release.yml`
  breaks publishing.
- The registry grants `io.github.haxtheweb/*` to GitHub Actions runs in the haxtheweb org. By
  hand, `mcp-publisher login github` only covers your personal namespace; an org Owner can use
  `mcp-publisher login github --token <classic PAT with read:org>` instead.

## Other directories

Most other directories either read the official registry or take a link to the repository.
Submit the repository URL and reuse the description from `server.json`. Check each one's terms
before submitting; none has been submitted to yet.

## When the HTTP transport is hosted

`server.json` lists the stdio package only. If a public haxcms-mcp endpoint is ever hosted, add a
`remotes` entry (`streamable-http` and its URL) next to `packages`.
