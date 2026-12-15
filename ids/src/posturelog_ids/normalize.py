# SPDX-FileCopyrightText: 2026 Alex Sokolov
# SPDX-License-Identifier: Apache-2.0
"""PostureLog normalizer v0 (feasibility prototype).

Maps installed Windows programs (DisplayName, version, publisher as reported by
the registry or GLPI) and Debian packages to an endoflife.date product and
release cycle.

Levels:
  L0  naive: lower-cased name, exact match against endoflife.date
  L1  generic rules: strip version, architecture, language, publisher prefix
  L2  L1 + seed rules (data/seed_rules.json): class and product per pattern
"""
import json
import re
from dataclasses import dataclass, field

ARCH_LANG = r"x64|x86|x86_64|amd64|arm64|arm|64-bit|32-bit|64bit|32bit|edition|de|de-de|en-us|enu|deutsch|german|english|mui"
_PAREN_NOISE = re.compile(r"\((?:\s*(?:%s)\s*)+\)" % ARCH_LANG)
_PAREN_ANY_NOISE = re.compile(r"\((?:remove only|install only|tm|r)\)")
_VERSIONISH = re.compile(r"\bv?\d+(?:\.\d+)+[a-z]?\d*\b")
_DATE = re.compile(r"\b\d{2}/\d{2}/\d{4}\b")
_WORD_NOISE = re.compile(r"\b(?:%s|version)\b" % ARCH_LANG)
_GUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$|-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")


def decode_escapes(text):
    """Decode \\xNN sequences (latin-1) as found in MySQL exports."""
    if text is None:
        return ""
    return re.sub(r"\\x([0-9a-fA-F]{2})", lambda m: chr(int(m.group(1), 16)), text)


def clean_name(name, version=""):
    """Normal form of a program name: lower case, no version, architecture or language."""
    s = decode_escapes(name).lower()
    s = s.replace("®", "").replace("™", "").replace("(r)", "").replace("(tm)", "")
    if version:
        v = decode_escapes(version).lower().strip()
        if len(v) >= 3:
            s = s.replace(v, " ")
    s = _DATE.sub(" ", s)
    s = _PAREN_NOISE.sub(" ", s)
    s = _PAREN_ANY_NOISE.sub(" ", s)
    s = _VERSIONISH.sub(" ", s)
    s = re.sub(r"\(\s*\)", " ", s)
    s = _WORD_NOISE.sub(" ", s)
    s = re.sub(r"[\s\-_,:]+$", "", s)
    s = re.sub(r"\s+-\s+", " ", s)
    s = re.sub(r"[\"']", "", s)
    return re.sub(r"\s+", " ", s).strip(" -_,")


def classify_generic(name):
    """Coarse class without product knowledge: patch, component or app."""
    raw = decode_escapes(name)
    low = raw.lower()
    if re.fullmatch(r"kb\d{6,8}", low) or re.search(r"\(kb\d+\)|security update|hotfix|update for", low):
        return "patch"
    if _GUID.search(low):
        return "component"
    return "app"


@dataclass
class Entry:
    name: str
    version: str = ""
    publisher: str = ""
    platform: str = "windows"  # windows | debian


@dataclass
class Result:
    entry: Entry
    clean: str
    klass: str
    product: str = None
    cycle: str = None
    status: str = None  # eol | supported | unknown
    rule: str = None
    extra: dict = field(default_factory=dict)


class EolIndex:
    """Lookup index over the endoflife.date product list (API v1, products/full)."""

    def __init__(self, products):
        self.products = {p["name"]: p for p in products}
        self.keys = {}
        self.deb = {}
        for p in products:
            slug = p["name"]
            for k in [slug, slug.replace("-", " "), (p.get("label") or "").lower()]:
                self._add(k, slug)
            for a in p.get("aliases") or []:
                self._add(a, slug)
                self._add(a.replace("-", " "), slug)
            for ident in p.get("identifiers") or []:
                if ident["type"] == "cpe":
                    parts = ident["id"].replace("cpe:/", "cpe:2.3:").split(":")
                    if len(parts) >= 5:
                        vendor, prod = parts[3], parts[4]
                        self._add(prod.replace("_", " "), slug)
                        self._add(f"{vendor} {prod}".replace("_", " "), slug)
                elif ident["type"] == "purl" and ident["id"].startswith("pkg:deb/debian/"):
                    self.deb[ident["id"].split("/")[-1].split("@")[0]] = slug

    def _add(self, key, slug):
        key = key.strip().lower()
        if key and key not in self.keys:
            self.keys[key] = slug

    def lookup(self, key):
        return self.keys.get(key.strip().lower())


def strip_publisher(clean, publisher):
    """Remove a leading publisher name ('mozilla firefox' -> 'firefox')."""
    pub = decode_escapes(publisher).lower()
    first = re.split(r"[\s,.]+", pub.strip())[0] if pub.strip() else ""
    for prefix in {first, "microsoft", "oracle", "adobe", "google"}:
        if prefix and clean.startswith(prefix + " "):
            return clean[len(prefix) + 1:]
    return clean


def _version_parts(v):
    return re.findall(r"\d+", v or "")


def resolve_cycle(product, version):
    """Map a version to a release cycle; return (cycle, status).

    Exact matches on 'a.b.c', 'a.b' or 'a' first. Otherwise cycles with
    sub-releases ('12.0-sp3'): eol if all of them are EOL, else unknown.
    """
    if not product:
        return None, None
    releases = product.get("releases") or []
    names = {r["name"]: r for r in releases}
    parts = _version_parts(version)
    for n in range(min(len(parts), 3), 0, -1):
        cand = ".".join(parts[:n])
        if cand in names:
            r = names[cand]
            return cand, "eol" if r.get("isEol") else "supported"
    for n in range(min(len(parts), 2), 0, -1):
        cand = ".".join(parts[:n])
        sub = [r for r in releases if r["name"].startswith(cand + "-")]
        if sub:
            if all(r.get("isEol") for r in sub):
                return cand + "-*", "eol"
            return cand + "-*", "unknown"
    return None, "unknown"


def load_seed(path):
    with open(path, encoding="utf-8") as f:
        rules = json.load(f)
    for r in rules:
        r["_re"] = re.compile(r["match"])
        r["_pub"] = re.compile(r["publisher"]) if r.get("publisher") else None
    return rules


def apply_seed(clean, publisher, rules, raw=None):
    """First matching rule. Field 'on': 'raw' matches the original (lower-cased) name."""
    pub = decode_escapes(publisher).lower()
    for r in rules:
        m = r["_re"].search(raw if r.get("on") == "raw" and raw is not None else clean)
        if m and (r["_pub"] is None or r["_pub"].search(pub)):
            return r, m
    return None, None


def normalize(entry, index, level=1, seed=None):
    """Main entry point. level 0, 1 or 2 (see module docstring)."""
    if entry.platform == "debian":
        return _normalize_deb(entry, index)
    clean = clean_name(entry.name, entry.version)
    res = Result(entry=entry, clean=clean, klass=classify_generic(entry.name))
    if level == 0:
        res.clean = decode_escapes(entry.name).lower().strip()
        res.product = index.lookup(res.clean)
    else:
        if res.klass != "app":
            return res
        if level >= 2 and seed:
            raw = decode_escapes(entry.name).lower()
            rule, m = apply_seed(clean, entry.publisher, seed, raw)
            if rule:
                res.rule = rule["match"]
                res.klass = rule.get("class", "app")
                res.product = rule.get("product")
                if res.product and res.product != "-" and rule.get("cycle"):
                    res.cycle, res.status = resolve_cycle(index.products[res.product], m.expand(rule["cycle"]))
                    return res
                if res.klass in ("patch", "component", "inbox") and not res.product:
                    return res
                if res.product == "-":
                    res.product = None
                    res.extra["no_eol_source"] = True
                    return res
        if res.product is None and res.rule is None:
            res.product = index.lookup(clean) or index.lookup(strip_publisher(clean, entry.publisher))
    if res.product:
        res.cycle, res.status = resolve_cycle(index.products[res.product], entry.version)
    return res


def deb_purl(name, version, distro="debian"):
    """purl for a Debian package (without qualifiers)."""
    from urllib.parse import quote
    return f"pkg:deb/{distro}/{quote(name)}@{quote(version, safe='')}"


def _normalize_deb(entry, index):
    res = Result(entry=entry, clean=entry.name, klass="app")
    res.extra["purl"] = deb_purl(entry.name, entry.version)
    slug = index.deb.get(entry.name)
    if slug:
        res.product = slug
        ver = re.sub(r"^\d+:", "", entry.version)
        res.cycle, res.status = resolve_cycle(index.products[slug], ver)
    elif entry.name == "base-files":
        res.product = "debian"
        major = _version_parts(entry.version)[:1]
        res.cycle, res.status = resolve_cycle(index.products["debian"], ".".join(major))
    return res
