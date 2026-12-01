# Original campaign Lal map barter and Treaty

The pinned original Alien Crossfire campaign reached MY2301 with seven stock
factions. On this settled turn the Gaian player opened Commlink, hailed Lal and
accepted his offer of a map of Believing territory in exchange for Industrial
Economics. The same confirmation already shows the next offer, a Treaty of
Friendship. The player accepted, acknowledged the original Humanitarian
Initiatives response and Commerce tutorial, saw Lal's Free Market comment and
closed the discussion from its further-business list.

The 11 same-year checkpoints contain every faction, 8 cities and 44 units with
native owners, staggered map-tile coordinates, production queues, prototype
registry, and directed diplomacy rows. Painted rectangles are half-open client
pixels from the top left of the original 1024×768 viewport. The trace measures
Lal's Commlink glyph, the actual choices and highlight, the acknowledgment
buttons and the restored Commlink glyph. Action receipts preserve exact click
locations independently from visible glyph bounds. The recorder and normalized
worlds are fingerprinted along with the pinned executable, source game save,
private original frame/checkpoint sources, and painted-element receipt.

Industrial Economics ID45 enters only Lal's technology ownership when the
barter is acknowledged. His research target stays 53 and his stock stays 188
at that boundary. The following MY2302 settlement detects ID45 as a newly
owned advance from the previous-year trade. On MY2305 he acquires the distinct
technology ID53 and the native target switches to 22. The observation preserves
the in-dialogue barter attribution independently from the settled acquisition
counter.

The trade changes only the visibility field in the 1,600-tile grid. It adds
the human mask value 2 to 1,091 tiles and the Peacekeeper mask value 128 to nine
other tiles. There are no removed mask bits. Five same-window prototype flag
changes are retained in the registries. Design components, treasuries, actors
and queues stay fixed. The meaning of the changed prototype flags remains open.
The two directed status words are `0xc801000c` before barter, `0xc901000c`
while the Treaty is offered, and `0xc900020e` on acceptance and same-year exit.
MY2302 and the later city display read `0xc900000e` in both directions. The
meaning of individual high bits is outside this observation.

At MY2321 the original Base Locator's Zoom opens Gaia's Landing at native
city slot 0, tile `[19, 67]`. Its painted Commerce panel lists Peacekeepers
`+0` and `Treaty (they get +1)`. These are displayed values. The amount of
energy actually received by the other faction and the engine's city commerce
calculation remain unmeasured. No exercise of an elected Governor power is
established by these diplomatic stages.

The record follows a single consecutive original campaign. The public JSON
contains normalized observations and hashes. Original screenshots, saves,
journals and paint source receipts remain owner-only. Use the asset-free
validator and tests from the repository root.

```sh
python3 tools/behavior-tests/state_trace/lal_barter_campaign_record.py validate \
  tools/behavior-tests/state_trace/lal-barter-campaign-observations/citizen-gaian-lal-barter.json
python3 -m unittest discover -s tools/behavior-tests -p test_lal_barter_campaign_record.py -q
```
