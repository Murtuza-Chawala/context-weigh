"""Estimate the size of tracked text files before sharing code with an AI."""
import argparse
import json
import math
import os
from pathlib import Path
import subprocess


def scan(root, patterns=()):
    def git(*args):
        return subprocess.check_output(["git", "-C", root, *args])

    base = Path(os.fsdecode(git("rev-parse", "--show-toplevel").rstrip(b"\n")))
    names = git("ls-files", "-z", "--cached", "--deduplicate", "--full-name",
                "--", *patterns)
    rows, skipped = [], 0
    for raw in names.split(b"\0"):
        if not raw:
            continue
        name = os.fsdecode(raw)
        path = base / name
        try:
            if path.resolve() != path or not path.is_file():
                skipped += 1
                continue
            with path.open("rb") as stream:
                if b"\0" in stream.read(8192):
                    skipped += 1
                    continue
            rows.append({"path": name, "bytes": path.stat().st_size})
        except (OSError, RuntimeError):
            skipped += 1
    rows.sort(key=lambda row: (-row["bytes"], row["path"]))
    return rows, skipped


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", default=".")
    parser.add_argument("--match", action="append", default=[], help="Git pathspec, repeatable")
    parser.add_argument("--budget", type=int, help="Exit 1 above this estimated token count")
    parser.add_argument("--top", type=int, default=10)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if args.top < 1 or (args.budget is not None and args.budget < 0):
        parser.error("Use a positive top count and a nonnegative budget")
    try:
        rows, skipped = scan(args.root, args.match)
    except (OSError, subprocess.CalledProcessError):
        parser.error("Check Git installation, repository path and pathspec")
    size = sum(row["bytes"] for row in rows)
    tokens = math.ceil(size / 4)
    over = args.budget is not None and tokens > args.budget
    if args.json:
        print(json.dumps(dict(files=len(rows), skipped=skipped, bytes=size,
                              estimated_tokens=tokens, over_budget=over, largest=rows[:args.top])))
    else:
        print(f"{len(rows)} files | {size:,} bytes | ~{tokens:,} tokens | {skipped} skipped")
        for row in rows[:args.top]:
            print(f'{row["bytes"]:>12,} B  {row["bytes"]/max(1,size):6.1%}  {ascii(row["path"])}')
        if over:
            print(f"Over budget by ~{tokens - args.budget:,} tokens")
    return int(over)


if __name__ == "__main__":
    raise SystemExit(main())
