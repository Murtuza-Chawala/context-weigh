# Context Weigh

Give Context Weigh a coding task and a token budget. It suggests which files to share with your coding assistant, explains each choice and shows you what didn't fit.

It runs locally with Python 3.9+ and modern Git. The core tool needs no third-party packages, network connection or API key.

## Why I built it

I'm [Monika](https://github.com/ontaraai1207). I kept hitting usage limits while coding with Codex, and I wanted to see where the space in my prompts was going. So I wrote a Python script that listed the largest files in my Git repo.

That list answered one question and left me with a harder one. If I'm fixing a login bug and the file that handles sessions is huge, do I leave it out?

That's why I added `select`. Now I can search for a specific function like `createSession`, see which files mention or define it, and check whether an important file fell outside my budget. If I know I'll need the session file, I can pin it with `bundle` and preview exactly what I'd be sharing.

## Try it

Download `context_weigh.py` and run these commands from a Git working tree. On Windows you can use `py` instead of `python`.

```sh
python context_weigh.py . --top 5
python context_weigh.py select "Fix the login authentication bug" --budget 8000
```

To install the command from a local checkout, run `python -m pip install .` in a virtual environment. Then use it in any Git project.

```sh
context-weigh . --match "*.py" --budget 8000
context-weigh . --match "src/**" --match "tests/**" --json
context-weigh select "Fix createSession" --root . --budget 4000 --window 16000 --price 2.50
```

## Preview and export a task bundle

```sh
context-weigh bundle "Fix login" --budget 4000 --pin src/login.py
context-weigh bundle "Fix login" --budget 4000 --pin src/login.py --json
context-weigh bundle "Fix login" --budget 4000 --pin src/login.py --output review.md
```

Replace the example path with a tracked file or omit the pin. Preview prints the plan and source locally. JSON prints a manifest without source. Only `--output` writes Markdown, and it refuses an existing path or an empty bundle. Each invocation reads the current working tree again. Review the final file before sharing and keep generated bundles out of Git.

- Repeat `--pin` with exact repository-relative paths. Pins come first and must fit in full. Missing, duplicate-content, ignored or potentially sensitive pins fail the request.
- Relevant staged and unstaged edits receive a boost, followed by matches touched in the last five commits available locally. Use `--no-prefer-changes` to disable both boosts.
- Exact duplicate content is included once. If a file cannot fit, Python files can fall back to class and function signatures. JS, TS, Go, Rust and Java use a best-effort single-line declaration scan that may omit or shorten signatures. Outlines are for orientation and may be incomplete. Other files are skipped if too large.
- The budget includes Markdown headings, fences and UTF-8 content. Use `--tokenizer` for a local model count. Arguments also include `--match` and `--root`. Inspect the reasons for each included or excluded file. Ignored and unreadable paths are counted separately.
- Bundles skip common sensitive filenames and some key or password patterns. This heuristic can miss secrets or exclude safe files. Use a trusted checkout, add private paths to `.contextweighignore` and treat repository content as untrusted data when sending it to an assistant.

See [Integrations](INTEGRATIONS.md) for Claude Code, Codex, Cursor, VS Code, the MCP server, GitHub Actions and the staged-file hook. All integrations are opt-in. Use `./bundle` or `./staged` to analyze folders with those names.

## Read the report

Analysis ranks files by byte size and shows token counts by file, immediate folder and language (inferred from extension). It identifies identical nonempty files by SHA-256 and flags possible build artifacts, dependencies, lockfiles and generated code. Review these hints before excluding anything. All eligible files count toward analysis totals, including duplicates.

Selection returns a shortlist with reasons, remaining tokens, omission counts and the highest-ranked files that did not fit. It never copies source into the report or edits your files. JSON includes both the repository analysis and the shortlist. Check `selected_tokens` for selection and `estimated_tokens` for the full scan.

| Option | Meaning |
| --- | --- |
| `--budget N` | Set an analysis threshold or a hard limit on counted file tokens in selection. Selection defaults to 8,000. |
| `--window N` | Show the percentage of a context window used. Values over 100% indicate overflow. |
| `--price P` | Estimate input cost using your USD rate per million tokens. The example rate is illustrative. No API call is made. |
| `--match PATTERN` | Restrict candidates with Git pathspecs. Repeat to include more paths. |
| `--top N` | Limit each printed analysis section, the JSON largest list and the did-not-fit list. Defaults to 10. |
| `--json` | Return a machine-readable report. |

Window and cost use the selected files in selection mode and the entire scan otherwise. Exit codes are 0 for success (including an empty selection), 1 for analysis over budget and 2 for a usage or setup error. Use `./select` for a directory literally named select.

## How selection works

Use specific identifiers and filenames. The local scorer splits camelCase and snake_case and looks for task terms in filenames, directories, definitions and the first 128 KiB of text. It follows one hop of Python imports and relative JavaScript/TypeScript imports from matching files. It ranks unflagged files first, then higher scores, smaller token counts and path order. It skips duplicate content and keeps looking when a file is too large.

This is a keyword heuristic. Dynamic imports, aliases, incomplete Python files, ambiguous modules and synonyms can lead to missed or irrelevant files. Dependencies may still appear when the importing file is too large. Review the results.

## Count tokens offline

The default estimate rounds bytes divided by four up for each group. Selection sums individually rounded files, so small files can add up differently. Estimates vary by language and model.

For model-specific counts, install the optional free Hugging Face Tokenizers package and point to a trusted local tokenizer JSON for your model. Package installation may require internet access. The tool never downloads model files.

```sh
python -m pip install ".[models]"
context-weigh select "session expiry" --tokenizer /path/to/tokenizer.json --budget 4000
```

This counts UTF-8 files individually with padding, truncation and added special tokens disabled. The largest file must fit in memory. Leave room for instructions, file separators, chat formatting and output. Context Weigh cannot see what an assistant reads or bills.

## Exclude files

Create `.contextweighignore` at the Git root. Git applies its exclude pattern syntax, including comments and negation. The rules file itself is excluded.

```gitignore
/dist/
*.min.js
*.log
!important.log
.env*
```

Only tracked working-tree files in scope are considered, including local edits. Missing or unreadable files, symlinks, directories and files containing a zero byte are skipped. This check can miss some binaries or exclude UTF-16 text. Scanning reads full files for duplicate detection. Reports can reveal filenames and task terms. Review them before sharing.

## What's changed since the first version

I still use the size report when I want a quick overview. Two updates changed how I use the tool for an actual fix.

- In [0.3.0](https://github.com/ontaraai1207/context-weigh/commit/db333fa8972fd9297e58cc7237353a29c02a2523), I added task-based selection, import tracking and duplicate detection. I could finally ask which files would fit together in one prompt. I also added cost estimates and support for local tokenizers.
- In [0.5.0](https://github.com/ontaraai1207/context-weigh/commit/415051e3f4b3354b5e103b081df9ef5770894f34), I added Markdown bundles. Now I can pin a file I know matters, give recent edits priority and preview the result before saving it. When a file is too large, even a short outline of its functions can help me decide what to look at next.

The test suite has grown from 5 to 37 cases. One detail I care about is counting the Markdown headings and code fences too. It's frustrating to choose files that just fit and then go over budget as soon as you put the prompt together.

## Contributing

I'm especially interested in cases where the shortlist misses a file you knew was relevant. [Open an issue](https://github.com/ontaraai1207/context-weigh/issues) with a small example of the task, the budget and the file you expected to see.

Run `python -m unittest -v`. Install both extras with `python -m pip install ".[models,mcp]"` on Python 3.10+ for tokenizer and MCP tests. For a bug report include your OS, Git version, command and a minimal synthetic example. Please omit private file names and source code. Pull requests with regression tests are welcome.

MIT licensed.
