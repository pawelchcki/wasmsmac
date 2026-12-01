# Original Crossfire Planetary Datalinks and Morgan Industries

The [normalized record](datalinks-capture-campaign-observations/citizen-gaian-my2746-datalinks-and-capture.json)
contains four distinct native worlds, six measured viewport rectangles
and two actual acknowledgment clicks from one continuous original
campaign. Each world preserves all seven faction slots and native city,
actor and queue positions.

| Observed boundary | Native turn | Modal | Hive slot 0 project / minerals | Morgan Industries owner / population / project |
| --- | ---: | ---: | --- | --- |
| MY2745 settled | 645 | 0 | −81 / 293 | 7 / 15 / 449 |
| MY2746 Datalinks completion | 645 | 1 | −81 / 1 | 7 / 15 / 449 |
| MY2746 seizure notice | 645 | 1 | 145 / 2 | 2 / 14 / 148 |
| MY2746 settled | 646 | 0 | 145 / 2 | 2 / 14 / 148 |

Direct project registry readbacks at completion and settled MY2746
show Planetary Datalinks at index 11 assigned to Hive city slot 0 at
`[1, 3]`. The preceding settled map and the seizure notice have no
direct registry witness.

Morgan Industries remains city slot 1 at `[37, 53]`. Its territory
changes from owner 7 to 2 across the two modals. The tile has no native
unit at completion. Hive Tachyon Squad Mk2, slot 89, is present at the
seizure notice and in the settled map. The original mechanism of
conquest is unobserved between the notices.

The completion OK at `[182, 488, 840, 508]` was clicked at
`[511, 498]`, with journal native year 2745. The seizure OK at
`[182, 422, 840, 442]` was clicked at `[511, 432]`, with journal
native year 2746. The raw OCR retains `NETFLASH |THE`.

For each modal, the OCR sample and the named original frame have
different whole-image hashes. The extractor converts both to RGB and
requires byte equality separately within the measured notice and OK
regions. The archive retains both frame hashes and the RGB crop hashes.
Equality is scoped to these four regions. Paint and inputs use
`viewport-pixels-top-left` in the 1024×768 frame. Native positions use
the staggered 40×80 `original-map-tile` space.

## Owner reproduction

From `tools/behavior-tests`, pass the owner-only root containing
`campaign/`. The owner extractor uses Pillow to compare the original
RGB regions. It verifies the pinned session, frame and native receipts,
both direct project witnesses, and the accepted output hash before
creating a new file.

```sh
python3 -B -m state_trace.datalinks_capture_campaign_extract \
  --root /owner/local/original-bundle --out /owner/local/datalinks-capture.json
```

Accepted SHA-256
`4c766f08b89eeb72c36e26204cc79a1a3bd02fa3649d53a24a85ca0d7cd0844f`.

```sh
python3 -B -m unittest test_datalinks_capture_campaign test_original_campaign_verify
```
