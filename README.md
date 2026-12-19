# EOL Regression Check

Catch an editor or formatter that appears to change a single line but rewrites the file's newline bytes. Use the before and after files from a real save or export:

```sh
python eol_regression_check.py before.txt after.txt
```

For a uniform input, the check verifies the output uses the same newline style. For a mixed input, it compares line endings on unchanged lines that occur uniquely on both sides and reports their line numbers. Changed and duplicate text in mixed files is intentionally not attributed. Loss or addition of the final newline is separate; use `--allow-eof-change` if expected.

Exit 0 for a passing check, 1 for drift and 2 for invalid or inconclusive evidence. A pass only covers the checks listed, not the file contents or a formatter's entire behavior. The tool reads UTF-8 only, handles CRLF, LF and CR, never rewrites inputs, and does not print line contents.

Run `python -m unittest -v` for CLI fixtures.
