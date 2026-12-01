# Original Classic compact build announcement after warm Save

Two independent Classic 800×600 sessions match exactly through Save OK and
a measured M click in the same original process. The
[normalized observation](observations/smac-gog-classic-compact-message-warm-save.json)
has SHA-256 `2859a59095b67bd5144736534308b29d5b3d0ea82e54812ebf40c9a800dec7b2`.
The original adapter SHA-256 is
`f1e6d8cb755caea546597baa29b82a80470116effa45a96690574c01ad9ff40a`.

At MY2170 the original Bunker 118 build announcement paints two lines
before Save. Save OK at (325,330) returns to a map with faction information,
including the Colonel Santiago line. The first subsequent M click at
(521,428) repaints the same build caption and bounds.

| Warm after-M caption | Physical 800×600 glyph bounds |
| --- | --- |
| GOVERNOR OF BUNKER 118 BUILDS SCOUT | `[293,420,492,429]` |
| PATROL. | `[293,434,326,443]` |

Bounds are top-left and half-open. The warm after-M sample has no measured
tooltip. The caption-specific reader verifies the two lines and their
bounds. The generic status-band comparison is unavailable in this record.
The guarded projection retains all seven faction slots, six cities, ten
units, unit paths, exploration flags, and the 1,152-cell terrain census.
Native camera target stays at (30,20). The private save and source bytes
are guarded.

The earlier [fresh Load route](classic-compact-message-save-load-pilot.md)
records empty sampled status rows both on the initial loaded map and after
M in a new original process. These are warm and cold paint observations.
They leave message storage, queue layout and the point at which the state
changes open. An earlier warm attempt was rejected privately at saved-map
for a settled paint difference. The accepted repeat pair produced no
mismatch diagnostic.

[Case](cases/classic-compact-message-warm-save-pilot.json) ·
[Recorder and private run handoff](classic-compact-message-warm-save-pilot.md) ·
[Asset-free reference checks](../test_classic_compact_message_warm_save_reference.py)
