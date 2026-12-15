# Feasibility measurement: Windows software → end-of-life data

Date: December 2026. Tool: `posturelog-ids` v0 (`python -m posturelog_ids.measure`). Reference: endoflife.date API v1 `products/full` (490 products). Only aggregate numbers are published; the software lists stay private.

## Data

| Set | Source | Unique entries |
|---|---|---|
| A | Windows 11 workstation | 367 |
| B | Windows 10 office PC (small practice) | 356 |
| S | two Windows Server 2016 machines, **not used while writing the rules** | 26 |

"Relevant" entries = applications, runtimes and drivers (patches, components and built-in Windows apps excluded; they are 56 % of A and B).

## Results

| Level | A | B | S |
|---|---|---|---|
| relevant entries | 162 | 157 | 24 |
| L0 naive exact match | 5 (3 %) | 1 (1 %) | 0 (0 %) |
| L1 generic rules | 9 (6 %) | 3 (2 %) | 1 (4 %) |
| L2 + seed rules | 21 (13 %) | 38 (24 %) | 5 (21 %) |
| recognised, no open EOL source | 50 (31 %) | 66 (42 %) | 14 (58 %) |
| unresolved | 91 (56 %) | 53 (34 %) | 5 (21 %) |

No wrong product assignment was found on manual review (one doubtful case).

## What blocks identification

1. **Noise without labels.** More than half of all entries are patches, sub-packages and built-in Windows apps, partly with localised names.
2. **No end-of-life source.** Visual C++ runtimes, 7-Zip, Acrobat Reader, TeamViewer, backup agents and drivers are recognised but have no entry in endoflife.date.
3. **Operating system names.** `Microsoft Windows Server 2016 Standard` is not matched by any current rule.
4. **Free-form versions.** Some agents report a build date instead of a version.

Debian packages are not affected in the same way: a purl can be derived for every package; the gap is specific to Windows software.
