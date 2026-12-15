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


def long_text(tag):
    return (tag + " ") * 40   # cleaned down to the 150-character limit

class BatchTrimTests(unittest.TestCase):
    def test_trimmed_batch_marks_only_items_that_were_actually_in_it(self):
        hive = load_hive()
        c = hive.con()
        # item 1 and 2 are the same lesson (a repeat); 3..30 are different and long enough to overflow the batch
        for i in (1, 1):
            c.execute("INSERT INTO hive_item(kind,topic,wrong,right,created) VALUES('lesson',?,?,?,'x')",
                      (long_text("topic"), long_text("same"), long_text("fix")))
        for i in range(3, 31):
            c.execute("INSERT INTO hive_item(kind,topic,wrong,right,created) VALUES('lesson',?,?,?,'x')",
                      (long_text("topic"), long_text("w%d" % i), long_text("r%d" % i)))
        lines, ids, dropped, body = hive.build(c)
        self.assertLessEqual(len(body.encode()), hive.MAXBODY)
        sent_hashes = {ln["h"] for ln in lines}
        for row_id, k, t, w, r in c.execute("SELECT id,kind,topic,wrong,right FROM hive_item ORDER BY id").fetchall():
            h = hive.h12(k, hive.clean(t), hive.clean(w), hive.clean(r))
            self.assertEqual(row_id in ids, h in sent_hashes,
                             "item %d: marked-as-sent=%s but included-in-batch=%s" % (row_id, row_id in ids, h in sent_hashes))


if __name__ == "__main__":
    unittest.main()
