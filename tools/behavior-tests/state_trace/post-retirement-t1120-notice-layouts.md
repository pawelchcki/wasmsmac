# Original MY3211–3221 notice layouts

The [supplemental location record](post-retirement-location-evidence/citizen-gaian-my3221-notice-layouts.json) measures ten Hive Market notices, three Society Grid orbital notices, and the capital nutrient-resource notice in the existing [original campaign](post-retirement-t1120.md). Each frame retains the observed dialog outline, officer title, illustration frame, OK face, and OK glyph in the original 1024×768 viewport. The main campaign preserves the notice text and native world.

Twelve scene frames match their original pre-action frames byte for byte. The MY3212 Market and MY3216 nutrient notices each have separately sourced scene and pre-action layouts. The index links all fourteen original physical OK points to the exact measured pre-action controls using their recorded frame digests. Both copies of the owner evidence produced the same typed layout record. The original campaign archive keeps its existing digest.

To reproject the record from protected original frame files, run the reader from `tools/behavior-tests` using the pinned original observation environment.

```sh
python3 -m state_trace.post_retirement_t1120_notice_layouts \
  --stage-frames "$OWNER_STAGE_FRAMES" --action-frames "$OWNER_ACTION_FRAMES" \
  --out "$NORMALIZED_NOTICE_LAYOUTS"
```
