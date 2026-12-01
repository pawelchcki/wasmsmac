# Original Classic compact build announcement after Save Cancel

Two fresh original Classic sessions agree at the bounded v3 checkpoints on
a physical 800×600 viewport. The runs start with the verified Bunker 118
MY2170 Scout Patrol build announcement after M and open the original Save
selector with Ctrl+S. They click the measured Cancel face once. They send
no filename input and do not click Save OK.

| Original control | Measured face bounds | Input point |
| --- | --- | --- |
| Save Cancel | `[401,320,548,340]` | `(474,330)` |
| M after Cancel | `[511,418,531,438]` | `(521,428)` |

The exact first-map checkpoint verifies that the selector has cleared, the
M face is available, and the Bunker build caption is unverified at that
boundary. The separate [first-map variability record](classic-compact-save-cancel-first-map-variants.md)
preserves three earlier individual status-row arrays with their measured
bounds and hashes. The v3 exact first-map checkpoint has no status-row
array. Each session preserves the complete original first-map reading
privately.

The complete post-M checkpoint agrees between the two runs. M repaints
the original build caption at the measured baseline bounds.

| Verified post-M caption | Measured glyph bounds |
| --- | --- |
| GOVERNOR OF BUNKER 118 BUILDS SCOUT | `[293,420,492,429]` |
| PATROL. | `[293,434,326,443]` |

Coordinates are top-left physical viewport pixels with exclusive right and
bottom edges. The complete post-M sample has no measured tooltip. The
caption reader matches both lines and bounds. The generic status-band
comparison is unavailable in this record.

The native camera target stays at (30,20). The guarded observations keep
all seven faction slots, six cities, ten actors, sampled tile state,
waypoints, exploration flags and the 1,152-cell terrain census. The private
save inventory retains TRACE.SAV and two existing autosaves with their
original bytes. The capture measures paint at the named boundaries.
Message storage and transition timing remain open.

[Exact two-run archive](observations/smac-gog-classic-compact-message-save-cancel.json) ·
[Case](cases/classic-compact-message-save-cancel-pilot.json) ·
[Recorder and private run handoff](classic-compact-message-save-cancel-pilot.md) ·
[Asset-free reference assertions](../test_classic_compact_message_save_cancel_reference.py)

The normalized archive SHA-256 is
`97c3a07b4a8175e32be1633e38e7540d7c1f07f15cbd93da0f3c909a1a1663b0`.
The original adapter SHA-256 is
`e52a0ab29a4ba2e4a7863b2801594c536073499d8e19267220b05664653caa01`.
