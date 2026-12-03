#!/usr/bin/env bash
# Publish the agent-preflight repository to GitHub.
#
#   ./publish.sh <github-username>
#
# Does three things:
#   1. replaces the "your-name" placeholder everywhere,
#   2. creates the repository with gh (or explains how to do it by hand),
#   3. pushes main and tags v0.1.0.

set -euo pipefail
# Stay in the repository root; publish.sh sits next to pyproject.toml.
cd "$(dirname "$0")"

# gh may live in ../tools/bin when the machine's home directory is read-only
# and nothing can be installed system-wide.
GH_BIN="$(command -v gh || true)"
if [ -z "$GH_BIN" ] && [ -x "../tools/bin/gh" ]; then
    GH_BIN="$(cd ../tools/bin && pwd)/gh"
fi
if [ -z "$GH_BIN" ]; then
    GH_BIN=/usr/bin/gh
fi

if [ $# -lt 1 ]; then
    echo "usage: $0 <github-username>" >&2
    exit 2
fi
USER="$1"

if [ -z "$GH_BIN" ]; then
    echo "gh not found. Add tools/bin to PATH first: source ../tools/env.sh" >&2
    exit 1
fi
export GH_CONFIG_DIR="${GH_CONFIG_DIR:-$PWD/../tools/.gh}"
[ -d "$GH_CONFIG_DIR" ] || GH_CONFIG_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/gh"

echo "==> checking gh auth"
if ! "$GH_BIN" auth status >/dev/null 2>&1; then
    echo "    not logged in. Run this first, it needs a browser or a token:" >&2
    echo "      GH_CONFIG_DIR=$GH_CONFIG_DIR $GH_BIN auth login" >&2
    exit 1
fi
"$GH_BIN" auth status

echo "==> replacing 'your-name' with '$USER'"
grep -rl "your-name" . --exclude-dir=.git --exclude-dir=.pytest_cache 2>/dev/null \
    | while read -r file; do
        sed -i "s|your-name|$USER|g" "$file"
        echo "    $file"
    done
if grep -rq "your-name" . --exclude-dir=.git --exclude-dir=.pytest_cache 2>/dev/null; then
    echo "    warning: 'your-name' still appears somewhere" >&2
fi

echo "==> git identity"
git config user.name  "${GIT_AUTHOR_NAME:-$USER}"
git config user.email "${GIT_AUTHOR_EMAIL:-$USER@users.noreply.github.com}"

echo "==> running checks before publishing"
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest -q 2>&1 | tail -2
python3 -m agent_preflight.cli -C . --fail-on warning

if git remote get-url origin >/dev/null 2>&1; then
    echo "==> origin already configured: $(git remote get-url origin)"
else
    echo "==> creating github.com/$USER/agent-preflight"
    "$GH_BIN" repo create "agent-preflight" --public --source=. --remote=origin \
        --description "Preflight checks for AI agent instruction files (AGENTS.md, CLAUDE.md, .cursorrules)"
fi

git add -A
if ! git diff --cached --quiet; then
    git commit -m "chore: point metadata at $USER"
fi

echo "==> pushing"
git branch -M main
git push -u origin main

if ! git rev-parse v0.1.0 >/dev/null 2>&1; then
    git tag -a v0.1.0 -m "v0.1.0: eleven rules, four report formats"
fi
git push origin v0.1.0

echo
echo "Repository: https://github.com/$USER/agent-preflight"
echo "Then apply for the Qoder Developer Pass: see PUBLISHING.md"
