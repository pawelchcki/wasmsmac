# Original Classic compact Show Fog of War

Two fresh original Classic sessions load the same recorded Conquer setup
into 800×600 viewports. Ctrl+M opens Map Preferences. The Show Fog of War
checkbox at `[307,14,323,30]` starts unchecked. The trace clicks it, applies
it with the original OK, and opens Preferences again to verify the check
and its painted bounds at `[306,13,324,31]`.
It then switches it off, applies the change, and verifies the state again.

Turning fog on changes 11 of the 20 sampled rectangles in the upper 144
viewport rows. Switching fog off restores the original sampled RGB hashes.
The recorded camera and scenario state stay fixed. The sample region covers
three native row pitches and stops above transient paint seen in earlier
private captures. The trace stores RGB hashes and physical bounds. The
remainder of the map frame and cold-restart preference persistence remain
open.

[Cases](cases/classic-compact-fog.json) ·
[Recorder](classic_compact_fog_original.py) ·
[Original observations](observations/smac-gog-classic-compact-fog.json) ·
[Asset-free checks](../test_classic_compact_fog.py)
