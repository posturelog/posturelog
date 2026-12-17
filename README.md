# PostureLog

**Signed, dated proof of your IT security posture. Open source, runs offline.**

PostureLog is an open-source service for your own network. It records which devices and programs exist, flags what is outdated or vulnerable, and turns the result into a signed, dated report that non-experts can hand to an auditor.

> Status: **early prototype.** Only the identification core (`ids/`) contains working code today. Everything else is planned.

## Why

Small regulated organisations (medical and dental practices, law firms, small companies under NIS2) must keep an inventory of their hardware and software and must know which software no longer gets security updates. In practice this is done by hand in spreadsheets, or not at all.

The hardest technical part is not collecting the inventory (GLPI-Agent and osquery do that well). It is **identifying** what was collected: a Windows program appears as a free-text registry `DisplayName` such as `Microsoft .NET Host FX Resolver - 6.0.13 (x64)`. There is no open, shared mapping from these names to stable identifiers such as [purl](https://github.com/package-url/purl-spec), CPE or an [endoflife.date](https://endoflife.date) product. Every tool builds its own rules, tied to that tool.

## Repository layout

| Directory | What | License |
|---|---|---|
| [`ids/`](ids/) | `posturelog-ids`: normalizer library and CLI, installed software → product, cycle, end-of-life status | Apache-2.0 |
| [`data/`](data/) | open mapping data: seed rules (later: the mapping dataset) | CC0-1.0 |
| [`core/`](core/) | service: collection via GLPI, assessment, reports (planned) | AGPL-3.0-or-later |
| [`evidence/`](evidence/) | signed evidence bundles, hash chain, `posturelog verify` (planned) | AGPL-3.0-or-later |
| [`docs/`](docs/) | measurements and design notes | CC0-1.0 |

The identification core and the data are deliberately permissive, so that other tools (inventory, SBOM and vulnerability scanners) can use them.

## First measurement

The prototype normalizer was run on real Windows software lists (only aggregate numbers are published, see [docs/feasibility.md](docs/feasibility.md)):

| Approach | Share of relevant entries mapped to a product with end-of-life data |
|---|---|
| naive exact name match | 0 – 4 % |
| generic cleaning rules | 2 – 10 % |
| + 22 seed rules | 13 – 24 % |
| same seed rules on unseen devices (2 servers / 1 office PC) | 21 % / 10 % |

A further 31 – 58 % of entries are recognised products for which no open end-of-life source exists.

## Quick start (ids)

```sh
cd ids
PYTHONPATH=src python3 -m unittest discover -s tests
curl -sO https://endoflife.date/api/v1/products/full
PYTHONPATH=src python3 -m posturelog_ids.measure --eol full --seed ../data/seed_rules.json my-software.tsv
```

`my-software.tsv` is a tab-separated list with the columns `name`, `version`, `publisher`.

## Contact

- Website: <https://posturelog.org>
- Project: dev@posturelog.org
- Security issues: security@posturelog.org (see [security.txt](https://posturelog.org/.well-known/security.txt))

## Contributing

Contributions are welcome under the license of the directory you change. Please sign off your commits ([DCO](CONTRIBUTING.md)).

## Notes

- This project is written with the help of an AI assistant (Claude).
- Licensing follows the [REUSE](https://reuse.software) specification; see `REUSE.toml` and `LICENSES/`.
