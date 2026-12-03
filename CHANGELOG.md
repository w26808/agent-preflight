# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and this project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Nothing yet.

## [0.1.0] - 2026-12-03

### Added

- `agent-preflight` CLI with `--select`, `--ignore`, `--fail-on`, `--format`,
  `--max-lines`, `--pattern` and `--list-rules`.
- Eleven rules: `broken-link`, `missing-script`, `unclosed-fence`,
  `empty-section`, `duplicate-heading`, `heading-skip`, `todo-marker`,
  `placeholder`, `non-portable-path`, `duplicate-line`, `oversized`.
- Discovery of `AGENTS.md`, `CLAUDE.md`, `.cursorrules`, `.cursor/rules/*.mdc`,
  `GEMINI.md`, `.github/copilot-instructions.md` and `.windsurfrules`.
- Report formats: text, Markdown, JSON and GitHub Actions annotations.
- Pre-commit hook definition, composite GitHub Action, CI workflow and
  release workflow.
- `examples/` with a deliberately broken file and a clean one, both covered by
  tests so the documented behaviour cannot drift.

[Unreleased]: https://github.com/your-name/agent-preflight/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/your-name/agent-preflight/releases/tag/v0.1.0
