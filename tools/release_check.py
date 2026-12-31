"""Check artifacts in dist and smoke-test the installed wheel outside the checkout."""

import hashlib
import json
import subprocess
import sys
import tarfile
import tempfile
import venv
import zipfile
from email.parser import BytesParser
from pathlib import Path


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def main():
    root = Path(__file__).resolve().parents[1]
    wheels = list((root / "dist").glob("*.whl"))
    archives = list((root / "dist").glob("*.tar.gz"))
    require(
        len(wheels) == len(archives) == 1, "Expect one wheel and one source archive"
    )
    wheel, archive = wheels[0], archives[0]
    with zipfile.ZipFile(wheel) as z:
        names = z.namelist()
        metadata = BytesParser().parsebytes(
            z.read(next(n for n in names if n.endswith(".dist-info/METADATA")))
        )
        version = metadata["Version"]
        require(metadata["Name"] == "context-weigh", "Unexpected package name")
        require(
            wheel.name == f"context_weigh-{version}-py3-none-any.whl",
            "Unexpected wheel",
        )
        require(
            any(n.endswith("/licenses/LICENSE") for n in names), "MIT license missing"
        )
        require(
            all("extra ==" in dep for dep in metadata.get_all("Requires-Dist", [])),
            "Core must have no required packages",
        )
        for name in [
            "context_weigh.py",
            "context_weigh_mcp.py",
            "cw_dashboard/__init__.py",
            "cw_dashboard/index.html",
            "cw_dashboard/style.css",
            "cw_dashboard/app.js",
        ]:
            require(
                z.read(name) == (root / name).read_bytes(), f"Stale wheel member {name}"
            )
    require(
        json.loads((root / "vscode/package.json").read_text())["version"] == version,
        "VS Code version mismatch",
    )
    require(
        archive.name == f"context_weigh-{version}.tar.gz", "Unexpected source version"
    )
    with tarfile.open(archive) as tar:
        members = set(tar.getnames())
        for file in [
            "LICENSE",
            "README.md",
            "pyproject.toml",
            "test_dashboard.py",
            "docs/try.html",
            "cw_dashboard/app.js",
            "tools/release_check.py",
        ]:
            require(
                f"context_weigh-{version}/{file}" in members,
                f"Missing source file {file}",
            )
    with tempfile.TemporaryDirectory() as temp:
        base = Path(temp)
        venv.create(base / "env", with_pip=True)
        bin_dir = base / "env" / ("Scripts" if sys.platform == "win32" else "bin")

        def run(*args):
            return subprocess.check_output(args, cwd=base, text=True).strip()

        run(
            bin_dir / "python",
            "-I",
            "-m",
            "pip",
            "install",
            "--no-index",
            "--no-deps",
            wheel,
        )
        cli = bin_dir / (
            "context-weigh.exe" if sys.platform == "win32" else "context-weigh"
        )
        require(
            run(cli, "--version") == "context-weigh " + version, "CLI version mismatch"
        )
        run(cli, "dashboard", "--help")
        run("git", "init", "-q")
        (base / "login.py").write_text("def login(): return True\n")
        run("git", "add", "login.py")
        require(json.loads(run(cli, ".", "--json"))["files"] == 1, "Scan failed")
        require("login.py" in run(cli, "select", "login"), "Selection failed")
        run(cli, "bundle", "login", "--output", "review.md")
        require("def login()" in (base / "review.md").read_text(), "Export failed")
        run(cli, "staged")
    checksums = "".join(
        f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n"
        for p in (wheel, archive)
    )
    (root / "dist/SHA256SUMS").write_text(checksums)
    print(checksums)


if __name__ == "__main__":
    main()
