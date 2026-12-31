"""Dashboard, cache, privacy and Markdown accounting regression tests."""

import contextlib
import http.client
import io
import json
import subprocess
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

import context_weigh as cw
from cw_dashboard import Workspace, launch, make_server


class Checkout(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.git("init", "-q")
        self.ws = Workspace(self.root, 1234)

    def git(self, *args):
        subprocess.run(["git", "-C", self.root, *args], check=True)

    def add(self, name, content=b"alpha"):
        p = self.root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(content)
        self.git("add", "-f", "--", name)
        return p

    def request(self, *paths):
        return {"revision": self.ws.revision, "paths": list(paths)}


class Recommendations(Checkout):
    def match(self, task):
        return self.ws.recommend({"task": task, "revision": self.ws.revision})["matches"]

    def test_imports_and_explanations(self):
        self.add("loans.py", b"import dates\ndef due_date(): pass")
        self.add("dates.py", b"VALUE = 5")
        self.add("unrelated.txt")
        self.ws.scan()
        matches = self.match("change dueDate")
        self.assertEqual([r["path"] for r in matches], ["loans.py", "dates.py"])
        self.assertIn("imported by loans.py", matches[1]["reasons"])
        self.assertNotIn("VALUE", str(matches))
        self.assertNotIn("_why", str(self.ws.cache))

    def test_ineligible_and_duplicates(self):
        self.add(".env", b"loan")
        self.add("loan.py", b"loan example")
        self.add("loan-copy.py", b"loan example")
        self.add("loan-invalid.txt", b"loan\xff")
        self.add("package-lock.json", b"loan settings")
        self.ws.scan()
        self.assertEqual(len(self.match("loan")), 1)
        self.assertEqual(self.match("zebra"), [])

    def test_changed_file(self):
        path = self.add("loan.py")
        self.ws.scan()
        path.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "Refresh"):
            self.match("loan")

    def test_validation(self):
        self.ws.scan()
        for task in (None, 3, "", "   ", "!", "x" * 501):
            with self.subTest(task=task), self.assertRaises(ValueError):
                self.match(task)
        with self.assertRaises(ValueError):
            self.ws.recommend({"revision": "obsolete", "task": "loan"})

    def test_demo_task(self):
        from tools.build_demo import sample

        data, _ = sample()
        targets = next(iter(data["examples"].values()))["matches"][:2]
        names = {r["path"] for r in targets}
        self.assertEqual(names, {"library/loans.py", "tests/test_loans.py"})
        size = sum(f["bundle_bytes"] for f in data["files"] if f["path"] in names)
        self.assertEqual((size + 3) // 4, 118)


class Scans(Checkout):
    def test_empty(self):
        report = self.ws.scan()
        self.assertEqual(report["files"], [])
        self.assertEqual(report["budget"], 1234)

    def test_hits_do_not_read_contents(self):
        self.add("one.py")
        self.ws.scan()
        with patch.object(cw, "measure", side_effect=AssertionError):
            self.assertEqual(self.ws.scan()["cached"], 1)

    def test_cache_has_no_source(self):
        self.add("notes.txt", b"unique sample content")
        data = self.ws.scan()
        self.assertNotIn("unique sample content", str(self.ws.cache))
        self.assertNotIn("unique sample content", json.dumps(data))
        self.assertNotIn("_digest", json.dumps(data))

    def test_one_edit(self):
        p = self.add("a")
        self.add("b")
        self.ws.scan()
        p.write_bytes(b"changed")
        r = self.ws.scan()
        self.assertEqual(r["cached"], 1)
        self.assertEqual(r["files"][0]["bytes"], 7)

    def test_removal_evicts(self):
        p = self.add("a")
        self.ws.scan()
        p.unlink()
        self.assertEqual(self.ws.scan()["skipped"], 1)
        self.assertFalse(self.ws.cache)

    def test_edits_drop_old_duplicate(self):
        p = self.add("a")
        self.add("b")
        self.assertEqual(self.ws.scan()["files"][1]["duplicate_of"], "a")
        p.write_bytes(b"something else")
        self.assertFalse(any("duplicate_of" in r for r in self.ws.scan()["files"]))

    def test_rules_after_preview(self):
        self.add("private.txt")
        self.ws.scan()
        (self.root / ".contextweighignore").write_bytes(b"private.txt\n")
        with self.assertRaises(ValueError):
            self.ws.preview(self.request("private.txt"))
        self.assertEqual(self.ws.scan()["ignored"], 1)

    def test_untracked(self):
        (self.root / "untracked").write_bytes(b"secret")
        self.assertEqual(self.ws.scan()["files"], [])

    def test_binary_replaced(self):
        p = self.add("blob", b"\x00")
        self.assertEqual(self.ws.scan()["skipped"], 1)
        self.assertEqual(self.ws.scan()["skipped"], 1)
        p.write_bytes(b"text")
        self.assertEqual(len(self.ws.scan()["files"]), 1)

    def test_sensitive_across_blocks(self):
        self.add("config", b" " * 65533 + b'password = "example-fake-pass"')
        self.assertTrue(self.ws.scan()["files"][0]["sensitive"])
        with self.assertRaises(ValueError):
            self.ws.preview(self.request("config"))

    def test_invalid_utf8(self):
        self.add("broken", b"x\xc2")
        self.assertTrue(self.ws.scan()["files"][0]["invalid_utf8"])
        with self.assertRaises(ValueError):
            self.ws.preview(self.request("broken"))

    def test_changed_since_scan(self):
        p = self.add("a")
        self.ws.scan()
        p.write_bytes(b"bravo")
        with self.assertRaises(ValueError):
            self.ws.preview(self.request("a"))

    def test_stale_revision(self):
        self.add("a")
        self.ws.scan()
        request = self.request("a")
        self.ws.scan()
        with self.assertRaises(ValueError):
            self.ws.preview(request)

    def test_scope(self):
        self.add("sub/item")
        self.add("other")
        self.assertEqual(
            [f["path"] for f in Workspace(self.root / "sub", 8000).scan()["files"]],
            ["sub/item"],
        )

    def test_size_limit_with_markup(self):
        self.add("a")
        self.ws.scan()
        with patch("cw_dashboard.MAX_PREVIEW", 6), self.assertRaises(ValueError):
            self.ws.preview(self.request("a"))

    def test_multiple_files(self):
        self.add("a")
        self.add("b", b"new\n")
        scan = self.ws.scan()
        preview = self.ws.preview(self.request("b", "a"))
        self.assertTrue(preview["markdown"].startswith('## "b"'))
        self.assertEqual(
            sum(f["bundle_bytes"] for f in scan["files"]),
            len(preview["markdown"].encode()),
        )

    def test_unreadable(self):
        self.add("a")
        with patch.object(cw, "measure", side_effect=PermissionError):
            self.assertEqual(self.ws.scan()["skipped"], 1)

    def test_reject_cache_query(self):
        with self.assertRaises(ValueError):
            cw.inventory(self.root, query={"python"}, cache={})

    def test_symlink_swap(self):
        p = self.add("a")
        self.ws.scan()
        p.unlink()
        try:
            p.symlink_to(self.add("b"))
        except OSError:
            self.skipTest("No symlink support")
        with self.assertRaises(ValueError):
            self.ws.preview(self.request("a"))


class HTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        subprocess.run(["git", "init", "-q", cls.tmp.name], check=True)
        cls.server = make_server(cls.tmp.name)
        cls.addClassCleanup(cls.server.server_close)
        cls.thread = threading.Thread(
            target=cls.server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True
        )
        cls.thread.start()
        cls.addClassCleanup(cls.server.shutdown)

    def send(self, path="/scan", body=b"{}", method="POST", **headers):
        defaults = {
            "Origin": "http://" + self.server.host,
            "X-Session": self.server.token,
        }
        defaults.update(headers)
        with contextlib.closing(
            http.client.HTTPConnection(self.server.host, timeout=5)
        ) as conn:
            conn.request(method, path, body, defaults)
            response = conn.getresponse()
            return response.status, response.headers, response.read()

    def test_loopback(self):
        self.assertEqual(self.server.server_address[0], "127.0.0.1")

    def test_headers(self):
        status, headers, body = self.send("/", method="GET")
        self.assertEqual(status, 200)
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertIn("frame-ancestors 'none'", headers["Content-Security-Policy"])
        self.assertNotIn(self.server.token.encode(), body)

    def test_scripts(self):
        self.assertIn(
            "javascript", self.send("/app.js", method="GET")[1]["Content-Type"]
        )

    def test_styles(self):
        self.assertIn(
            "text/css", self.send("/style.css", method="GET")[1]["Content-Type"]
        )

    def test_wrong_host(self):
        self.assertEqual(self.send(Host="other.invalid")[0], 403)

    def test_wrong_origin(self):
        self.assertEqual(self.send(Origin="https://other.invalid")[0], 403)

    def test_wrong_key(self):
        self.assertEqual(self.send(**{"X-Session": "wrong"})[0], 403)

    def test_no_get_scan(self):
        self.assertEqual(self.send(method="GET")[0], 404)

    def test_non_asset(self):
        self.assertEqual(self.send("/../README.md", method="GET")[0], 404)

    def test_no_write(self):
        self.assertEqual(self.send("/write")[0], 404)

    def test_bad_json(self):
        self.assertEqual(self.send(body=b"{")[0], 400)

    def test_not_object(self):
        self.assertEqual(self.send(body=b"[]")[0], 400)

    def test_missing_body(self):
        self.assertEqual(self.send(body=b"")[0], 413)

    def test_recommend_session(self):
        self.assertEqual(self.send("/recommend", **{"X-Session": "wrong"})[0], 403)
        revision = json.loads(self.send()[2])["revision"]
        payload = json.dumps({"revision": revision, "task": "login"}).encode()
        code, _, response = self.send("/recommend", payload)
        self.assertEqual(code, 200)
        self.assertIn("matches", json.loads(response))

    def test_scan_response(self):
        code, _, data = self.send()
        self.assertEqual(code, 200)
        self.assertIn("revision", json.loads(data))

    def test_git_error(self):
        with patch.object(
            self.server.workspace, "scan", side_effect=OSError("private")
        ):
            code, _, body = self.send()
            self.assertEqual(code, 409)
            self.assertNotIn(b"private", body)


class Accounting(Checkout):
    pass


def accounting_case(name, source):
    def test(self):
        self.add(name, source)
        info = self.ws.scan()["files"][0]
        r = self.ws.preview(self.request(name))
        self.assertEqual(info["bundle_bytes"], len(r["markdown"].encode()))
        self.assertEqual(r["tokens"], (info["bundle_bytes"] + 3) // 4)
        self.assertEqual(r["markdown"], cw.render(name, "full", source.decode()))

    return test


for label, name, source in [
    ("empty", "zero", b""),
    ("lf", "a", b"a\n"),
    ("crlf", "a", b"x\r\n"),
    ("no_newline", "a", b"x"),
    ("unicode", "日本.py", "éü🎆".encode()),
    ("space", "file name", b"x"),
    ("html", "test&file", b"<script>"),
    ("brackets", "a[1]", b"a"),
    ("three_ticks", "a", b"```"),
    ("long_fence", "a", b"`" * 16),
    ("block_boundary", "a", b"x" * 65534 + b"`" * 6),
    ("multi_block", "a", b"`" * 132000),
    ("utf8_boundary", "a", b"x" * 65535 + "文".encode()),
    ("non_ascii_newline", "a", "é\n".encode()),
    ("two_fences", "a", b"````hello`````\n"),
]:
    setattr(Accounting, "test_" + label, accounting_case(name, source))


class Validation(unittest.TestCase):
    def test_port(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            launch(["--port", "65536"])

    def test_budget(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            launch(["--budget", "0"])


def sensitive_case(name, source):
    def test(self):
        self.assertTrue(cw.sensitive(name, source))

    return test


for label, name, source in [
    ("env", ".env.local", b""),
    ("nested_key", "a/b/c.KEY", b""),
    ("pem", "cert.pem", b""),
    ("npmrc", ".npmrc", b""),
    ("netrc", ".netrc", b""),
    ("ssh", "id_ed25519", b""),
    ("json", "credentials.json", b""),
    ("yaml", "secrets.yml", b""),
    ("store", "archive.p12", b""),
    ("private_marker", "config", b"-----BEGIN RSA PRIVATE KEY-----"),
    ("access_assignment", "config", b"access_token=FAKE_SAMPLE_123"),
    ("quoted", "config", b'{"api_key":"example-test-data"}'),
    ("case", "config", b"PASSWORD = SOME_SAMPLE_VALUE"),
    ("github_pattern", "config", b"ghp_" + b"x" * 18),
    ("cloud_pattern", "config", b"AKIA" + b"x" * 18),
]:
    setattr(Validation, "test_" + label, sensitive_case(name, source))
