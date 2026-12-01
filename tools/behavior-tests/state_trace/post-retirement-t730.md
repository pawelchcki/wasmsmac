# Original Crossfire continuation from T720 through T730

The extractor is scoped to 20 stages, all 11 settled maps MY2821–MY2831
with 22 measured HUD glyphs, and both original Save Game receipts. The
intended immutable archive is
`state_trace/post-retirement-campaign-observations/citizen-gaian-my2831.json`.
Its digest and distinct-world count are pending owner extraction.

## Market deadline

The historical market witnesses cover the launch at native 706 and
the verified opening at native 721. Direct subsequent witnesses retain
all seven faction rows and both installed headquarters. The Hive alone
has deadline 726 and stake 1000, with headquarters slot 0 at `[1, 3]`.
The same recorded words appear before the deadline, at the native-726
research modal and settlement, and at recorded boundaries through the
verified native-731 map. The original continued to ordinary ready
states with no economic-ending prompt recorded in this scope. These
observations do not establish why the market fields persist past 726
or whether a rule was disabled.

## Research and stored intakes

At MY2826 native 726 the original awards Applied Relativity (9).
The following five-card chooser receives actual click `[696, 275]`
inside the Advanced Ecological Engineering card `[606, 206, 785, 587]`.
Its imperfect OCR is retained. The selected and settled stages read
target 62 and zero labs.

The direct intake witnesses show flare word 0. Children of Earth's
stored energy is 9 on settled MY2825 and 3 at both the native-726
award and settled MY2826. Nutrients 20 and minerals 2 are unchanged
in these samples. Resplendent Oak's stored energy stays at 1.
The drop is observed ten Mission Years after the original MY2816 Heat
Wave notice. The archived samples do not locate the exact internal
transition or independently establish its cause.

## Supercollider, Secrets and perihelion

The Supercollider authorization carries the MY2828 source stem and
journal year but has direct native turn 727, modal 1. Its actual OK
`[511, 432]` is verified against the measured pending and named RGB
regions. Hive Proletarian Knot (slot 9, `[31, 1]`) has project −82
with zero minerals at authorization and settled MY2828. At settled
MY2831 stock reads 64. Direct registry index 12 is unset at each
of those three measurements.

The Secrets of Alpha Centauri notice has direct native turn 729 and
journal year 2830. The Hive moves from target 64 and 1162 labs at
settled MY2829 to tech 64 owned, target −1 and 1308 labs at the
popup. Actual OK `[511, 352]` reaches the distinct Chief Planetologist
Hercules approaching notice at native 730. There the Hive also owns
55 and has target 54 with 283 labs. The direct original definition
witness names those technologies The Will to Power and Eudaimonia.
The actual Hercules OK `[511, 432]` leads to the named dismissed
edge, followed by canonical MY2830. The notice forecasts native-life
activity. The scope establishes no causal spawn rule.

The verified final map is native turn 731, modal 0, with 47 cities
and 114 units. Hive and Gaians remain alive. Native tiles use the
staggered 40×80 `original-map-tile` space. Measured paint and clicks
use `viewport-pixels-top-left` in the 1024×768 frame. Cold replay is
outside this package.

## Owner reproduction

Run from `tools/behavior-tests` with the owner-only T730 seal.
The extractor checks the pinned manifest and proof, source receipts,
and both saved byte receipts. Owner extraction uses Pillow for the
Supercollider OK region comparison. It creates a new file and prints
its SHA-256.

```sh
python3 -B -m state_trace.post_retirement_t730_extract \
  --root /owner/local/retirement-continuation-730-seal --out /owner/local/t730.json
```

The normalized archive covers 20 stages, 15 distinct native worlds,
and 53 measured rectangles. Use
`--expected-sha256 b3920b25ca35a9a189b3b3a8e8d653739841f5b0ec547b4f4a3192d87e144611`
to check a fresh reproduction.

```sh
python3 -B -m unittest test_post_retirement_t730 test_original_campaign_verify
```
