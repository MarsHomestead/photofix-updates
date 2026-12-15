#!/usr/bin/env python3
import importlib.util, io, os, sys, tempfile, unittest
from contextlib import redirect_stdout
from importlib.machinery import SourceFileLoader
from pathlib import Path

HIVE_PATH = Path(__file__).resolve().parents[1] / "client" / "hive"

def load_hive(db_path=None):  # noqa
    """Load client/hive fresh, pointed at a throwaway db and an unreachable intake."""
    if db_path:
        os.environ["HIVE_DB"] = db_path
    else:
        os.environ.pop("HIVE_DB", None)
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


class DefaultDbTests(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp(prefix="pf-home-")
        self._old_home = os.environ.get("HOME")
        os.environ["HOME"] = self.home
        os.environ.pop("PMEM_DB", None)

    def tearDown(self):
        if self._old_home is None:
            os.environ.pop("HOME", None)
        else:
            os.environ["HOME"] = self._old_home

    def test_default_db_is_its_own_file_in_hive_mind_folder(self):
        hive = load_hive()
        self.assertEqual(hive.DB, os.path.join(self.home, "hive-mind", "photofix-hive.db"))

    def test_default_db_never_touches_the_bots_memory_folder(self):
        hive = load_hive()
        self.assertNotIn(os.path.join(self.home, "memory"), hive.DB)
        run(hive, ["status"])
        self.assertFalse(os.path.exists(os.path.join(self.home, "memory")))

    def test_pmem_db_is_ignored(self):
        os.environ["PMEM_DB"] = os.path.join(self.home, "other-bot.db")
        try:
            hive = load_hive()
            self.assertNotEqual(hive.DB, os.environ["PMEM_DB"])
        finally:
            os.environ.pop("PMEM_DB", None)

    def test_hive_db_env_still_wins(self):
        custom = os.path.join(self.home, "custom.db")
        hive = load_hive(custom)
        self.assertEqual(hive.DB, custom)


if __name__ == "__main__":
    unittest.main()
