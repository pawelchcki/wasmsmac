# Original Classic Hotseat Commlink at 800×600

Two fresh sequential original sessions reproduce the compact Dogpile opening through the first active Hive map at MY2251. From there the Hive opens an original local human-to-human Communications Link with Colonel Santiago. The case uses a physical 800×600 display and stays on the Hive's first turn. [Compact Dogpile opening](classic-hotseat-dogpile-viewport.md)

| Original input | Original compact result |
| --- | --- |
| Commlink | The contact list at `[667, 208, 796, 357]` shows Santiago and Miriam, both with Vendetta. Council and `Votes: 42` are visible. |
| Santiago | Communications Link displays Vendetta, two portraits, two empty offer panes, and eleven trade, diplomacy and response controls. Both portraits say Negotiating. |
| Give Energy → type `10` → Cancel | The numeric popup starts with selected `0`. Typing `10` paints its draft at `[269, 293, 281, 304]`. Cancel restores the two empty offer panes. |
| Give Energy → type `10` → OK | The reopened field starts at zero again. OK adds a pending **10 Energy** at `[268, 77, 326, 91]` under Yang. Santiago's pane still shows No Offers. |
| Decline Offer | Yang's portrait changes to red **Decline** at `[86, 236, 140, 247]`. Santiago still shows Negotiating, and Yang's pending 10 Energy remains visible. |
| End Transmission → reopen → End Transmission | Both returns restore the original active Hive map, at MY2251 and 449 energy. The contact list still shows the same two Vendetta labels. Reopening Santiago preserves the pending offer and Yang's local Decline. |

The 14 checkpoints index 428 viewport rectangles and 2,136 native map points. The record uses half-open viewport rectangles for the contacts, status, portraits, offer panes, controls, numeric selection, and closed map. At each checkpoint, the complete native Dogpile location projection agrees with the earlier first-Hive state across all seven faction slots, 2,048 tiles, 21 bases and 64 units. The projected state includes actor positions and homes. Diplomacy and credits in this case come from the visible original labels. The recipient treasury, completed exchanges, internal relationship flags, withdrawing pending offers, Council activation, and later turns remain open.

[Case](cases/classic-commlink-viewport.json) · [Recorder](classic_commlink_viewport_original.py) · [Original observations](observations/smac-gog-classic-commlink-viewport.json) · [Asset-free tests](../test_classic_commlink_viewport.py)

## Reproduce

Use the pinned original installation, Wine, Xvfb, xdotool, ImageMagick and Tesseract with the repository's [original capture environment](../README.md#capture-or-compare-with-the-original). Source bytes and raw captures stay in private directories.

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-commlink-viewport.json \
  --command 'python3 tools/behavior-tests/ui/classic_commlink_viewport_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/classic-commlink-800-raw' \
  --output /tmp/smac-gog-classic-commlink-viewport.json --timeout 550 --repeat 2 --jobs 1

PYTHONPATH=tools/behavior-tests python3 -m unittest test_classic_commlink_viewport
```
