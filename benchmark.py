"""Reproducible synthetic dashboard benchmark. Never edits the user's tree."""

import argparse
import json
import platform
import subprocess
import tempfile
from pathlib import Path

from cw_dashboard import Workspace


def benchmark(count, size):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        subprocess.run(["git", "init", "-q", tmp], check=True)
        for i in range(count):
            file = root / f"pkg{i % 20}" / f"file{i}.py"
            file.parent.mkdir(exist_ok=True)
            file.write_bytes(f"# {i}\n".encode().ljust(size, b"x"))
        subprocess.run(["git", "-C", tmp, "add", "-f", "."], check=True)
        ws = Workspace(tmp, 8000)
        cold = ws.scan()
        warm = ws.scan()
        file.write_bytes(b"changed\n")
        delta = ws.scan()
        if (len(cold["files"]), warm["cached"], delta["cached"]) != (
            count,
            count,
            count - 1,
        ):
            raise RuntimeError("Incorrect incremental scan")
        return {
            "os": platform.system(),
            "python": platform.python_version(),
            "files": count,
            "bytes_per_file": size,
            "first_ms": cold["ms"],
            "unchanged_ms": warm["ms"],
            "one_edit_ms": delta["ms"],
            "reused_after_edit": delta["cached"],
        }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--files", type=int, default=2000)
    parser.add_argument("--bytes", type=int, default=8192)
    args = parser.parse_args()
    if args.files < 1 or args.bytes < 16:
        parser.error("Use at least 1 file and 16 bytes per file")
    print(json.dumps(benchmark(args.files, args.bytes)))
