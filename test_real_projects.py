"""Minimal synthetic regressions from the ten-project evaluation."""

import os
import tempfile
import unittest
from pathlib import Path

import context_weigh as cw


class RankingTests(unittest.TestCase):
    def test_plural_filename(self):
        r = {"path": "src/sessions.py"}
        cw.rank(r, "pass", {"session"})
        self.assertIn("filename: session", r["_why"])

    def test_source_before_tests(self):
        rows = [{"path": "lib/loader.py"}, {"path": "tests/test_loader.py"}]
        for row in rows:
            cw.rank(row, "def loader(): pass", {"loader"})
        self.assertGreater(rows[0]["_score"], rows[1]["_score"])

    def test_explicit_test_task(self):
        r = {"path": "test/loader_test.js"}
        cw.rank(r, "", {"test", "loader"})
        self.assertNotIn("supporting test", r["_why"])


class DetectionTests(unittest.TestCase):
    def test_proxy_credentials_reference(self):
        self.assertFalse(
            cw.sensitive("client.py", b"username, password = read_auth(proxy)")
        )

    def test_property(self):
        self.assertFalse(cw.sensitive("server.js", b"var secret = this.req.secret;"))

    def test_conditional(self):
        self.assertFalse(
            cw.sensitive(
                "proxy.py", b"if username and password:\n    headers['example'] = True"
            )
        )

    def test_literal_after_property(self):
        self.assertTrue(
            cw.sensitive(
                "example.js",
                b'var secret = this.req.secret;\npassword = "fake-literal-123"',
            )
        )

    def test_configuration(self):
        self.assertTrue(cw.sensitive("test.ini", b"password = this.req.secret"))

    def test_multiline_configuration(self):
        self.assertTrue(cw.sensitive("config.yml", b"password:\n    sampleonly123"))


class CountingTests(unittest.TestCase):
    def test_invalid_vocabulary(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "fake.tiktoken"
            f.write_bytes(b"unknown")
            with self.assertRaisesRegex(ValueError, "original cl100k"):
                cw.tokenizer(f)

    @unittest.skipUnless(os.getenv("CW_CL100K"), "optional local vocabulary")
    def test_cl100k(self):
        model = cw.tokenizer(os.environ["CW_CL100K"])
        self.assertEqual(cw.token_count(model, "hello world"), 2)
        self.assertEqual(cw.token_count(model, ""), 0)
        self.assertGreater(cw.token_count(model, "<|endoftext|>"), 1)
