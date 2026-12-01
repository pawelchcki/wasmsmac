# Original TRACE530 Rover Formers through its first road

This Alien Crossfire replay begins with the genuine original
`TRACE530.SAV` at native turn 531, MY2631. The 230576-byte save has
SHA-256 `7a6dbbe68c08c49b2f149ee8568bfcb8a447cc98ff9e0e4a297298fd8a67eab3`.
Two fresh pinned originals use separate Wine 11.20 game copies and private
copies of those exact bytes. They load through the original 1024×768 selector
and summary, with an exact native starting-state check. The case pins the
source session, three settled native checkpoints and the original 22-stage
proof and its auxiliary receipts. The published trace records the measured
replay scope. The original assets, saves, frames and full worlds stay private.

[Case](cases/ai-late-rover-formers.json) · [Observation](observations/smacx-gog-2.0-ai-late-rover-formers.json)

## Workshop, production and research

- Open the actual Design Workshop from MY2631. Draft slot 67 starts as a
  Missile Squad. The measured chassis picker offers Speeder at
  `[351, 172, 456, 263]`. Choosing it changes native chassis ID 0 to 1.
  The equipment picker offers Terraforming Unit at `[567, 454, 672, 544]`.
  Selecting it changes native weapon slot 4 to 18. The draft preview becomes
  Rover Formers with a visible Workshop quote of 40 minerals.
- Actual Apply registers Rover Formers at design slot 67 with chassis 1,
  weapon 18, armor 0, reactor 1 and no special ability flags. The prototype
  table reports stored cost 5 and its prototyped flag is already set.
  Original Done returns to the map. Its applied design remains registered.
- Locate and open Gaia's Landing at native tile (19,67). Change and Home show
  the first catalogue page, with 20 measured card frames, title glyph bounds
  and native item IDs out of 22 native options. The fresh original's bounded
  text-pointer reader could not read every unrelated title, so those entries
  carry their native IDs and glyph bounds. The measured Rover Formers title
  is verified against the actual paint and design slot. Its card is
  `[176, 177, 308, 282]`. Pointer selection highlights that card, and OK
  makes native project 67 current with 0 accumulated minerals. The full Hurry
  quote offers 320 against reserves of 487. Its confirmed Spend option
  changes the treasury to 167 and stock to 40. At this checkpoint no
  design-67 unit exists.
- One ordinary Turn Complete reaches native turn 532, MY2632. The real
  **Advanced Military Algorithms** breakthrough is shown with its title and
  OK control. The original native world already contains the new Rover
  Formers at (19,67) and records technology 17 as owned. The original
  research picker shows Progenitor Psych, Superconductor and Doctrine:
  Loyalty. The measured Superconductor card is used, and the next settled
  readback reports research target 7. The new unit is selected at (19,67),
  has movement spent 0 and is owned by Gaian slot 1 with home base slot 0.

## Road and next year

Keypad Right moves the selected original Rover Formers to (21,67).
Movement spent becomes 3. The actual Menu and Terraform cascade exposes
Build Road (1 Turns) at `[140, 101, 491, 121]`, with the command enabled.
Selecting it changes the target's native item word from 537957378 to
537957382 in MY2632. The only bit changed in that word is mask `0x4`.
The original unit now reports movement spent 6 and the selection is cleared.
One further ordinary Turn Complete reaches MY2633, where the road remains
and movement spent resets to 0. The actor roster records the unique Gaian
design-67 unit with home base 0 at (21,67) in native slot 86 before the turn
and slot 85 afterward.

Both fresh replays match across the 25 checkpoints, including the full
seven-faction native worlds, treasuries and the Rover's native record. In
each replay, Build Road changes one unit record and one map tile. All
players, city state, queue entries and directed relationship fields match
across the command. The loaded world matches the uninterrupted campaign.
Compared with that campaign, both replays show two differing unit records
and two map tiles at birth, and six differing unit records and seven map
tiles at the retained-road checkpoint. The full snapshots and comparisons
remain private.

The distributed observation contains the scoped native design, capital,
actor, research and terrain readbacks. The location index returns 454
rectangles and 81 points across the measured route. It ends in MY2633 with
the actor and road recorded as native tile points. Individual sprite and
road pixels, later movement and the movement benefits of the completed road
remain unmeasured.

```sh
python3 tools/behavior-tests/original_locations.py --match ai-late-rover-formers --kind all
```
