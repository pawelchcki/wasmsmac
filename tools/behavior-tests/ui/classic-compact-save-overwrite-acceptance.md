# Original Classic compact Save overwrite acceptance and fresh Load

Two fresh original Classic sessions agree at physical 800×600. They
create the disposable private `L:\REEF.SAV`, use the ordinary Z key,
and verify the exact owned path again before submitting the second Save.
The original warning identifies that absolute target. The measured
warning OK accepts the overwrite, and the dedicated file bytes change.

| Original element | Measured bounds or point |
| --- | --- |
| `L:\REEF.SAV ALREADY EXISTS. OVERWRITE?` glyph | `[277,125,515,138]` |
| Warning OK face | `[239,149,397,169]` |
| Warning Cancel face | `[401,149,559,169]` |
| Actual warning OK click | `(318,159)` |
| Selected fresh Load filename glyph | `[282,282,338,291]` |
| Actual fresh Load OK click | `(334,560)` |

Bounds are top-left physical viewport pixels with exclusive right and
bottom edges. The accepted [refusal case](classic-compact-save-overwrite-refusal.md)
supplies the exact warning and control witness. The two typed-path samples
establish the target by measured prefix strokes and basename OCR.

| Native camera boundary | Zoom factor | Tile pitch | Target tile | Top-left tile |
| --- | --- | --- | --- | --- |
| First saved map | 0 | 96×48 | (30,20) | (21,11) |
| After Z and before overwrite | 2 | 112×56 | (30,20) | (22,12) |
| Live map after warning OK | 2 | 112×56 | (30,20) | (22,12) |
| Fresh Load of the second file | 0 | 96×48 | (30,20) | (21,11) |

The independent fresh process receives only the byte-verified second
file. Its camera matches the first camera. The changed bytes do not
establish what camera data was serialized or where the live zoom was
lost. The fresh map's local tile coordinates and unit caption are
unavailable in the bounded paint reader, distinct from the native camera.
The guarded projection retains all seven faction slots, six cities, ten
actors, sampled native tiles, waypoints, exploration flags and the
1,152-cell terrain census. Both source saves remain unchanged.

[Exact two-run archive](observations/smac-gog-classic-compact-save-overwrite-acceptance.json) ·
[Case](cases/classic-compact-save-overwrite-acceptance-pilot.json) ·
[Recorder and reproduction command](classic-compact-save-overwrite-acceptance-pilot.md) ·
[Asset-free reference assertions](../test_classic_compact_save_overwrite_acceptance_reference.py)

The normalized archive SHA-256 is
`73ddb23203704e140f7cdbf734628cc9a1e6dac4d1c411b63d5ddf16582cd8b2`.
The original adapter SHA-256 is
`deb90e2480a81319eda21c9777179fcccaf686606d4f7dd4dd8ab6e7d379c8bd`.
