# Longitudinal original Alien Crossfire campaign

This procedure records one playable original campaign through consecutive settled mission years. It complements the separately repeated reference cases. Trace receipts here describe the observed run, and the fresh reload check exercises the original Save and Load Game interface.

The campaign uses the pinned original executable with the seven stock factions and a single human Gaian seat at Citizen. It loads the earlier declared 40-by-80 synthetic farm-resource map at reference seed 1. The original custom rules enable directed research. Set Pause at End of Turn in the original Preferences before issuing any Hold order, and clear automatic design when tracing manually authored prototypes. Preferences are part of the save context, so check the observed settings after a reload. Source assets and raw frames stay in private storage.

## Recording and resuming

Create owner-only directories for capture artifacts and saves. Launch `original_campaign_longitudinal.py` with locally configured original assets, Wine, `--artifacts`, and `--saves`. The first original Save Game is taken when native turn 1 settles. `advance N` submits consecutive whole rounds, with a maximum of 20 rounds per command. Continue through original game controls if research, a tutorial, a prototype Gallery, or another modal interrupts the segment. `inspect CHECKPOINT` records a viewport and a companion native snapshot. `key KEY`, `click X Y`, and `double-click X Y` append the actual input to the local action history. After a decision during an unsettled turn, submit `advance 1` to finish recording that pending turn.

The ordinary Turn Complete guard requires one native year per action. Save Game reopens every ten completed turns with a unique filename, compares the settled world before and after the write, and records the save size and SHA-256. `original_campaign_reload.py` uses a separate fresh original process and Load Game, checks the expected saved mission year in the rendered summary, and verifies native map, units, bases and all seven factions against its source checkpoint.

## Observation and verification

Each settled turn contains all seven native faction slots, their technology IDs and current research targets, the live actor and base arrays, their map coordinates and native tile-visibility masks, the full original city queues, faction prototype registry and map grid. A before/after comparison records settled research, queue or faction unit count changes. Runtime slot indices can compact. An observed faction count change alone gives no identity to a lost or newly issued actor. Tactical substeps, AI scores, and the precise order of interleaved faction decisions need separate native observation.

Viewport paint uses half-open `[left, top, right, bottom]` rectangles in 1024 × 768 client pixels with a top-left origin. Native tile `[x, y]` values refer to the original staggered grid. The original map stores tiles where `x + y` is even. `original_campaign_hud.py` associates a settled frame hash and native year with observed HUD paint. `original_campaign_research.py` measures a recorded chooser or breakthrough frame. `original_campaign_measure.py` reads a pinned live Workshop or production picker beside the corresponding private frame. Preserve a nullable body or label when OCR cannot identify it.

Run `original_campaign_verify.py --campaign CAPTURE --saves SAVES --through YEAR` to validate contiguous native years, seven faction slots, the grid, native actor coordinates, registries, city queues and exactly timed save receipts. The asset-free `test_original_campaign_verify` suite exercises continuity, research-target consistency and save integrity. Keep the primary raw frames, original saves, process runtime and any alternate attempts outside the repository. Archive source and normalized receipts separately if independent repeat runs later establish a narrower reproducible case.

## The first 70 completed turns

The [normalized record](original-campaign-observations/citizen-gaian-farm-turn-070.json) binds 71 settled checkpoints from native turn 1/MY2101 through native turn 71/MY2171 to the executable, assets, recorder, map, journal inputs and individual raw checkpoint and viewport hashes. Its SHA-256 is `2ca902212918af77322b688754e5571977489f29cdd3b8e0b987eee0d7ee4f9b`. The original opening save and seven ten-turn Save Game receipts carry the actual saved filenames, native turns, bytes and SHA-256. The private opening reload comparison has SHA-256 `f47ba466261b202dca3e110aa09de18fe275f79aff216a15ea739bd24cab196d`.

The initial Hold under the default preference passed the first checkpoint. The campaign restored `TRACE.SAV` through original Load Game and verified exact native turn, map, players, units and bases. It then enabled Pause at End of Turn and completed the consecutive primary sequence. The first accepted MY2102 checkpoint binds to the measured Turn Complete click following that reload. The original `TRACE010.SAV` and `TRACE050.SAV` also loaded in separate fresh original processes. The MY2151 reload matched native turn, map, players, units, bases, queues, prototypes, terrain, entity locations and every directed relationship. The diplomacy observer's last dialog peer slot read 7 in the source and 0 after loading.

The human selected Applied Physics, Doctrine: Mobility, Industrial Base, Social Psych, Industrial Economics, Doctrine: Flexibility and Ethical Calculus through original measured controls. The first six completed by MY2171. The original Workshop applied Laser Squad in slot 64 and Recon Rover in slot 65. Gaia's Landing finished the two prototypes in MY2124 and MY2156 through regular production. Original controls moved the Laser Squad from `[19, 67]` to `[21, 67]` in MY2124 and the Recon Rover from `[19, 67]` through `[17, 67]` to `[15, 67]` in MY2161. The record carries the native and viewport evidence for these actions. Each rival's research, city projects and settled unit census are recorded by faction and year. Unit-count comparisons establish differences in settled rosters. Identification of underlying orders, combat or allocation substeps requires the corresponding native event observer.

From a checkout with no original assets, run `python3 tools/behavior-tests/state_trace/original_campaign_extract.py validate tools/behavior-tests/state_trace/original-campaign-observations/citizen-gaian-farm-turn-070.json`. The validator checks the pinned recorder, scenario provenance, native year and action order, faction and entity layout, project and research attribution, registry references and Save Game receipt order. Running extraction again from the same raw observations checks projection reproducibility. Independent original playthroughs remain open.

## The first 280 completed turns

The [extended normalized record](original-campaign-observations/citizen-gaian-farm-turn-280.json)
contains all 281 settled worlds from MY2101 through MY2381 and the original
opening save plus 28 ten-turn Save Game receipts. Its SHA-256 is
`072c2ee05739d7ed862cd431161d1c931e39fa16a640aa85da970802a7998415`.
Independent projection from the same raw captures reproduced the file
byte for byte and verified the original 71 early world checkpoints and
eight receipts exactly. All 281 frames have measured Mission Year and
Turn Complete paint. At MY2381, seven factions, eight cities and 47 units
are present. The suite validates fixture provenance and complete actors,
city queues, research, terrain hashes and measured actor and HUD locations.

New Jerusalem, Believer city slot 5 at `(9,13)`, remains at population seven
from MY2377 through MY2381. Its original selected project alternates
Research Hospital and Hab Complex. Its workforce alternates six and seven,
with one Doctor when there are six workers. Stored minerals are 27, 27, 34,
34 and 41. These are settled original values. The native decision order and
causal relation between projects and workforce were outside this record.

A [fresh original Load record](original-campaign-reload-observations/citizen-gaian-farm-reload-280.json)
starts at native turn 1 then restores native turn 281. The original shows the
MY2381 summary and retains the saved world, queues, prototypes, native tiles,
entity positions and relationships. The last-dialog peer changes from 7 to 0.
The normalized receipt includes the measured Load and summary controls with
separate original viewport frame hashes. Its raw private receipt SHA-256 is
`442b83bee94628a5e72c1ee8664c13a604423f6fa284ef294d830290bcebec4b`.

## Continuation through the last ordinary turn

The [append-only continuation](original-campaign-tail-observations/citizen-gaian-farm-tail-498.json)
adds the 218 settled original worlds from MY2382 through MY2599 and the 21
ten-turn save receipts from T290 through T490. Two projections of the same
continuous source reproduced this file byte for byte with SHA-256
`8040076ed1c2fb35fd5f587c3fb7972722a5e319f48da13da857b5748a449388`.
The original T0–T280 worlds and save receipts remain the exact validation
prefix. The [tail validator](original-campaign-tail.md) checks the prefix
before assembling the full 499 settled worlds and 50 save receipts.

All seven faction slots remain observable at MY2599, including the four
inactive slots. Three factions control 30 cities, and the original actor
census contains 82 units including one native unit. Across the 499 settled
years, the original private terrain receipts cover all 798,400 native tile
positions. The normalized tail preserves their per-year digests, the
settled actors and coordinates, faction research, base queues, and
measured Mission Year and Turn Complete paint. The tail ends at the
playable MY2599 map. The original MY2600 retirement has its own modal and
score boundaries.

## Looking up locations

Use the location catalogue to look up original native tiles, viewport bounds,
and the measured camera origin. The returned JSON includes the coordinate
space and the pointer to the underlying observation. Widget rectangles retain
the original local and subtree visibility flags where recorded.

```sh
python3 tools/behavior-tests/original_locations.py --campaigns --checkpoint MY2156 --owner-slot 1 --match 'Recon Rover'
python3 tools/behavior-tests/original_locations.py --campaigns --checkpoint campaign-fifty-map --kind all
```

The extended archive carries the early checkpoints from the same original
campaign. Filter by case to choose a single archive or its separate reload.

```sh
python3 tools/behavior-tests/original_locations.py --campaigns --case citizen-gaian-farm-turn-280 --checkpoint MY2381 --kind all
python3 tools/behavior-tests/original_locations.py --campaigns --case citizen-gaian-farm-tail-498 --checkpoint MY2599 --kind all
python3 tools/behavior-tests/original_locations.py --campaigns --case citizen-gaian-farm-reload-280
```

For every terrain tile, the private grid reader verifies the campaign and
Save Game hashes, then emits original tile locations and the recorded
territory and visibility. It keeps original source files in their owner-only
folders. The original audit through MY2451 verified 351 settled grids with
1,600 tiles each.

```sh
PYTHONPATH=tools/behavior-tests python3 -m state_trace.original_campaign_grid --root /owner/capture --through MY2451 --summary
PYTHONPATH=tools/behavior-tests python3 -m state_trace.original_campaign_grid --root /owner/capture --checkpoint MY2445 --xy 1 53
```

The private event lookup compares consecutive settled receipts. It exposes
city appearances, absences and ownership by native tile, project or waiting
queue changes, and changes to faction alive state, owned research and current
research target. Each row points to its before and after original records.
Optional actor rows show the raw native slot at both moments. Through MY2461,
the original audit observes 730 city, project, faction and research events.

Optional design rows show a registry slot at two settled boundaries and the
recipe or status fields that changed. The original slot block identifies its
faction, with block 0 reserved for shared designs. Through MY2981 the query
found 1,135 changed rows, including 533 in the Hive block. For example, in
MY2932 Hive slot 148 reads ECM Stasis Sentinels with armor 8 and reactor 4.
The previous settled record reads ECM Photon Garrison with armor 4 and
reactor 2. Both rows link to their native source fields.

The research progress event reports changes to each faction's original
accumulated labs, with the research target at each settlement and the
native human-player flag. For example, the Hive keeps target 88 across
MY3040–MY3041 while its original counter rises from 418 to 2,742.
The query preserves decreases as well as increases. Separate event
filters expose research target and technology ownership changes.

```sh
PYTHONPATH=tools/behavior-tests python3 -m state_trace.original_campaign_events --root /owner/capture --checkpoint MY2445 --event city-owner-changed
PYTHONPATH=tools/behavior-tests python3 -m state_trace.original_campaign_events --root /owner/capture --through MY2461 --summary
PYTHONPATH=tools/behavior-tests python3 -m state_trace.original_campaign_events --root /owner/capture --through MY2981 --event raw-design-slot-change
PYTHONPATH=tools/behavior-tests python3 -m state_trace.original_campaign_events --root /owner/capture --checkpoint MY3041 --event faction-research-progress-changed
```
