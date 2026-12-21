---
paths:
  - "**/*.py"
---

# Python conventions

- Formatting preferences, such as the quote style, are defined only in `ruff.toml`.
- Add type annotations to every function so the code can be type-checked, including
  tests (`def test_x() -> None:`).
- Write comments as full sentences, not fragments.
- Keep every line, including docstrings and comments, within 88 columns. `ruff check`
  enforces this (rule E501).
- If a value is `None` when it is missing, check for it explicitly
  (`if x is not None:`). Do not rely on falsiness, which also treats `''`, `0`, and
  empty collections as missing.
- For a boolean flag in argparse, pass `default=False` along with
  `action='store_true'`, so that the value is always a `bool`.
- Code is type checked with ty (`uv run ty check`, configured in `ty.toml`); a hook
  reports type errors after each edit.
- Code is formatted with ruff (`uv run ruff format`); a hook formats the project after
  each edit.
