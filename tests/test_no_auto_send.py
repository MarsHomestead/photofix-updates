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


class NoAutoSendTests(unittest.TestCase):
    def test_auto_command_is_gone(self):
        hive = load_hive()
        code, out = run(hive, ["auto"])
        self.assertEqual(code, 2, "'hive auto' must not be a command; got: " + out)

    def test_send_is_still_the_only_way_and_respects_sharing_off(self):
        hive = load_hive()
        code, out = run(hive, ["send"])
        self.assertEqual(code, 0)
        self.assertIn("sharing is off", out)

    def test_docs_do_not_advertise_auto(self):
        self.assertNotIn("hive auto", load_hive().__doc__)


if __name__ == "__main__":
    unittest.main()
