# SPDX-FileCopyrightText: 2026 Alex Sokolov
# SPDX-License-Identifier: Apache-2.0
import os
import unittest

from posturelog_ids import normalize as n

HERE = os.path.dirname(os.path.abspath(__file__))
SEED = os.path.join(HERE, "..", "..", "data", "seed_rules.json")

PRODUCTS = [
    {"name": "firefox", "label": "Firefox", "aliases": [], "identifiers": [
        {"type": "cpe", "id": "cpe:2.3:a:mozilla:firefox"},
        {"type": "purl", "id": "pkg:deb/debian/firefox-esr"}],
     "releases": [{"name": "162", "isEol": False}, {"name": "161", "isEol": True}]},
    {"name": "notepad-plus-plus", "label": "Notepad++", "aliases": [], "identifiers": [],
     "releases": [{"name": "8.9", "isEol": False}, {"name": "8.8", "isEol": True}]},
    {"name": "virtualbox", "label": "VirtualBox", "aliases": ["oracle-virtualbox"], "identifiers": [],
     "releases": [{"name": "7.2", "isEol": False}, {"name": "7.1", "isEol": True}]},
    {"name": "mssqlserver", "label": "Microsoft SQL Server", "aliases": [], "identifiers": [],
     "releases": [{"name": "16.0", "isEol": False}, {"name": "12.0", "isEol": True},
                  {"name": "10.50-sp3", "isEol": True}, {"name": "10.50-r2", "isEol": True},
                  {"name": "13.0-sp3", "isEol": True}, {"name": "13.0-sp3-acp", "isEol": False}]},
    {"name": "oracle-jdk", "label": "Oracle JDK", "aliases": [], "identifiers": [],
     "releases": [{"name": "8", "isEol": False}, {"name": "7", "isEol": True}]},
    {"name": "debian", "label": "Debian", "aliases": [], "identifiers": [],
     "releases": [{"name": "13", "isEol": False}, {"name": "11", "isEol": True}]},
    {"name": "git", "label": "Git", "aliases": [], "identifiers": [],
     "releases": [{"name": "2.56", "isEol": False}]},
]


class TestHelpers(unittest.TestCase):
    def test_decode_escapes(self):
        self.assertEqual(n.decode_escapes(r"Ger\xe4t"), "Gerät")
        self.assertEqual(n.decode_escapes(None), "")

    def test_clean_name(self):
        self.assertEqual(n.clean_name("7-Zip 25.01 (x64)", "25.01"), "7-zip")
        self.assertEqual(n.clean_name("Mozilla Firefox (x64 de)", "161.0.1"), "mozilla firefox")
        self.assertEqual(n.clean_name("Notepad++ (64-bit x64)", "8.8.9"), "notepad++")
        self.assertEqual(n.clean_name("Microsoft .NET Runtime - 8.0.34 (x64)", "8.0.34"), "microsoft .net runtime")
        self.assertEqual(n.clean_name("Oracle VirtualBox 7.1.4", "7.1.4"), "oracle virtualbox")
        self.assertEqual(n.clean_name("Adobe Acrobat Reader - Deutsch", "26.003.22210"), "adobe acrobat reader")
        self.assertEqual(n.clean_name("Intel(R) Chipset Device Software", ""), "intel chipset device software")
        self.assertEqual(n.clean_name("Microsoft Visual C++ 2013 Redistributable (x64) - 12.0.30501", "12.0.30501"),
                         "microsoft visual c++ 2013 redistributable")

    def test_classify_generic(self):
        self.assertEqual(n.classify_generic("KB5054156"), "patch")
        self.assertEqual(n.classify_generic("Update for (KB2504637)"), "patch")
        self.assertEqual(n.classify_generic("1527c705-839a-4832-9118-54d4Bd6a0c89"), "component")
        self.assertEqual(n.classify_generic("mspaint-b330ad9e-f80b-4c96-9949-4b4228be9a6e"), "component")
        self.assertEqual(n.classify_generic("Google Chrome"), "app")

    def test_strip_publisher(self):
        self.assertEqual(n.strip_publisher("mozilla firefox", "Mozilla"), "firefox")
        self.assertEqual(n.strip_publisher("microsoft edge", ""), "edge")
        self.assertEqual(n.strip_publisher("git", "The Git Development Community"), "git")

    def test_resolve_cycle(self):
        idx = n.EolIndex(PRODUCTS)
        ff = idx.products["firefox"]
        self.assertEqual(n.resolve_cycle(ff, "161.0.1"), ("161", "eol"))
        self.assertEqual(n.resolve_cycle(ff, "162.0"), ("162", "supported"))
        self.assertEqual(n.resolve_cycle(ff, "99.0"), (None, "unknown"))
        sql = idx.products["mssqlserver"]
        self.assertEqual(n.resolve_cycle(sql, "12.0.2000.8"), ("12.0", "eol"))
        self.assertEqual(n.resolve_cycle(sql, "10.50"), ("10.50-*", "eol"))
        self.assertEqual(n.resolve_cycle(sql, "13.0.5026"), ("13.0-*", "unknown"))
        self.assertEqual(n.resolve_cycle(None, "1.0"), (None, None))

    def test_deb_purl(self):
        self.assertEqual(n.deb_purl("bsdutils", "1:2.41.5-0+deb13u1"),
                         "pkg:deb/debian/bsdutils@1%3A2.41.5-0%2Bdeb13u1")


class TestNormalize(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.idx = n.EolIndex(PRODUCTS)
        cls.seed = n.load_seed(SEED)

    def run_entry(self, name, version="", publisher="", level=1, platform="windows"):
        return n.normalize(n.Entry(name, version, publisher, platform), self.idx, level, self.seed)

    def test_level0_exact_only(self):
        self.assertEqual(self.run_entry("Git", "2.56.1.2", level=0).product, "git")
        self.assertIsNone(self.run_entry("Mozilla Firefox (x64 de)", "161.0.1", "Mozilla", level=0).product)

    def test_level1_heuristics(self):
        r = self.run_entry("Mozilla Firefox (x64 de)", "161.0.1", "Mozilla")
        self.assertEqual((r.product, r.cycle, r.status), ("firefox", "161", "eol"))
        r = self.run_entry("Notepad++ (64-bit x64)", "8.8.9", "Notepad++ Team")
        self.assertEqual((r.product, r.status), ("notepad-plus-plus", "eol"))
        r = self.run_entry("Oracle VirtualBox 7.1.4", "7.1.4", "Oracle and/or its affiliates")
        self.assertEqual((r.product, r.cycle), ("virtualbox", "7.1"))
        self.assertIsNone(self.run_entry("Mozilla Maintenance Service", "144.0", "Mozilla").product)
        self.assertEqual(self.run_entry("KB5054156").klass, "patch")

    def test_level2_seed(self):
        r = self.run_entry("SQL Server 2008 R2 SP1 Database Engine Services", "10.51.2500.0",
                           "Microsoft Corporation", level=2)
        self.assertEqual((r.product, r.status), ("mssqlserver", "eol"))
        r = self.run_entry("Java 8 Update 503", "8.0.5030.1", "Oracle Corporation", level=2)
        self.assertEqual((r.product, r.cycle, r.status), ("oracle-jdk", "8", "supported"))
        r = self.run_entry("Microsoft Visual C++ 2010  x86 Redistributable - 10.0.40219", "10.0.40219",
                           "Microsoft Corporation", level=2)
        self.assertEqual((r.klass, r.product, r.extra.get("no_eol_source")), ("runtime", None, True))
        r = self.run_entry("Einstellungen", "10.0.2.1000", "Microsoft Corporation", level=2)
        self.assertEqual(r.klass, "inbox")
        r = self.run_entry("Einstellungen", "1.0", "Fremdfirma GmbH", level=2)
        self.assertEqual(r.klass, "app")
        r = self.run_entry("SQL Server 2014 Common Files", "12.0.2000.8", "Microsoft Corporation", level=2)
        self.assertEqual(r.klass, "component")

    def test_debian(self):
        r = self.run_entry("firefox-esr", "1:140.5.0esr-1", platform="debian")
        self.assertEqual(r.product, "firefox")
        self.assertTrue(r.extra["purl"].startswith("pkg:deb/debian/firefox-esr@"))
        r = self.run_entry("base-files", "13.8+deb13u8", platform="debian")
        self.assertEqual((r.product, r.cycle, r.status), ("debian", "13", "supported"))
        self.assertIsNone(self.run_entry("bash", "5.2.37-2+b10", platform="debian").product)


if __name__ == "__main__":
    unittest.main()
