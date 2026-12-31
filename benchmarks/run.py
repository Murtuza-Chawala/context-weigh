"""Compare tagged GitHub snapshots without executing code from the samples."""

import argparse
import hashlib
import importlib.util
import json
import statistics
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.request
from pathlib import Path

import tiktoken

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
import context_weigh as cw

BASE = "ad2667d6a84e77dfe92e81553d3e5531550a4b29"
BUDGET = 8000


def prepare(repo, tag, work, expected):
    name = repo.split("/")[1]
    archive = work / (name + ".tgz")
    folder = work / name
    if not archive.exists():
        urllib.request.urlretrieve(
            f"https://codeload.github.com/{repo}/tar.gz/refs/tags/{tag}", archive
        )
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    if expected and digest != expected:
        raise ValueError("Archive changed: " + repo)
    folder.mkdir()
    with tarfile.open(archive) as tar:
        for item in tar:
            if not item.isfile():
                continue
            rel = Path(item.name.split("/", 1)[1])
            if rel.is_absolute() or ".." in rel.parts or ".git" in rel.parts:
                raise ValueError(rel)
            path = folder / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(tar.extractfile(item).read())
    subprocess.run(["git", "init", "-q", folder], check=True)
    subprocess.run(
        ["git", "-C", folder, "-c", "core.autocrlf=false", "add", "--force", "."],
        check=True,
    )
    return folder, digest


def evaluate(module, root, task, target, count, repeats, model=None):
    times = []
    for _ in range(repeats):
        start = time.perf_counter()
        result = module.bundle(task, root, BUDGET, prefer_changes=False, model=model)
        times.append((time.perf_counter() - start) * 1000)
    matches = [
        (i, f["mode"])
        for i, f in enumerate(result["included"], 1)
        if f["path"] == target
    ]
    rank, mode = matches[0] if matches else (None, "absent")
    return {
        "rank": rank,
        "mode": mode,
        "estimated": result["tokens"],
        "actual": count(result["markdown"]),
        "files": len(result["included"]),
        "median_ms": round(statistics.median(times), 1),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--vocabulary", type=Path, required=True)
    parser.add_argument("--repomix", required=True, type=Path)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--archives", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    exact = cw.tokenizer(args.vocabulary)
    enc = tiktoken.get_encoding("cl100k_base")

    def count(source):
        return len(enc.encode_ordinary(source))

    tasks = json.loads((HERE / "tasks.json").read_text())
    manifest = HERE / "hashes.json"
    pinned = json.loads(manifest.read_text()) if manifest.exists() else {}
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        previous = work / "previous.py"
        if args.baseline:
            previous.write_bytes(args.baseline.read_bytes())
        else:
            previous.write_bytes(
                subprocess.check_output(
                    ["git", "show", BASE + ":context_weigh.py"], cwd=ROOT
                )
            )
        spec = importlib.util.spec_from_file_location("previous", previous)
        old = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(old)
        records = []
        for repo, tag, task, target in tasks:
            if args.archives:
                file = repo.split("/")[1] + ".tgz"
                (work / file).write_bytes((args.archives / file).read_bytes())
            root, digest = prepare(repo, tag, work, pinned.get(repo))
            if not (root / target).is_file():
                raise ValueError(target)
            rows, skipped, _ = cw.inventory(root)
            total = sum(
                count((root / r["path"]).read_bytes().decode("utf8", "replace"))
                for r in rows
            )
            out = work / "packed.md"
            subprocess.run(
                [args.repomix.absolute(), "--quiet", "--style", "markdown", "-o", out],
                cwd=root,
                check=True,
                timeout=180,
                stdout=subprocess.DEVNULL,
            )
            packed = count(out.read_text())
            out.unlink()
            before = evaluate(old, root, task, target, count, 1)
            after = evaluate(cw, root, task, target, count, 3)
            strict = evaluate(cw, root, task, target, count, 3, exact)
            if strict["estimated"] != strict["actual"] or strict["actual"] > BUDGET:
                raise RuntimeError("Tokenizer mismatch")
            r = {
                "exact": strict,
                "repo": repo,
                "tag": tag,
                "task": task,
                "target": target,
                "sha256": digest,
                "files": len(rows),
                "skipped": skipped,
                "raw": total,
                "repomix": packed,
                "before": before,
                "after": after,
            }
            print(repo, raw_summary(r), flush=True)
            records.append(r)
            args.output.write_text(json.dumps(records, indent=2) + "\n")


def raw_summary(r):
    return (r["raw"], r["repomix"], r["before"]["rank"], r["after"])


if __name__ == "__main__":
    main()
