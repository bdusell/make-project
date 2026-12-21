---
paths:
  - "**/*.bash"
---

# Bash conventions

## Files

- Bash scripts have a `.bash` suffix and use underscores, not hyphens, in their names
  (`ensure_image.bash`).
- They are run as `bash path/to/script.bash`. Do not add a `#!` line and do not make
  them executable.
- Messages and documentation refer to them in the form `bash scripts/name.bash`.

## Structure

- The first line is `set -euo pipefail`.
- Any files that should be sourced are sourced right after it.
- Next comes the `usage()` function, then argument parsing, as close to the top as
  possible.

## Usage messages

- `usage()` is the single source of truth for documenting a script. Do not add a
  separate header comment.
- Write it as `echo "..."` with real newlines inside the double quotes. Do not use
  `cat << EOF`. Escape any backticks or `$` in the text, since the string is
  double-quoted.
- The first line is `Usage: ...`. After it comes the description of the script's
  purpose, in the imperative ("Ensure ...", not "Ensures ..."). After that come the
  arguments and options.
- Describe each flag as a sentence that starts with a capital letter and ends with a
  period.
- Document every option the script accepts, including `-h, --help`.
- `-h` and `--help` print the usage to stdout and exit 0. Invalid arguments print it to
  stderr and exit 2.

## Style

- Do not quote the right side of an assignment: `x=$y`, `x=$(command)`.
- Quote only the parts of a word that might contain whitespace or special characters,
  not literals that obviously have none: `"$(dirname -- "$f")"/other.bash`,
  `"$SCRIPTS_DIR"/other.bash`.
- Keep every line within 88 columns, wrapping usage text by hand.
- Write comments as full sentences ("This is an empty string if the container does not
  exist."), not fragments.
