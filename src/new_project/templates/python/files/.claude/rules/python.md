---
paths:
  - "**/*.py"
---

# Python conventions

- Formatting preferences, such as the quote style, are defined only in `ruff.toml`.
- Add type annotations to every function so the code can be type-checked, including tests (`def test_x() -> None:`).
- Write comments as full sentences, not fragments.
- Code is type checked with ty (`uv run ty check`, configured in `ty.toml`); a hook reports type errors after each
  edit.
- Code is formatted with ruff (`uv run ruff format`); a hook formats the project after each edit.
