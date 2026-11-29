# Original Classic compact Workshop tooltips

[Case](cases/classic-workshop-compact-tooltips.json) · [Original observations](observations/smac-gog-classic-workshop-compact-tooltips.json)

The original GOG Classic `terran.exe` runs at physical 800×600. Each repeat
creates a fresh original Conquer save and loads its identical copy in a
separate process. The route opens Bunker 118 in MY2169, opens City Change,
and enters the Design Workshop on the stock Scout Patrol project.

The pointer moves onto the actual original controls. Each hover checkpoint
samples seven frames, beginning at least 210 ms after the pointer move
and separated by at least 180 ms. The absence checks inspect every
sampled frame. A present tooltip must agree in frame position and glyph
paint across the final two samples. The recorder also verifies the
physical X11 pointer position and stable painted captions. Tooltip
onset and intervening animation between captures remain unmeasured.

| Original action | Observed result |
| --- | --- |
| Hover inside the root Chassis, Weapon and Shielding cards | The Workshop title and status stay fixed and the sampled frames contain no separate tooltip. |
| Move directly across Apply, Done and Cancel | Three one-line tips replace one another. Apply's tip measures `[57, 307, 310, 321]`. Done's tip measures `[119, 333, 247, 347]` and overlaps Apply. Cancel's tip measures `[561, 333, 669, 347]` and overlaps Retire. The hovered button's focus paint is visible. |
| Move off the action controls | The tip is absent throughout the sampled window. |
| Open Weapon and hover Laser, an unlabeled cell, and Colony Module | The focus fill follows the pointer to the actual cells, including the unlabeled cell. Each exposed cell's bound is measured. The sampled frames contain no separate tooltip at those positions. |
| Select Colony Module | Workshop paints the 27-mineral Colony Pod draft. The root Equipment card still has no sampled tip. Cancel shows the same frame and glyphs as in the stock Scout view. |
| Click Cancel in place while its tip is visible | The pointer remains at `[617, 358]`. The actual original production chooser returns with Scout Patrol focused, and the original tooltip is absent in all seven samples. Reopening shows the stock Scout, with no tip in the neutral sample. |

Geometry uses viewport pixels from the upper-left with exclusive right
and bottom edges. The target rectangle comes from the preceding settled
surface with a clear view of the control. Each tooltip border, glyph and
painted hover fill is measured on the actual hover frame. The previous
Workshop stock-commit pilot briefly captured a tooltip over the returned
chooser on a different entry sequence. The defined in-place click here
checks the sampled steady dismissal boundary.

All six native bases and nine units, the actor roster for every faction,
and original map fields exported by the Classic reader agree with the
fresh source throughout. Bunker 118's project stays Scout Patrol, with
zero stored minerals and an empty queue. The draft and cost come from
painted observations. Classic internal draft allocation, audio, and
unexercised card positions remain open for further tracing. Raw images
and original saves stay private.

Two fresh runs agreed across three title and Load checkpoints and 21
gameplay checkpoints. The record indexes 683 viewport rectangles, 14
pointer coordinates, and 378 native map-tile points. Wine 11.20 and
Tesseract 5.5.2 were used for recording.

Run the asset-free checks with
`python -m unittest discover -s tools/behavior-tests -p test_classic_workshop_compact_tooltips.py`.
