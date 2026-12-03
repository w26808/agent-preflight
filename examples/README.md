# Examples

- `bad-AGENTS.md` triggers almost every rule. Run `agent-preflight` on it to see
  the output shape:

  ```bash
  agent-preflight --format text examples/bad-AGENTS.md
  ```

- `good-AGENTS.md` is clean and exits 0:

  ```bash
  agent-preflight examples/good-AGENTS.md
  ```

Note that the broken example references `../CONTRIBUTING.md` from inside
`examples/`, so the relative link resolves only when the file stays where it is.
