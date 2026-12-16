# Feasibility measurement: Windows software → end-of-life data

Date: December 2026. Tool: `posturelog-ids` v0 (`python -m posturelog_ids.measure`). Reference: endoflife.date API v1 `products/full` (490 products). Only aggregate numbers are published; the software lists stay private.

## Data

| Set | Source | Unique entries |
|---|---|---|
| A | Windows 11 workstation | 367 |
| B | Windows 10 office PC (small practice) | 356 |
| S | two Windows Server 2016 machines, **not used while writing the rules** | 26 |
| U | Windows 11 office PC (small company), **not used while writing the rules** | 56 |

"Relevant" entries = applications, runtimes and drivers (patches, components and built-in Windows apps excluded; they are 56 % of A and B).

## Results

| Level | A | B | S | U |
|---|---|---|---|---|
| relevant entries | 162 | 157 | 24 | 49 |
| L0 naive exact match | 5 (3 %) | 1 (1 %) | 0 (0 %) | 2 (4 %) |
| L1 generic rules | 9 (6 %) | 3 (2 %) | 1 (4 %) | 5 (10 %) |
| L2 + seed rules | 21 (13 %) | 38 (24 %) | 5 (21 %) | 5 (10 %) |
| recognised, no open EOL source | 50 (31 %) | 66 (42 %) | 14 (58 %) | 19 (39 %) |
| unresolved | 91 (56 %) | 53 (34 %) | 5 (21 %) | 25 (51 %) |

No wrong product assignment was found on manual review (one doubtful case).

## What blocks identification

1. **Noise without labels.** More than half of all entries are patches, sub-packages and built-in Windows apps, partly with localised names.
2. **No end-of-life source.** Visual C++ runtimes, 7-Zip, Acrobat Reader, TeamViewer, backup agents and drivers are recognised but have no entry in endoflife.date.
3. **Operating system names.** `Microsoft Windows Server 2016 Standard` and `Microsoft Windows 11 Pro` (build 22631 = 23H2) are not matched by any current rule. On set U this hides the most important finding: Windows 11 23H2 Home/Pro has been out of support since 2025-11-11.
4. **Free-form versions.** Some agents report a build date instead of a version.
5. **Sub-packages counted as products.** One Python installation appears as 11 entries (core, pip, docs, tests, …); 10 of the 25 unresolved entries in set U are such parts.

Linux packages are not affected in the same way: a purl can be derived for every package (Debian 13 container: 215 packages; Fedora 45 workstation: 2 883 packages); the gap is specific to Windows software.
