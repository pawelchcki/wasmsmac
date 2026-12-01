# Original Sunspot disruption and recovered Commlink

The original Alien Crossfire campaign displays an Operations Director notice
on native turn 379/MY2479. It announces Sunspot activity and warns that
Commlink may be disabled for up to 20 turns. The real OK is at
`[182, 422, 840, 442]`.

On MY2481 the list opens and paints `5. LAL` with its row text at
`[897, 441, 980, 448]`. Original clicks at `[923, 444]` and `[909, 444]`
leave the row visible, keep the native session and modal at zero, and retain
the entire all-faction world. The measured Commlink toggle closes the list.
These are the two observed inputs at that date. Other targets and the internal
communications timer remain outside this capture.

The original restoration notice appears at native 395/MY2495, 16 mission
years after the disruption notice. On the later MY2501 settled map, the same
Commlink opening and `[923, 444]` input on the identically placed Lal row
start a real session, set modal and session to one, and use faction slot 7.
The greeting is Belligerent. Lal asks for aid against Morgan and the player
confirms the original default refusal. The player acknowledges the later
reply and Free Market comment, confirms the visible End discussion option,
and returns with modal and session both zero.

That reply changes the two directed Gaian–Peacekeeper status words from
`0xc800000a` to `0xc880000a`. Every other native actor, faction, terrain,
queue, design and relationship field remains equal within the same-year
restored route. The meaning of the changed bit remains open. The record keeps
the affected and restored worlds at their separately observed native years.
The native field named `commlink` is zero throughout these bounded stages,
including frames with a painted list. Native session and visible geometry
remain separately recorded.

Fifteen stages retain original source hashes, every actual click, all seven
factions and native actors, both actual save attestations, and measured
headings, menus, choice focus and buttons. Tile coordinates use the original
staggered `[x, y]` grid. Paint uses unscaled half-open rectangles from the
top left of the original 1024×768 client. The private source material stays
owner-only.

```sh
python3 tools/behavior-tests/state_trace/sunspot_campaign_record.py validate \
  tools/behavior-tests/state_trace/sunspot-campaign-observations/citizen-gaian-sunspot-commlink.json
python3 -m unittest discover -s tools/behavior-tests -p test_sunspot_campaign_record.py -q
```
