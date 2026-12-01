# Original Crossfire Hive Pact termination and Cyberethics

The [normalized record](pact-break-campaign-observations/citizen-gaian-my2738-pact-break.json)
retains seven original stages, five distinct native projections, 23 measured
rectangles and four actual clicks. All seven faction slots, native actor and
city coordinates, and three scoped tile rows are preserved.

## Hive Pact

The Hive Noncommittal dialog is native turn 637, modal 1, session 1,
peer 2. Its actual acknowledgment `[511, 469]` is inside
`[182, 459, 840, 479]`. The next Operations Director modal is still
native turn 637, modal 1, session 1, with peer 1. Its actual acknowledgment
`[511, 332]` is inside `[161, 322, 861, 342]`. Both notices belong
to the MY2738 route. The journal's `native_year` records 2737 and
2738 respectively for the two clicks. The archive retains these values
alongside the native clock and route year.

The two bilateral status words change from `[1241513995, 1207959563]`
to `[1241513994, 1207959562]`, clearing bit 0 in each. Of 145 unit rows,
only these two change between the dialog and the notice.

| Hive slot | Design | Origin | Destination | Native order | Movement spent |
| ---: | --- | --- | --- | --- | --- |
| 20 | Tachyon Artillery | [6, 28] | [14, 24] | 24 → 0 | 3 → 3 |
| 109 | Tachyon Squad Mk2 | [12, 32] | [14, 24] | 24 → 0 | 0 → 0 |

Both origin tiles have territory owner 1. The destination has territory
owner 2. The exact OCR includes `BROTHERS NO MOREL”`. The two world
samples bracket the observed moves. They supply no general relocation
rule or intermediate path.

## Later Cyberethics award

The separate research award and chooser are native turn 638. Gaian
target 53 and 87 accumulated labs become owned technology 53, target −1
and 89 labs at the award. The award OK was clicked at `[512, 658]`.
The measured Superstring Theory card at `[791, 206, 970, 587]` was clicked
at `[879, 268]`. The selected and settled stages read target 16 and
zero labs. The latter world is shared across those two stages. The
archive preserves partial and null OCR reads. The later research
transition does not explain the earlier Pact termination.

Native coordinates use the staggered 40×80 `original-map-tile` space.
Paint and click points use `viewport-pixels-top-left` in the
1024×768 frame. Frames without measured rectangles retain their
source hashes. Fresh-load repeat behavior is unmeasured.

## Owner reproduction

From `tools/behavior-tests`, pass the owner-only root containing
`campaign/`. The extractor checks the pinned session, native and
frame receipts, the paint source references and the original journal
inputs. It checks the accepted output hash before creating a new file.

```sh
python3 -B -m state_trace.pact_break_campaign_extract \
  --root /owner/local/original-bundle --out /owner/local/pact-break-normalized.json
```

Accepted SHA-256
`625667dc1c98ae8e8bf345137fafa08dfdb6ba8ba48e062e20f869947a1faf54`.

```sh
python3 -B -m unittest test_pact_break_campaign test_original_campaign_verify
```
