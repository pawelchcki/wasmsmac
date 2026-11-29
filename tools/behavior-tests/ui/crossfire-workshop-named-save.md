# Original Alien Crossfire compact named-design Save and cold Load

The [case](cases/crossfire-workshop-named-save.json) replays the pinned
[compact Ray Scout authoring route](crossfire-workshop-named-done-cancel.md)
through Workshop Done at physical 800×600. The seed-1 Gaian opening
uses the same arid map and private Applied Physics, Industrial Base and
100-credit source fixture. The authoring inputs install Ray Scout in
native slot 66. Gaia's Landing is still producing Colony Pod with 13
stored minerals and an empty waiting queue.

| Original action | Observed result |
| --- | --- |
| Ctrl+S, type RAYTRACE.SAV, and press Return | The original Save selector selects “Deirdre of the Gaians, 2101.SAV” in the filename field. Typing replaces it. The game writes the private RAYTRACE.SAV file. |
| Ctrl+Q, Down, and Return | The original Quit prompt begins focused on the negative response. Down focuses the affirmative response. Confirming it exits the first game process with status 1. |
| Launch the same original executable and select Load Game | A distinct process opens on the title. Load selects RAYTRACE.SAV in the file list and highlights its text in the filename field. The handler verifies that the original-written file still contains the same bytes. |
| Accept the filename and dismiss the summary | The original summary displays Citizen, Lady Deirdre of the Gaians and MY2101. The saved original world and Ray Scout recipe are already present behind that summary. OK returns to the restored map. |
| Reopen Workshop and City Change | Workshop opens on empty draft slot 67. Selecting the restored roster card displays Ray Scout's full name and recipe in slot 66. City Change still offers Ray Scout first at three turns and 2-1-1. Focusing it and pressing Escape preserves Colony Pod. |

The [recording](observations/smacx-gog-2.0-crossfire-workshop-named-save.json)
contains 19 checkpoints across two matching original runs. It retains
all seven factions, units, city projects and queues, treasuries, active
designs and map selection at all sampled world checkpoints. The original
save bytes are checked after the restart and after the restored UI route.

| Measured element | Physical viewport bounds |
| --- | --- |
| Save default name selection | `[254, 297, 432, 312]` |
| Typed Save filename | `[255, 300, 342, 309]` |
| Affirmative Quit focus | `[153, 272, 644, 291]` |
| Cold title Load Game | `[557, 339, 665, 351]` |
| Selected Load file row | `[256, 278, 561, 294]` |
| Load field text selection | `[263, 527, 356, 541]` |
| Load summary OK | `[174, 383, 397, 403]` |
| Restored Ray Scout roster card | `[223, 538, 270, 588]` |
| Restored Ray Scout production card | `[64, 4, 196, 109]` |

Right and bottom edges are exclusive. The Save title sits above the
viewport. Optical recognition reads the compact filename's final V as
Y in the tested paint. The recorder checks one matching glyph mask
across the typed field, selected Load row and selected Load field, then
checks the exact original-written filename on disk. The exploratory
Load frame extended the selection's right and bottom bounds by one
pixel each. Both recorded runs have the reported selection bounds and
matching text glyphs. The case covers the
single named unbuilt design and one cold Load selection. Overwrite,
canceling Load, and subsequent turns remain open. Screenshots stay in
private capture directories. Cleanup removes each temporary game
installation and its save after verification.

## Re-record

Use the original installation, Wine, Windows Python helper and private
audio dependencies from the [compact cold Load case](crossfire-compact-save-restart.md).

```sh
PYTHONPATH=tools/behavior-tests \
GLSMAC_CONTEXT_BOOTSTRAP_LOCK=/tmp/wasmsmac-original-capture-wine.lock \
  python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/crossfire-workshop-named-save.json \
  --command 'python3 tools/behavior-tests/ui/crossfire_workshop_named_save_original.py --assets /path/to/original --wine /path/to/wine --artifacts /tmp/smac-compact-workshop-named-save-raw' \
  --output /tmp/smac-compact-workshop-named-save.json --repeat 2 --jobs 1 --timeout 600
python3 -m unittest discover -s tools/behavior-tests -p 'test_crossfire_workshop_named_save.py'
```
