# Original Classic first-map paint variance after Save Cancel

The [sanitized variant fixture](observations/smac-gog-classic-compact-save-cancel-first-map-variants.json)
preserves three directly observed 800×600 Classic first-map samples. It is
an instability witness. The files are byte-identical to the supplied
sanitized artifact with SHA-256
`8e60a6bd9a7fbbe87287b5acbcfc29c920af92457b36dd45a24fa5e01ecf0b20`.

| Original sample | Sampled status rows | Bunker build lines |
| --- | --- | --- |
| First v1 session | Five, ending in Planetary Council Votes | Unverified |
| Second v1 session | The first four measured rows | Unverified |
| v2 session | Empty array | Unverified |

The first two arrays share identical measured glyph bounds and hashes for
their first four rows. The fixture retains the original OCR labels,
including the faction line as read. All three samples record Cancel face
`[401,320,548,340]` and actual click `(474,330)`. Bounds are half-open
top-left physical viewport pixels. An empty array describes the sampled
text paint only.

The v1 exact pair was rejected at the first returned map. The two v1
post-M samples matched completely and repainted the Bunker 118 build
announcement. The v2 run stopped before M when its first map fell outside
the four-row guard. The [v3 pilot](classic-compact-message-save-cancel-pilot.md)
keeps the complete first-map paint private per session and compares the
qualified first-map boundary plus the complete post-M checkpoint. These
three observations establish variation. Timing and other possible first-map
paint remain open.
