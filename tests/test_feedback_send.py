#!/usr/bin/env python3
import importlib.util, io, os, sys, tempfile, unittest
from contextlib import redirect_stdout
from importlib.machinery import SourceFileLoader
from pathlib import Path

HIVE_PATH = Path(__file__).resolve().parents[1] / "client" / "hive"

def load_hive(db_path=None):
    """Load client/hive fresh, pointed at a throwaway db and an unreachable intake."""
    os.environ["HIVE_DB"] = db_path or tempfile.mktemp(prefix="pf-hive-", suffix=".db")
    os.environ["HIVE_URL"] = "http://127.0.0.1:9/intake"
    loader = SourceFileLoader("pf_hive", str(HIVE_PATH))
    spec = importlib.util.spec_from_loader("pf_hive", loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod

def run(mod, args):
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = mod.main(args)
    return code, buf.getvalue()

from unittest import mock


class FeedbackSendTests(unittest.TestCase):
    """Behavior of one-item feedback; guards the refactor that shares one sender and one cleaner."""

    def setUp(self):
        self.hive = load_hive()

    def test_without_yes_nothing_is_posted(self):
        with mock.patch("subprocess.run") as m:
            code, out = run(self.hive, ["feedback", "send", "bug", "crops cut the roof off"])
        self.assertEqual(code, 0)
        m.assert_not_called()
        self.assertIn("Not sent", out)

    def test_with_yes_it_posts_cleaned_text_to_feedback_url(self):
        fake = mock.Mock(stdout='ok\n200')
        with mock.patch("subprocess.run", return_value=fake) as m:
            code, out = run(self.hive, ["feedback", "send", "bug", "mail me at a.b@example.com about crops", "--yes"])
        self.assertEqual(code, 0, out)
        argv = m.call_args[0][0]
        self.assertEqual(argv[-1], self.hive.URL.rstrip("/") + "/feedback")
        sent = m.call_args[1]["input"]
        self.assertIn("<email>", sent)
        self.assertNotIn("example.com", sent)

    def test_feedback_keeps_500_characters_but_weekly_lines_keep_150(self):
        text = "word " * 200
        self.assertEqual(len(self.hive.clean_fb(text)), 499)
        self.assertEqual(len(self.hive.clean(text)), 149)

    def test_failed_post_reports_failure(self):
        fake = mock.Mock(stdout='nope\n500')
        with mock.patch("subprocess.run", return_value=fake):
            code, out = run(self.hive, ["feedback", "send", "bug", "x marks", "--yes"])
        self.assertEqual(code, 1)
        self.assertIn("Send failed (HTTP 500)", out)


if __name__ == "__main__":
    unittest.main()
