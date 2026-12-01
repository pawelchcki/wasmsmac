# Original TRACE680 Colony Pod trip and Resplendent Oak founding

[Case](cases/children-of-earth-second-city.json) · [Observation](observations/smacx-gog-2.0-children-of-earth-second-city.json)

The original Alien Crossfire save is `TRACE680.SAV`, a 238516-byte
save at native turn 681, MY2781. Its SHA-256 is
`b6164076f1c1313924f69cb3af24a105ff02335ac5c9950a90665d9a36ef2e51`.
The recording binds the bytes to the sealed original Save receipt and
native world. Two fresh Wine 11.20 sessions use the original 1024×768
Load selector and date summary. Each original session then plays the
measured route through MY2783.

## Locate the city and activate one Pod

The fresh original loads Children of Earth at (0,38), with one
population-7 Gaian city and eight Gaian units on its tile. Two are
Colony Pods with home slot −1. The fresh camera targets (16,60), while
the uninterrupted source camera targeted (14,58).

The click at (800,657) inside the original World Map hit area
`[780,599,1019,718]` moves the native camera to (3,39). A click at
(384,288) opens Children of Earth in Base Control. Escape returns the
map camera to (0,38), top-left tile (29,25). The actual right-click
at (528,312) opens the city context menu. The **Activate Units Here**
row measures `[529,333,782,353]`; its actual input is (620,343).

The resulting original unit chooser paints two Colony Pod rows, five
Recon Rover rows, one Formers row, and OK and Cancel. The recorder
selects the first Colony Pod row and uses the original OK. Native
slot 85 becomes active on (0,38), with home −1 and no movement spent.

## Two ordinary moves and founding

| Original checkpoint | Native turn | Pod tile | Movement spent | Native selection |
| --- | ---: | --- | ---: | --- |
| Pod activated | 681 | (0,38) | 0 | Slot 85 |
| First `KP_Right` | 681 | (2,38) | 3 | None |
| First Turn Complete settled | 682 | (2,38) | 0 | Slot 84 |
| Second `KP_Right` | 682 | (4,38) | 3 | None |
| Second Turn Complete settled | 683 | (4,38) | 0 | Slot 82 |

Both measured Turn Complete clicks are at (890,584). The uninterrupted
run selected slot 83 after the last turn. Active slot, design, home,
location and spent movement establish which Pod the original selects
at each checkpoint. The original unit slots can change over a turn.
The second settled year is verified through the native clock.

With the Pod active at (4,38), the original B key opens naming. The
field's OCR reads `RESPLENDENT OAL`. The following original notice,
city title, and native name confirm **Resplendent Oak**. The unchanged
suggested name is accepted with (390,344). During the Chief Librarian
notice, city slot 46 already exists at (4,38), with owner 1,
population 1, one worker, project 65, and zero stock. The Gaian roster
has one fewer Colony Pod. The other city remains at (0,38).

The measured original OK `[182,422,840,442]` opens Resplendent Oak in
Base Control, where the title measures `[377,590,648,614]`. Escape
returns to the same MY2783 map with both cities. The replay ends there.

## Evidence scope

The trace locates the actual viewport controls, both city names, the
native camera, the route tiles, the Gaian cities and units, and the
seven faction rosters. Complete native worlds, all seven treasuries,
and the original captures remain private. Both fresh originals
match at all 16 checkpoints, including their complete private
worlds and treasuries. Faction-wide city and unit counts match the
uninterrupted route at the compared boundaries. The native tile
records differ in 15 places in MY2782 and 35 in MY2783. The location
index yields 242 native tile points, 16 camera origins, 4 viewport
input points and 140 rectangles. The new city's next ordinary turn
and later growth remain outside this trace.

```sh
python3 tools/behavior-tests/original_locations.py --match children-of-earth-second-city --kind all
```
