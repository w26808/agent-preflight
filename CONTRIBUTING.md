# Contributing to agent-preflight

Thanks for taking the time to help. This project is deliberately small so that
a first contribution can land in an afternoon.

## Quick start

```bash
git clone https://github.com/your-name/agent-preflight.git
cd agent-preflight
python -m pip install -e ".[dev]"
python -m pytest
agent-preflight --fail-on warning
```

The test suite must stay dependency-free beyond `pytest`: the package itself
has no runtime dependencies and we would like to keep it that way.

## Good first issues

- **A new rule.** The highest-value contributions. A rule is one function plus
  one entry in `RULES`; the whole contract is `(SourceFile, Context) -> Finding`.
- **Parser edge cases.** Nested fences, setext headings, reference-style links,
  Windows paths, CRLF files, Unicode headings.
- **Reporting.** Better terminal output, a `--quiet` mode, a SARIF export.
- **Docs.** Every documented behaviour needs a test, and every example in the
  docs is linted by this project itself.

## Adding a rule

1. Write the check in `agent_preflight/rules.py`:

   ```python
   def check_no_backslash_path(source, context):
       """Windows-style paths in shared instructions break Unix agents."""
       rule = RULES_BY_ID["backslash-path"]
       for number, text in iter_prose_lines(source.lines):
           if "\\\\" in text:
               yield emit(source, rule, "backslash path", line=number)
   ```

2. Register it in the same file. Keep the tuple ordered from loudest to
   quietest severity:

   ```python
   Rule(
       identifier="backslash-path",
       title="Backslash path",
       severity="warning",
       description="Instruction text contains a Windows-style path.",
       check=check_no_backslash_path,
   )
   ```

3. Add tests to `tests/test_rules.py`. Every rule needs at least one positive
   case and one case proving the rule stays quiet (inside a code fence, inside a
   URL, and so on).

4. Add a row to the rules table in `README.md`. The CI job runs
   `agent-preflight --fail-on warning` on this repository, so a stale README is a
   failing build.

### Rule design guidelines

- **No false positives on documentation.** Code fences, inline code, and URLs
  must not trigger a rule. Precision beats recall: a noisy linter gets disabled.
- **Message names the object.** `link target 'docs/x.md' does not exist` beats
  `invalid link`. Include the offending token and the line number.
- **Suggest the fix.** `finding.suggestion` is one short imperative sentence.
- **Keep it pure.** A rule must not touch the network, mutate the file, or read
  anything outside the sources in the context.
- **Pick severity honestly.** `error` for broken build-adjacent things,
  `warning` for real but survivable problems, `info` for style.

## Pull request checklist

- [ ] `python -m pytest` passes and new code is covered.
- [ ] `agent-preflight --fail-on warning` passes on the repository.
- [ ] `README.md` updated if behaviour or flags changed.
- [ ] Commit messages describe the change, not the tool that produced it.

## Reporting bugs

Please include:

- the exact command that failed,
- the exit code,
- the smallest instruction file that reproduces it (strip anything private),
- `python -V` and `agent-preflight --version`.

Instruction files often contain internal paths. Do not paste secrets or
internal hostnames; reduce the sample first.

## Code of conduct

Be decent. Review the change, not the person. Assume good faith and explain the
reasoning behind a request so the author can learn from it.
