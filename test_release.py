"""Verify version alignment, packaging and user-facing entry points."""

import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

import context_weigh


class ReleaseTests(unittest.TestCase):
    root = Path(__file__).resolve().parent

    def test_cli_version(self):
        actual = subprocess.check_output(
            [sys.executable, self.root / "context_weigh.py", "--version"], text=True
        )
        self.assertEqual(actual.strip(), "context-weigh " + context_weigh.__version__)

    def test_project_version(self):
        project = (self.root / "pyproject.toml").read_text(encoding="utf8")
        self.assertEqual(
            re.search(r'^version = "([^"]+)"', project, re.MULTILINE)[1],
            context_weigh.__version__,
        )

    def test_editor_version(self):
        editor = json.loads((self.root / "vscode/package.json").read_text())
        self.assertEqual(editor["version"], context_weigh.__version__)

    def test_dashboard_assets(self):
        index = (self.root / "cw_dashboard/index.html").read_text(encoding="utf8")
        for f in ("app.js", "style.css"):
            self.assertIn("/" + f, index)
            self.assertTrue((self.root / "cw_dashboard" / f).is_file())

    def test_offline_demo(self):
        from tools.build_demo import build

        demo = (self.root / "docs/try.html").read_text(encoding="utf8")
        self.assertNotIn("fetch(", demo)
        self.assertEqual(demo, build())

    def test_optional_mcp_help(self):
        result = subprocess.check_output(
            [sys.executable, "-S", self.root / "context_weigh_mcp.py", "--help"],
            text=True,
        )
        self.assertIn("--allow-source", result)

    def test_core_help_without_dependencies(self):
        for command in ("dashboard", "bundle", "select", "staged"):
            with self.subTest(command=command):
                result = subprocess.check_output(
                    [
                        sys.executable,
                        "-S",
                        self.root / "context_weigh.py",
                        command,
                        "--help",
                    ],
                    text=True,
                )
                self.assertIn("--budget", result)
