# Original Crossfire T880–T890

This continuation preserves eleven settled worlds from MY2981 through
MY2991 and 26 named original stages. The normalized archive includes
all seven faction slots, native actor and city locations, queue and
project records, structured city intake, original viewport geometry,
and both Save Game receipts.

The original Sky Hydroponics Lab is item 65, option 20, at the measured
card [176,393,308,498]. The card shows 95 turns and +1 Nutrient ALL BASES.
The actual card and OK clicks change the capital project from −69 to
−65 and preserve its one mineral. The original hurry quote is 380
from 928. Full payment leaves 548 energy and 96 minerals on the same
native year, with all 41 stored city intakes and all 35 Satellite Summary
readings unchanged.

The native 882 completion notice has project −65 with one mineral.
The distinct original Proceed and OK inputs precede settled project
−69 with one mineral. Only Gaia’s Sky counter changes to one at the
first post-launch survey. The green numeral measures [368,126,373,135].
The Gaian Transmitter remains at one through T890. Each surveyed counter
exports only the original column, OCR, bounds, and ink RGB, including the
counter copies embedded in the audit. The original report wording remains
attributed to measured paint.

Children of Earth and Resplendent Oak stored nutrients read 20 and 17
before payment, after payment, and at completion pending. The first
settlement and final samples read 21 and 18. Their stored energy remains
4 and 3. These are native stored values at the recorded boundaries.

At native 888, the original Monopole Magnets award adds tech 18 and
paints the Build Mag Tube text for Formers. The original
Nanominiaturization card [421,206,600,587] is clicked at [510,278].
The selected native target is 42 with six labs. At native 890 the
original Hercules notice recurs, 80 native years after the separately
recorded T810 onset. The prior, pending, and settled neutral counts
are 6, 10, and 7 across the recorded notice boundaries.

The final native 891 map has 41 cities and 246 units, with no pending
modal. The final research targets and labs are Gaian 42 and 33 and
Hive 88 and 3695. All 36 journal inputs are retained. The eight Turn
Complete inputs with matching canonical pre-input stages have geometry
links. The two Turn Complete inputs after report closes retain their
journal coordinates without borrowing geometry from a different frame.

Run from `tools/behavior-tests`. The output is a new normalized file outside
the owner seal. The extractor prints its SHA-256 and accepts
`--expected-sha256` after independent pinning.

```sh
python3 -m state_trace.post_retirement_t890_extract --root "$T890_SEAL" --out "$NORMALIZED_JSON"
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_post_retirement_t890
```

The expected public archive path is
`state_trace/post-retirement-campaign-observations/citizen-gaian-my2991.json`.
Save890 has 241096 bytes and SHA-256
`5859448029fbeabcb71d4c57f9a2e0305bb521d2282943c65a340b3c5c48a9ab`.
Two independent owner extractions produced normalized SHA-256
`7f0e662f70bf45ac8e159b966344c688adee640403bdc32362e8576e7e12eb01`.
The owner extraction also matched the original perihelion OK button crop
across the two sealed source frames.
