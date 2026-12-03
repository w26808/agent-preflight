# Publishing this project to GitHub

Everything below is a one-time setup. Replace `<your-username>` first.

```bash
cd ..
source tools/env.sh              # gh and qodercli are already downloaded
cd agent-preflight
./publish.sh <your-github-username>
```

`publish.sh` does steps 1-4 for you: it rewrites the placeholder, checks the
build, creates the repository, pushes `main` and tags `v0.1.0`. It stops and
tells you what to do if `gh` is not logged in yet. The sections below describe
the same steps by hand, plus the parts you must still do in the browser.

## 1. Point the metadata at your account

```bash
cd agent-preflight
grep -rl "your-name" . --exclude-dir=.git
# edit each hit: pyproject.toml, README.md, CHANGELOG.md, CONTRIBUTING.md
```

## 2. Create the repository

With the GitHub CLI:

```bash
gh auth login
gh repo create agent-preflight --public --source=. --remote=origin --push \
  --description "Preflight checks for AI agent instruction files (AGENTS.md, CLAUDE.md, .cursorrules)"
```

Or by hand: create an empty public repository named `agent-preflight`, then

```bash
git remote add origin git@github.com:<your-username>/agent-preflight.git
git branch -M main
git push -u origin main
```

## 3. Turn on the repository features

- **Actions** are enabled by default; the first push runs `ci.yml`.
- **Settings -> Code security**: enable Dependabot alerts.
- **Settings -> General**: enable Issues and Discussions.
- **Topics**: `agents`, `llm`, `linter`, `markdown`, `developer-tools`,
  `github-actions`, `ai-agents`.

```bash
gh repo edit --add-topic agents,llm,linter,markdown,developer-tools,github-actions,ai-agents
```

## 4. Cut the first release

```bash
git tag -a v0.1.0 -m "v0.1.0: eleven rules, four report formats"
git push origin v0.1.0
```

The `release.yml` workflow publishes to PyPI on a `v*` tag. It needs a trusted
publisher configured at <https://pypi.org/manage/account/publishing/> with:

- owner: `<your-username>`
- repository: `agent-preflight`
- workflow: `release.yml`
- environment: `pypi`

Until that exists, delete the `publish` step or the tag build will fail. The
wheel is still attached to the release as an artifact if you add
`actions/upload-artifact`; for now the simplest path is to skip PyPI and keep
the project installable with `pip install git+https://github.com/<your-username>/agent-preflight`.

## 5. Make it easy to find

- Add the badges (already in the README) once the first run is green.
- Open three or four `good first issue` items, for example: setext heading
  support, a `--quiet` flag, SARIF output, a rule for duplicate section titles
  across files. A repository with open, well-scoped issues is far more
  attractive to contributors -- and contributors are what the Qoder Developer
  Pass review looks at.
- Post the repository in one place where people actually read it (a Qoder
  Community thread, a short post, a Hacker News "Show HN"). Stars follow
  distribution, not code quality alone.

## 6. Qoder Developer Pass application

Once the repository is public, apply at the Qoder events page
(<https://qoder.com/activities> -> *Developer Pass Ultra* -> *Apply now*) with:

- **GitHub profile URL**: `https://github.com/<your-username>`
- **Qoder account email**: the personal account you want the benefit on
- **Representative repositories**: `https://github.com/<your-username>/agent-preflight`
  plus one or two real projects you already maintain
- **Contribution type**: `Developer tooling / CLI`
- **Description**:

```text
agent-preflight is a zero-dependency Python linter for AI agent instruction
files (AGENTS.md, CLAUDE.md, .cursor/rules). Instruction files now drive agent
behaviour the way source code drives a build, but nothing checks them: links rot
when files move, TODO markers ship to production, template placeholders are
never filled in, and absolute /home paths leak machine state into shared
repository instructions. agent-preflight implements eleven rules over a
hand-written Markdown scanner, ships text/Markdown/JSON/GitHub-Actions report
formats, and is meant to run in CI next to the test suite. It has 76 pytest
cases, no runtime dependencies, and the repository lints itself in its own CI.
```

The review takes 5-7 business days and only approved applicants are notified.

## A note on eligibility

The programme's numeric criteria (1,000 stars, 50,000 monthly downloads, 20
merged external PRs, and so on) are alternatives, and the page explicitly
invites people whose projects fall below them: *"If you actively maintain an
open source project... that falls below the numbers above, you are still welcome
to apply."* A small, genuinely maintained project with a real README, tests and
issues is a legitimate application -- a repository created purely to satisfy a
form is not, and the reviewers read them.
