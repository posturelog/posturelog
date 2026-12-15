# SPDX-FileCopyrightText: 2026 Alex Sokolov
# SPDX-License-Identifier: Apache-2.0
"""Coverage measurement for the normalizer.

Input: one or more tab-separated software lists with a header row that
contains the columns name, version and publisher (other columns are ignored).
Output: aggregate counts per level as JSON; no per-entry data unless --details.

Usage:
  python -m posturelog_ids.measure --eol products_full.json --seed data/seed_rules.json list1.tsv [list2.tsv ...]
"""
import argparse
import collections
import csv
import io
import json
import os
import sys

from . import normalize as n

RELEVANT = ("app", "runtime", "driver")


def load_tsv(path):
    """Read a software list; return [(name, version, publisher)]. UTF-8 (with or without BOM), else latin-1."""
    raw = open(path, "rb").read()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("latin-1")
    rows = []
    for rec in csv.DictReader(io.StringIO(text), delimiter="\t", quoting=csv.QUOTE_NONE):
        rec = {(k or "").strip().lower(): (v or "").strip() for k, v in rec.items()}
        if not rec.get("name"):
            continue
        pub = rec.get("publisher", "")
        rows.append((rec["name"], rec.get("version", ""), "" if pub == "NULL" else pub))
    return rows


def dedupe(rows):
    """Drop entries that are identical after name cleaning, publisher and version."""
    seen, out = set(), []
    for name, ver, pub in rows:
        key = (n.clean_name(name, ver), pub.lower(), ver)
        if key not in seen:
            seen.add(key)
            out.append((name, ver, pub))
    return out


def summarize(rows, index, seed, platform="windows"):
    """Aggregate counts per level (0, 1, 2) plus the per-entry results of each level."""
    rows = dedupe(rows)
    report, results = {"entries_unique": len(rows)}, {}
    for level in (0, 1, 2):
        res = [n.normalize(n.Entry(a, b, c, platform), index, level, seed) for a, b, c in rows]
        relevant = [r for r in res if r.klass in RELEVANT]
        matched = [r for r in relevant if r.product]
        no_src = [r for r in relevant if r.extra.get("no_eol_source")]
        report[f"L{level}"] = {
            "classes": dict(collections.Counter(r.klass for r in res)),
            "relevant": len(relevant),
            "with_eol_data": len(matched),
            "known_without_eol_source": len(no_src),
            "unresolved": len(relevant) - len(matched) - len(no_src),
            "status": dict(collections.Counter(r.status for r in matched)),
        }
        results[level] = res
    return report, results


def write_details(results, outdir, label):
    """Write one TSV per level with the per-entry result (for local review only)."""
    os.makedirs(outdir, exist_ok=True)
    for level, res in results.items():
        with open(os.path.join(outdir, f"{label}_L{level}.tsv"), "w", encoding="utf-8") as f:
            for r in res:
                prod = "no-eol-source" if r.extra.get("no_eol_source") else r.product
                f.write("\t".join(str(x) for x in [r.klass, prod, r.cycle, r.status, r.clean,
                                                   r.entry.name, r.entry.version, r.entry.publisher]) + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--eol", required=True, help="endoflife.date API v1 products/full JSON")
    ap.add_argument("--seed", required=True, help="seed rules JSON")
    ap.add_argument("--platform", default="windows", choices=["windows", "debian"])
    ap.add_argument("--details", help="directory for per-entry TSV output")
    ap.add_argument("lists", nargs="+", help="TSV software lists")
    a = ap.parse_args(argv)
    with open(a.eol, encoding="utf-8") as f:
        index = n.EolIndex(json.load(f)["result"])
    seed = n.load_seed(a.seed)
    rows = [r for path in a.lists for r in load_tsv(path)]
    report, results = summarize(rows, index, seed, a.platform)
    if a.details:
        write_details(results, a.details, "combined")
    json.dump(report, sys.stdout, indent=1)
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
