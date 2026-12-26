# context-weigh

Find the files that dominate a coding prompt before you paste a whole project. Runs locally with Python 3.9+ and modern Git. No packages, API keys or network calls.

## Quick start

Download context_weigh.py and run it against a Git working tree. On Windows you can replace python with py.

```sh
python context_weigh.py . --top 5
python context_weigh.py . --match "*.py" --budget 8000
python context_weigh.py . --match "src/**" --match "tests/**" --json
```

For example, if a generated file accounts for 90% of your bytes, try selecting just the source folder. Compare the totals before deciding what to share.

## Reading results

The first line totals all matching files. The list ranks the largest files by bytes and shows their share of the total. Repeat --match for Git pathspecs. Run from the repository root for predictable scope. Exit codes are 0 for success, 1 over budget and 2 for errors.

Estimates divide bytes by four and round up. Actual token counts vary by language and tokenizer. This tool cannot see what your assistant actually reads or bills. It checks tracked working-tree files, including local edits. It skips missing or unreadable files, symlinks, directories and files with a zero byte in the first 8 KiB. This heuristic can miss some binaries or exclude UTF-16 text. Reports include file names. Review them before posting publicly.

## Contributing

Run `python -m unittest -v`. For a bug report include your OS, Git version, command and a minimal synthetic example. Please omit private file names and source code. Pull requests with regression tests are welcome.

MIT licensed.
