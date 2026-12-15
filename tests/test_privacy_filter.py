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

FAKE_HEX_40 = "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b"
FAKE_MIXED_36 = "Zk3Qw9Lp2Xv7Bn4Rt8Hy6Md1Sc5Fg0Ja2Ue"
FAKE_KEYS = ["ghp_" + "a1B2c3D4e5F6g7H8i9J0", "sk-" + "abcdEFGH12345678ijkl", "AKIA" + "ABCDEFGHIJKLMNOP"]
PHRASES = [
    "auto-straighten-and-brighten-the-listing-photos-before-sky-replacement",
    "virtual_twilight_sky_replacement_for_dusk_listing_exterior_photos",
    "Crop every exterior photo to sixteen-by-nine-with-room-for-the-roofline-at-top",
    "straighten-verticals-then-lift-shadows-in-small-bathrooms-before-adding-warmth",
]


class PrivacyFilterTests(unittest.TestCase):
    def setUp(self):
        self.hive = load_hive()

    def test_long_photo_phrases_survive_cleaning(self):
        for p in PHRASES:
            cleaned = self.hive.clean(p)
            self.assertNotIn("<key>", cleaned, p)
            self.assertFalse(self.hive.STILL_PRIVATE.search(cleaned), "refused: " + p)

    def test_long_photo_phrases_are_kept_in_a_preview(self):
        for i, p in enumerate(PHRASES):
            run(self.hive, ["lesson", "add", "photos", "wrong " + str(i), p])
        _, out = run(self.hive, ["preview"])
        for p in PHRASES:
            self.assertIn(p[:60], out)
        self.assertNotIn("dropped as still-private", out)

    def test_real_secrets_are_still_caught(self):
        for secret in FAKE_KEYS + [FAKE_HEX_40, FAKE_MIXED_36]:
            cleaned = self.hive.clean("it said " + secret + " here")
            self.assertNotIn(secret, cleaned)
            self.assertTrue("<key>" in cleaned, cleaned)

    def test_secret_that_slips_through_cleaning_is_refused(self):
        for secret in (FAKE_HEX_40, FAKE_MIXED_36):
            self.assertTrue(self.hive.STILL_PRIVATE.search(secret), secret)


if __name__ == "__main__":
    unittest.main()
