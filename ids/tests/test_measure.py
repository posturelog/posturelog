# SPDX-FileCopyrightText: 2026 Alex Sokolov
# SPDX-License-Identifier: Apache-2.0
import contextlib
import io
import json
import os
import tempfile
import unittest

from posturelog_ids import measure as m
from posturelog_ids import normalize as n

HERE = os.path.dirname(os.path.abspath(__file__))
SEED = os.path.join(HERE, "..", "..", "data", "seed_rules.json")
PRODUCTS = [
    {"name": "firefox", "label": "Firefox", "aliases": [], "identifiers": [],
     "releases": [{"name": "162", "isEol": False}, {"name": "161", "isEol": True}]},
    {"name": "dotnet", "label": ".NET", "aliases": [], "identifiers": [],
     "releases": [{"name": "8", "isEol": False}, {"name": "6", "isEol": True}]},
]
LIST = ("device\tname\tversion\tpublisher\n"
        "a\tMozilla Firefox (x64 de)\t161.0.1\tMozilla\n"
        "a\tMicrosoft .NET Runtime - 6.0.13 (x64)\t6.0.13.31930\tMicrosoft Corporation\n"
        "a\tKB5054156\t\tNULL\n"
        "b\tMozilla Firefox (x64 de)\t161.0.1\tMozilla\n"
        "b\t\t1.0\tnobody\n")


class TestMeasure(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "list.tsv")
        with open(self.path, "w", encoding="utf-8-sig") as f:
            f.write(LIST)
        self.eol = os.path.join(self.tmp.name, "eol.json")
        with open(self.eol, "w", encoding="utf-8") as f:
            json.dump({"result": PRODUCTS}, f)

    def tearDown(self):
        self.tmp.cleanup()

    def test_load_tsv(self):
        rows = m.load_tsv(self.path)
        self.assertEqual(len(rows), 4)  # empty name skipped, BOM handled
        self.assertEqual(rows[2], ("KB5054156", "", ""))  # NULL publisher -> ""

    def test_load_tsv_latin1(self):
        p = os.path.join(self.tmp.name, "l1.tsv")
        with open(p, "wb") as f:
            f.write("name\tversion\tpublisher\nGer\xe4t\t1\tX\n".encode("latin-1"))
        self.assertEqual(m.load_tsv(p), [("Gerät", "1", "X")])

    def test_dedupe(self):
        self.assertEqual(len(m.dedupe(m.load_tsv(self.path))), 3)

    def test_summarize(self):
        idx = n.EolIndex(PRODUCTS)
        report, results = m.summarize(m.load_tsv(self.path), idx, n.load_seed(SEED))
        self.assertEqual(report["entries_unique"], 3)
        self.assertEqual(report["L0"]["with_eol_data"], 0)
        self.assertEqual(report["L1"]["with_eol_data"], 1)
        self.assertEqual(report["L2"]["with_eol_data"], 2)
        self.assertEqual(report["L2"]["status"], {"eol": 2})
        self.assertEqual(report["L2"]["classes"].get("patch"), 1)
        self.assertEqual(set(results), {0, 1, 2})

    def test_write_details_and_main(self):
        out = os.path.join(self.tmp.name, "details")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = m.main(["--eol", self.eol, "--seed", SEED, "--details", out, self.path])
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(buf.getvalue())["L2"]["with_eol_data"], 2)
        self.assertEqual(sorted(os.listdir(out)), ["combined_L0.tsv", "combined_L1.tsv", "combined_L2.tsv"])


if __name__ == "__main__":
    unittest.main()
