# Mapping data

`seed_rules.json`: 22 pattern rules used by `posturelog-ids` level L2. Each rule has a regular expression (`match`, optionally on the raw name with `"on": "raw"`, optionally restricted by `publisher`), a `class`, and optionally an endoflife.date `product` and a `cycle` template. `"product": "-"` marks a recognised product without an open end-of-life source.

Planned: an open, versioned mapping dataset `DisplayName + publisher + version → purl / CPE / endoflife.date`, with a contribution process and upstream contributions to endoflife.date and purl-spec.

License: CC0-1.0 (public domain dedication). Attribution is appreciated but not required.
