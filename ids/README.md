# posturelog-ids

Maps installed software to product identifiers and end-of-life data.

Input: program name, version and publisher as reported by the Windows registry (Uninstall keys), GLPI-Agent or a Debian package list.
Output: class (application, runtime, driver, patch, component, built-in), endoflife.date product and release cycle, status (`eol`, `supported`, `unknown`), and for Debian a purl.

Levels: `L0` exact name, `L1` generic cleaning rules, `L2` plus seed rules from [`../data/seed_rules.json`](../data/seed_rules.json).

Status: feasibility prototype (v0). Planned: rules as a documented data format, purl and CPE output for Windows software, CycloneDX export, GLPI adapter.

License: Apache-2.0.
