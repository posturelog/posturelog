# Contributing

Thank you for helping. A few rules:

1. **Developer Certificate of Origin.** Sign off every commit (`git commit -s`). By doing so you certify the [DCO 1.1](https://developercertificate.org/): you wrote the change or have the right to submit it under the project's licenses.
2. **Licenses by directory.** `ids/` Apache-2.0, `data/` and `docs/` CC0-1.0, `core/` and `evidence/` AGPL-3.0-or-later. Your contribution is licensed under the license of the directory it lands in.
3. **No private data.** Never commit real inventories with host names, user names, paths or customer names. Mapping data must describe products, not installations.
4. **Tests.** Every new function comes with a test; `PYTHONPATH=src python3 -m unittest discover -s tests` must pass in `ids/`.
5. **No data copied from share-alike sources** (for example CC-BY-SA vulnerability data) into `data/`; reference such sources at run time instead.
