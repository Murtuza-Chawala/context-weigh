# Changelog

## 1.0.0 · 2026-12-31

- Added optional offline cl100k_base counts, improved filename ranking and fixed false positives on common credential references. See the [benchmark](benchmarks/README.md) for results and limitations.

- The command line, dashboard and VS Code integration now share a version. Check it with `context-weigh --version`.
- The release includes the offline CLI, task-based selection, Markdown export, local dashboard, staged-file checks and optional tokenizer and MCP integrations.
- Distribution checks build a wheel from the source archive, verify its metadata, install it without dependencies or an index, then exercise the CLI outside the source tree.
- Upgrading from 0.7.0 requires no configuration changes. No migration or account is required.

## 0.7.0

Added an interactive dashboard with an in-memory scan cache, protected previews, Markdown budget checks and a reproducible benchmark.

## 0.5.0

Added bundle export, outlines, pins, staged checks and editor integrations.

## 0.3.0

Added task ranking, direct imports, duplicate detection, budget analysis and optional local tokenizers.
