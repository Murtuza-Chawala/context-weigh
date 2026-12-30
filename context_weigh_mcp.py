"""Opt-in local stdio tools for a single trusted checkout."""

from __future__ import annotations

import argparse
from pathlib import Path

from context_weigh import bundle, git_root


def server(root, allow_source=False):
    from mcp.server.fastmcp import FastMCP

    base = Path(root).resolve()
    if git_root(base).resolve() != base:
        raise ValueError("Use the repository root")
    app = FastMCP("context-weigh")

    def plan(task, budget, pins):
        if not 0 <= budget <= 64000 or len(task) > 4096:
            raise ValueError("Use at most 4096 task characters and 0–64000 tokens")
        if git_root(base).resolve() != base:
            raise ValueError("Repository root changed")
        return bundle(task, base, budget, pins or ())

    @app.tool()
    def recommend_files(
        task: str, budget: int = 8000, pins: list[str] | None = None
    ) -> dict:
        """Rank files and explain exclusions. Returns a manifest without source."""
        result = plan(task, budget, pins)
        del result["markdown"]
        result["excluded_total"] = len(result["excluded"])
        result["excluded"] = result["excluded"][:30]
        return result

    if allow_source:

        @app.tool()
        def prepare_context(
            task: str, budget: int = 8000, pins: list[str] | None = None
        ) -> str:
            """Return local source as Markdown. Review sensitive data before sharing."""
            return plan(task, budget, pins)["markdown"]

    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True)
    parser.add_argument(
        "--allow-source",
        action="store_true",
        help="Expose source to the calling client",
    )
    args = parser.parse_args()
    try:
        app = server(args.root, args.allow_source)
    except ImportError:
        parser.error("Install the mcp extra on Python 3.10+")
    app.run(transport="stdio")


if __name__ == "__main__":
    main()
