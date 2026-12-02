# Original Crossfire continuation MY3241–MY3251

This primary continuation spans original native turns 1141–1151. The frozen
T1140 archive supplies the first verified world and the preceding Save Game
confirmation. The two journal windows overlap by 254 rows. The current action
map supplies 256 journal rows and 141 observed physical inputs, including ten
Turn Complete actions and the actual TRACE1150 confirmation at [437,512].
The previous confirmation stays on the seam. The current named filename
and its controls are measured on the named frame. The actual pre-click frame
has a separate digest. The measured OK and Cancel panels, both labels, and
filename ink match exactly in the actual pre-click regions. The filename
field has a separate caret difference.

The projection retains eleven full settled worlds with original native actor
and city locations, queues, design registry, all seven research and faction
rows, and terrain digests. Pending notices retain the source hashes, native
clock and owner census, and a normalized-world digest. Viewport bounds are
top-left half-open original pixels at 1024×768. Native coordinates remain
original staggered map tiles. Final native turn 1151 has 37 cities and 2048
actors. The two settled count sequences return from 2044 and 2043 to 2048.
They establish sampled counts, with individual causes and engine limits
unmeasured.

The second solar notice and five ordinary intake observations retain their
own phases. Four original Satellite Surveys retain 140 glyph rectangles and
the measured report rules and controls. The reported Hive defense readbacks
keep the audit's interpretation separately from OCR, including `OO` and
`37137`. The 82 launch notices remain distinct under `audit.orbital`, with
actual controls and source/activation digests. The display-year counts are
22, 35, 23 and 2. Readable names are notice text. Independent native builder
bindings were unavailable. The historical MY3230 approach and current
MY3250 recession have separate original receipts, twenty observed years apart.
The three approach text lines and OK region match the actual original pre-ACK
frame. That action is a historical reference outside the T1150 journal.
Routine market notices preserve both HQs, all seven native channels and
original paint. Routine riot stages retain exact pre-click frames and
points. The [measured Riot layout supplement](post-retirement-t1150-riot-layouts.md) adds
the original control and notice geometry for all twenty frames.

The location index exposes 31,509 points and 440 rectangles. Every current
physical action has its original transport witness. The 131 current clicks
retain exact pre-click frame digests. All 82 launch OK points resolve to
measured controls in their exact frames.

From `tools/behavior-tests`, the owner can project each owner-only sealed
copy independently. Outputs must be outside the seal and must not already
exist. Compare the printed SHA-256 values or supply the first verified value
as `--expected-sha256` for the mirror. The two verified projections match
`5bba62f1377c6b66ec778e9fab81eb927a5f157b6454e701b30d0abd17ec20e4` at
5,968,157 bytes. The extractor guards the 24 MB limit.

```sh
python -m state_trace.post_retirement_t1150_extract --root "$T1150_SEAL" --out "$T1150_OUTPUT"
python -m unittest -v test_post_retirement_t1150
```

For the asset-free typed rehearsal:

```sh
T1150_TYPED_FACTS=/tmp/wasmsmac-t1150-typed-original-facts-dec01.json \
  python -m unittest -v test_post_retirement_t1150
```
