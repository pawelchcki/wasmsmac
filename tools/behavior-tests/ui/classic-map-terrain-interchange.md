# Original Classic compact map export, edit and reload

The original Classic Load Map command restored the selected terrain at
`(27,19)` and cleared all six cities and all nine units from the live
Conquer game. It kept the editor open and the game at MY2169. The original
Cancel left the live Road edit and all actors in place.

## Original action sequence

Each capture starts from its own original-generated private Conquer save.
The loaded native world matches the frozen Classic Road brush case. In the
physical 800×600 editor, the recorder opens Save Map and types the explicit
private Windows filename `C:\TRCMAPS\TRCLOC.MP`. The disposable Wine
prefix aliases this directory to its own game copy's Maps directory and
uses a private Windows Desktop.

The original Road tool and existing Single Square brush change only tile
`(27,19)`. The original tile pane shows Road after the cursor moves east
and back. Canceling Load Map retains the edit. Confirming the next original
Load Map selects the same private file and restores the selected tile's
previous terrain. The native counts reach zero for cities and units.
Bunker 118's painted map caption disappears. The editor exports the
reloaded map to `C:\TRCMAPS\TRCLOC2.MP`.

[Case](cases/classic-map-terrain-interchange.json) ·
[Frozen Road brush](classic-terrain-brush-viewport.md) ·
[Prior wide map file trace](classic-map-file.md) ·
[Recorder](classic_map_terrain_interchange_original.py) ·
[Exact observation](observations/smac-gog-classic-map-terrain-interchange.json)

## Original tile records and locations

Each original file has format version 5, 48×48 native dimensions, 1,152
staggered tile records of 44 bytes, and 53,477 total bytes. The entire
50,688-byte tile payload matches the native snapshot at its respective
export. Native table locations are independent from physical widget
rectangles.

- The Road edit changes 14 bytes on one tile. It sets the primary Road
  flag and updates the seven accompanying native item words.
- Confirmed Load clears raw tile byte 4 on 116 tiles and the base/unit
  occupancy flags on 11 tiles. Those are the only differences in the
  full loaded tile array relative to the original export. The restored
  terrain removes the Road, and the original source file stays byte-for-byte
  intact. Both subsequent file exports stay private.
- The six city slots, nine actor slots, seven faction rosters, native tile
  samples and affected positions are captured around the action. The 116
  affected native locations are indexed by staggered coordinates and byte
  offsets.

| Original compact element | Measured physical bounds |
| --- | --- |
| Windows filename field | `[98,208,322,229]` |
| Visible Load Map selector | `[242,0,558,374]` |
| Selected Load filename | `[254,300,323,309]` |
| Load OK | `[252,320,398,340]` |
| Load Cancel | `[401,320,548,340]` |
| Road label after editing | `[147,479,170,486]` |

The compact selector extends above the display. Its title is clipped,
while the six file rows, filename selection and both footer controls
remain visible. The filename selection is measured independently of the
blinking caret. The trace covers the original private save and reload of
this fixed map. The meaning of raw byte 4, other map types, invalid files,
and loading a map through a separate original process remain unmeasured.
