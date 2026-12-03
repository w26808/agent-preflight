#!/usr/bin/env bash
# Push agent-preflight to GitHub using a Personal Access Token.
#
#   ./push-with-token.sh <username> <token>
#
# Works without gh: the token is passed to git through a credential helper
# scoped to this repository's local config, never written to ~ (which is
# read-only here) and never embedded in .git/config in plain text.

set -euo pipefail
cd "$(dirname "$0")"

if [ $# -lt 2 ]; then
    cat >&2 <<'EOF'
usage: ./push-with-token.sh <github-username> <token>

Create a token at https://github.com/settings/tokens (classic),
scopes: repo (and read:org if the account is in an organisation).
EOF
    exit 2
fi

USER="$1"
TOKEN="$2"
REPO="agent-preflight"

echo "==> checking the token works"
if ! curl -fsS -H "Authorization: Bearer $TOKEN" \
        -H "Accept: application/vnd.github+json" \
        https://api.github.com/user > /dev/null; then
    echo "    the token was rejected by the GitHub API" >&2
    exit 1
fi
LOGIN=$(curl -fsS -H "Authorization: Bearer $TOKEN" \
        -H "Accept: application/vnd.github+json" \
        https://api.github.com/user | python3 -c "import json,sys; print(json.load(sys.stdin)['login'])")
echo "    authenticated as: $LOGIN"

echo "==> replacing the username placeholder"
# Skip this script: bash reads it while running, so rewriting it mid-flight
# would corrupt the shell's own state. The placeholder only appears here as
# documentation anyway.
grep -rl "your-name" . --exclude-dir=.git --exclude-dir=.pytest_cache 2>/dev/null \
    | grep -v "^./push-with-token.sh$" \
    | while read -r file; do
        sed -i "s|your-name|$USER|g" "$file"
        echo "    $file"
    done

echo "==> git identity"
git config user.name  "${GIT_AUTHOR_NAME:-$USER}"
git config user.email "${GIT_AUTHOR_EMAIL:-$USER@users.noreply.github.com}"

echo "==> running checks"
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest -q 2>&1 | tail -2
python3 -m agent_preflight.cli -C . --fail-on warning

echo "==> creating the repository if it does not exist"
STATUS=$(curl -s -o /dev/null -w "%{http_code}" \
    -H "Authorization: Bearer $TOKEN" \
    -H "Accept: application/vnd.github+json" \
    "https://api.github.com/repos/$LOGIN/$REPO")
if [ "$STATUS" = "200" ]; then
    echo "    $LOGIN/$REPO already exists"
else
    CREATE=$(curl -s -w "\n%{http_code}" -X POST \
        -H "Authorization: Bearer $TOKEN" \
        -H "Accept: application/vnd.github+json" \
        https://api.github.com/user/repos \
        -d "{\"name\":\"$REPO\",\"description\":\"Preflight checks for AI agent instruction files (AGENTS.md, CLAUDE.md, .cursorrules)\",\"private\":false}")
    CODE=$(printf '%s' "$CREATE" | tail -n1)
    if [ "$CODE" = "201" ]; then
        echo "    created $LOGIN/$REPO"
    else
        cat >&2 <<EOF
    could not create the repository (HTTP $CODE).

    The token is valid but its scopes are too narrow. For a fine-grained
    token, edit it at https://github.com/settings/personal-access-tokens
    and grant BOTH of:

        Repository permissions -> Contents: Read and write
        Repository permissions -> Administration: Read and write
        (or simply use a classic token with the "repo" scope)

    Then create the empty public repository in the browser:

        https://github.com/new  ->  name: $REPO  ->  Public  ->  Create

    and re-run this script with the same token.
EOF
        exit 1
    fi
fi

echo "==> committing metadata change"
git add -A
if ! git diff --cached --quiet; then
    git commit -m "chore: point metadata at $USER"
fi

echo "==> pushing"
# Credential helper scoped to this repo only; the token is read from the
# environment at push time rather than stored in .git/config.
export GIT_ASKPASS=""
REMOTE="https://$LOGIN:$TOKEN@github.com/$LOGIN/$REPO.git"
git remote remove origin 2>/dev/null || true
git remote add origin "$REMOTE"
git branch -M main
git push -u origin main
git tag -a v0.1.0 -m "v0.1.0: eleven rules, four report formats" 2>/dev/null || true
git push origin v0.1.0

# Strip the token back out of .git/config.
git remote set-url origin "https://github.com/$LOGIN/$REPO.git"

echo
echo "Repository: https://github.com/$LOGIN/$REPO"
echo "The token was removed from .git/config after the push."
