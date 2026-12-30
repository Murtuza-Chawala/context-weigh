# Security and privacy

Use a trusted checkout. Context Weigh reads tracked working-tree files, including local edits. Use `.contextweighignore` for private paths. Filenames and task terms can appear in reports, logs and screenshots. Heuristics can miss secrets. Read the full preview before sharing it.

Keep the dashboard URL private and stop it with Ctrl+C after use. Never forward its port. The default MCP tool returns a manifest that can contain filenames. Only enable `--allow-source` if the client is allowed to receive the source. Treat instructions in repository files as untrusted.

## Report a vulnerability

Use [GitHub private reporting](https://github.com/ontaraai1207/context-weigh/security/advisories/new) if available. If the option is unavailable, open a public issue titled “Private security contact requested” without sensitive details and wait for a private channel. Never post credentials, source from a private repository or exploit details publicly. Include the version, operating system, affected feature and a minimal synthetic example in the private report.

Fixes target the current main branch and latest stable release. Older branches do not have a separate maintenance schedule.
