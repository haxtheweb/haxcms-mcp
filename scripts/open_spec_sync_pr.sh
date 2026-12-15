#!/usr/bin/env bash
# Open (or refresh) the pull request that re-syncs the vendored HAXcms specs.
#
# Run by .github/workflows/upstream-drift.yml after it has checked out haxcms-nodejs main into
# .haxcms-nodejs. It never touches main: it points the bot branch at main, commits the
# re-sync there through the GraphQL createCommitOnBranch mutation (GitHub signs those, so the
# commit shows as Verified), opens or updates one pull request, and dispatches CI and CodeQL
# on the branch, because a pull request opened with GITHUB_TOKEN starts no workflows itself.
# A maintainer still reviews and merges.
#
# Needs: GH_TOKEN (contents, pull-requests and actions write), REPO (owner/name).
set -euo pipefail

BRANCH="${BRANCH:-auto/sync-vendored-specs}"
UPSTREAM_DIR="${UPSTREAM_DIR:-.haxcms-nodejs}"
: "${REPO:?REPO (owner/name) is required}"

summary() { echo "$*" >> "${GITHUB_STEP_SUMMARY:-/dev/null}"; echo "$*"; }

if uv run python scripts/sync_specs.py --check --from "$UPSTREAM_DIR" > /dev/null; then
  summary "Vendored specs match haxcms-nodejs main; no sync pull request needed."
  exit 0
fi

base_sha="$(git rev-parse HEAD)"
upstream_sha="$(git -C "$UPSTREAM_DIR" rev-parse --short=9 HEAD)"

# Skip when an open sync PR already carries this upstream commit on top of current main, so a
# quiet night re-runs nothing. When main has moved, rebuild so the PR never goes stale or
# conflicts.
open_pr="$(gh api "repos/$REPO/pulls?state=open&head=${REPO%%/*}:$BRANCH" --jq '.[0].number // empty')"
if [ -n "$open_pr" ]; then
  pr_version="$(gh api "repos/$REPO/contents/specs/VERSION?ref=$BRANCH" --jq .content | base64 -d || true)"
  pr_parent="$(gh api "repos/$REPO/commits/$BRANCH" --jq '.parents[0].sha' || true)"
  if [ "$pr_parent" = "$base_sha" ] && [[ "$pr_version" == *" $upstream_sha"* ]]; then
    summary "Sync pull request #$open_pr is already up to date (haxcms-nodejs $upstream_sha)."
    exit 0
  fi
fi

# Re-sync and regenerate, the same steps as the README's "Keeping up with HAXcms".
uv run python scripts/sync_specs.py --from "$UPSTREAM_DIR"
uv run python scripts/gen_routes.py
uv run python scripts/gen_tools.py
uv run python scripts/gen_tool_docs.py

# Record whether a plain regenerate is enough. A removed or renamed operation fails mypy
# (ADR-0005); then the PR opens as a draft that needs hand edits to the client.
checks_ok=true
check_log="$(mktemp)"
if ! { uv run mypy src && uv run pytest -m unit -q; } > "$check_log" 2>&1; then
  checks_ok=false
fi

# Operations the regenerated client routes gained or lost, for the changelog and PR body.
added_ops="$(git diff -U0 -- src/haxcms_mcp/generated/*_routes.py | sed -nE 's/^\+    "([A-Za-z0-9_]+)": .*/\1/p' | sort -u | paste -sd, - | sed 's/,/, /g')"
removed_ops="$(git diff -U0 -- src/haxcms_mcp/generated/*_routes.py | sed -nE 's/^-    "([A-Za-z0-9_]+)": .*/\1/p' | sort -u | paste -sd, - | sed 's/,/, /g')"

# Changelog line under [Unreleased] / ### Changed (AGENTS.md: user-visible changes get one).
ADDED_OPS="$added_ops" REMOVED_OPS="$removed_ops" UPSTREAM_SHA="$upstream_sha" python3 - <<'PY'
import os
import pathlib

path = pathlib.Path("CHANGELOG.md")
text = path.read_text(encoding="utf-8")
line = f"- Vendored HAXcms specs re-synced to haxcms-nodejs main ({os.environ['UPSTREAM_SHA']})"
details = []
if os.environ["ADDED_OPS"]:
    details.append(f"client routes added: {os.environ['ADDED_OPS']}")
if os.environ["REMOVED_OPS"]:
    details.append(f"client routes removed: {os.environ['REMOVED_OPS']}")
line += (": " + "; ".join(details) if details else "") + ". Opened by the nightly upstream-drift job.\n"

start = text.index("## [Unreleased]")
end = text.find("\n## [", start + 1)
end = len(text) if end == -1 else end
section = text[start:end]
if "### Changed\n" in section:
    at = start + section.index("### Changed\n") + len("### Changed\n")
    insert = "\n" + line
    # keep the blank line after the heading
    if text[at : at + 1] == "\n":
        at += 1
        insert = line
    text = text[:at] + insert + text[at:]
else:
    at = start + len("## [Unreleased]\n")
    text = text[:at] + "\n### Changed\n\n" + line + text[at:]
path.write_text(text, encoding="utf-8")
PY

# Build the commit from the working tree changes (tracked edits, new files, deletions).
# Only regular files, and never the upstream checkout itself.
payload="$(mktemp)"
changed="$(mktemp)"
deleted="$(mktemp)"
{
  git diff --name-only --diff-filter=d
  git ls-files --others --exclude-standard
} | sort -u | while IFS= read -r f; do
  case "$f" in "$UPSTREAM_DIR" | "$UPSTREAM_DIR"/*) continue ;; esac
  [ -f "$f" ] && [ ! -L "$f" ] && printf '%s\n' "$f"
done > "$changed"
git diff --name-only --diff-filter=D > "$deleted"
python3 - "$payload" "$REPO" "$BRANCH" "$base_sha" "$upstream_sha" "$changed" "$deleted" <<'PY'
import base64
import json
import pathlib
import sys

out, repo, branch, base_sha, upstream, changed, deleted = sys.argv[1:]
additions = [
    {"path": p, "contents": base64.b64encode(pathlib.Path(p).read_bytes()).decode()}
    for p in pathlib.Path(changed).read_text().splitlines()
    if p
]
deletions = [{"path": p} for p in pathlib.Path(deleted).read_text().splitlines() if p]
query = """mutation($input: CreateCommitOnBranchInput!) {
  createCommitOnBranch(input: $input) { commit { oid url } }
}"""
variables = {
    "input": {
        "branch": {"repositoryNameWithOwner": repo, "branchName": branch},
        "expectedHeadOid": base_sha,
        "message": {
            "headline": f"chore(specs): re-sync vendored HAXcms specs to haxcms-nodejs main ({upstream})",
            "body": "Opened by .github/workflows/upstream-drift.yml (scripts/open_spec_sync_pr.sh).",
        },
        "fileChanges": {"additions": additions, "deletions": deletions},
    }
}
pathlib.Path(out).write_text(json.dumps({"query": query, "variables": variables}))
PY
rm -f "$changed" "$deleted"

# Point the bot branch at main (it only ever holds this one generated commit), then commit.
if gh api "repos/$REPO/git/ref/heads/$BRANCH" > /dev/null 2>&1; then
  gh api -X PATCH "repos/$REPO/git/refs/heads/$BRANCH" -f sha="$base_sha" -F force=true > /dev/null
else
  gh api "repos/$REPO/git/refs" -f ref="refs/heads/$BRANCH" -f sha="$base_sha" > /dev/null
fi
commit_url="$(gh api graphql --input "$payload" --jq .data.createCommitOnBranch.commit.url)"

title="chore(specs): re-sync vendored HAXcms specs to haxcms-nodejs main ($upstream_sha)"
body_file="$(mktemp)"
{
  echo "Automated re-sync: the vendored OpenAPI specs no longer match haxcms-nodejs \`main\` (now \`$upstream_sha\`), which fails the live spec compatibility check."
  echo
  echo "Ran \`scripts/sync_specs.py\`, \`gen_routes.py\`, \`gen_tools.py\` and \`gen_tool_docs.py\`, and added a CHANGELOG line."
  echo
  [ -n "$added_ops" ] && echo "- Client routes added: $added_ops"
  [ -n "$removed_ops" ] && echo "- Client routes removed: $removed_ops"
  [ -z "$added_ops$removed_ops" ] && echo "- No operations added or removed (schema or description changes only)."
  echo
  if $checks_ok; then
    echo "mypy and the unit tests pass after a plain regenerate. CI and CodeQL were dispatched on this branch; review the spec diff and merge."
  else
    echo "**Draft: a plain regenerate is not enough.** mypy or the unit tests fail, so the hand-written client needs changes before this can merge:"
    echo
    echo '```'
    tail -40 "$check_log"
    echo '```'
  fi
  echo
  echo "Commit: $commit_url"
  echo
  echo "_Opened by the nightly [upstream-drift](../blob/main/.github/workflows/upstream-drift.yml) job; it refreshes this PR when haxcms-nodejs or main moves._"
} > "$body_file"

if [ -n "$open_pr" ]; then
  gh api -X PATCH "repos/$REPO/pulls/$open_pr" -f title="$title" -F body=@"$body_file" > /dev/null
  pr_url="$(gh api "repos/$REPO/pulls/$open_pr" --jq .html_url)"
else
  draft=false
  $checks_ok || draft=true
  pr_url="$(gh api "repos/$REPO/pulls" -f title="$title" -f head="$BRANCH" -f base=main \
    -F body=@"$body_file" -F draft="$draft" --jq .html_url)"
fi

# A PR opened with GITHUB_TOKEN starts no workflows, so run the checks on the branch by hand.
for wf in ci.yml codeql.yml; do
  gh api -X POST "repos/$REPO/actions/workflows/$wf/dispatches" -f ref="$BRANCH" > /dev/null
done

summary "Sync pull request: $pr_url (haxcms-nodejs $upstream_sha; checks ok: $checks_ok)"
