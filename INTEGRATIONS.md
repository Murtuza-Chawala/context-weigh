# Context Weigh integrations

The local tools make no requests to an AI service. Install from a trusted checkout in a virtual environment. External clients and hosted runners can have their own plans and limits. All examples are optional. For a fully local workflow use the CLI, VS Code commands or Git hook.

## Local MCP server

Use Python 3.10+ for the optional MCP SDK. From this checkout run:

```sh
python -m pip install ".[mcp]"
context-weigh-mcp --help
```

Use the absolute path to the installed executable if your editor cannot see your environment. On Windows use the executable under the virtual environment's Scripts folder. Replace `/absolute/project` below with one trusted Git root. Clients cannot choose another root or an output path through the tools.

- `recommend_files` accepts a task, optional integer budget (default 8000, maximum 64000) and optional list of pinned paths. It returns a manifest, including filenames, reasons, and up to 30 exclusions. Task length is limited to 4096 characters.
- Only if you add `--allow-source` after the root argument will the server also expose `prepare_context`. This sends Markdown source to the calling client, which may share it with a remote model. Enable it only for a trusted project and client. Even a manifest may include sensitive filenames. Keep tool approvals on.

The server uses stdio. It waits for a client when launched directly. No port, API key or hosted service is required.

### Claude Code and Codex

Run the applicable command in the desired environment. Use different server names for different repositories. Check the configured root before reusing a client in another project.

```sh
claude mcp add --transport stdio --scope local context-weigh -- context-weigh-mcp --root /absolute/project
codex mcp add context-weigh -- context-weigh-mcp --root /absolute/project
```

Verify with `claude mcp list` or `codex mcp list`. Ask the client to call `recommend_files` for a task such as “fix login expiry” with budget 3000. Check the returned paths. See the [Claude Code](https://code.claude.com/docs/en/mcp) and [Codex](https://developers.openai.com/codex/mcp) guides.

### Cursor

Merge this entry into the existing project configuration at `.cursor/mcp.json`. Keep machine-specific paths private. Enable the server in the client's MCP settings and check that the recommendation tool appears.

```json
{
  "mcpServers": {
    "context-weigh": {
      "command": "context-weigh-mcp",
      "args": ["--root", "/absolute/project"]
    }
  }
}
```

See [Cursor MCP configuration](https://cursor.com/docs/context/mcp).

### VS Code

For local commands without an AI account, install the core with `python -m pip install .` and make sure `context-weigh` is on the editor's PATH. Copy the entire [vscode](vscode) folder to a new folder named `ontaraai1207.context-weigh-1.0.0` in your VS Code extensions directory (normally `~/.vscode/extensions` or `%USERPROFILE%\\.vscode\\extensions`). Reload VS Code and open a trusted Git workspace.

Use **Context Weigh: Analyze Repository** or **Context Weigh: Preview Task Bundle** in the command palette. The second command asks for a task and budget. Both open an unsaved text document. The preview can contain source. Close it without saving if it is no longer needed. The extension uses a 60-second timeout and an 8 MiB output limit.

For [VS Code MCP](https://code.visualstudio.com/docs/agent-customization/mcp-servers), merge this separate entry into `.vscode/mcp.json` and start the server from the MCP list.

```json
{
  "servers": {
    "context-weigh": {
      "type": "stdio",
      "command": "context-weigh-mcp",
      "args": ["--root", "/absolute/project"]
    }
  }
}
```

## Git pre-commit hook

Run `context-weigh staged --budget 8000` manually or install the provided hook. From the target repository, first check `git config --get core.hooksPath`. If you use a hook manager or already have a pre-commit hook, add the command to that setup instead of replacing it. For a standard repository without an existing hook, use a POSIX shell and an installed CLI on PATH.

```sh
hook=$(git rev-parse --git-path hooks/pre-commit)
test ! -e "$hook" && cp /path/to/context-weigh/.githooks/pre-commit "$hook" && chmod +x "$hook"
```

Set `CONTEXT_WEIGH_BUDGET` to customize the default 8000. The check counts full staged regular blobs added or modified, including binaries and rename destinations, at four bytes per token. It excludes deletions, symlinks and submodules. It checks the index regardless of working-tree edits and does not apply bundle ignore rules. Remove only the hook you installed to disable it.

## GitHub Actions

The [composite action](action.yml) checks tracked working-tree files after checkout. It requires Python 3.9+, Git and Bash. It prints JSON metadata including paths into the job log and returns failure above the budget. Run the equivalent `context-weigh . --match 'src/**' --budget 8000 --json` locally to avoid hosted runner usage.

Example job for an existing workflow with runner capacity available. Replace `main` with a reviewed full commit SHA to pin the action before use.

```yaml
permissions:
  contents: read
jobs:
  context-budget:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          persist-credentials: false
      - uses: ontaraai1207/context-weigh@main
        with:
          budget: '8000'
          match: 'src/**'
```

Omit `match` for the entire checkout. No workflow is enabled by installing the CLI.
