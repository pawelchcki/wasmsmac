# Original Classic continuation through turn 240

The same original Classic process starts this slice at the [verified post-save road order on MY2331](classic-rival-colony-cadence-turn-230.md). The native handoff matches the field observer’s last sample with no input between observers. The slice records 11 settled maps, 35 physical 1024×768 checkpoints and 34 actual inputs. Each settled map accounts for the complete sampled seven-faction and neutral location rosters.

## Road completion across the original pending turn

| Original checkpoint | Tile `(67,59)` item word | Road bit | Rover order | Movement spent |
| --- | ---: | --- | ---: | ---: |
| MY2331 after ordering Build Road | 1052674 | Clear | 9 | 6 |
| Pending MY2332, Sunspots notice open | 1052674 | Clear | 9 | 6 |
| Settled MY2332 after original OK | 1052678 | Set | 0 | 6 |
| Settled MY2333 | 1052678 | Set | 0 | 0 |
| Settled MY2341 after Save | 1052678 | Set | 0 | 0 |

The genuine Operations Director notice says sunspot activity has ended and communications have been restored. The actual sole OK at `[182,422,840,442]` is acknowledged at `[511,432]`. This supplies two measured native samples around original turn settlement. The observed data bound the road installation to this interval. The notice’s internal ordering relative to the terraforming processing and the internal work counter remain unmeasured.

Rover Formers design 68 remains at `(67,59)` with owner 1, home 0 and damage 0. The native runtime slot is 58 at the pending and first settled road checkpoints and 53 at MY2341. These are sampled array positions. Every target tile checkpoint carries the direct original 44-byte row digest, offset 105292, contour 3, item word and faction item words. The road bit remains set at every later sampled checkpoint. Gaia’s Landing `(67,57)` keeps active design 68, 11 minerals and an empty waiting queue in every settled sample.

## Original rival and saved boundaries

Hive Manufacturing Warrens `(75,31)` first appears on MY2337 with owner 2, population 1, Plasma Garrison 130 and minerals 10. It remains at the same native site through MY2341, when its sampled project is 132 and stock 0. Believer Blessed Saviour `(29,39)` first appears on MY2341 with owner 6, population 1, Plasma Garrison 391 and minerals 10. The Word of God `(67,69)` remains sampled through MY2337 and is absent on MY2338. This slice does not have a dedicated notice or event order for that disappearance.

The same original saves `RIVALTAN.SAV` at turn 240, painted MY2341, through actual OK `[364,502,510,522]`. The output is 299,496 bytes with SHA-256 `d5f0534a6b6a37a1a537fca471c3094afda50f86643f04c68712e8aa80d02c0e`. All 23 entering cadence saves remain byte-identical. The original returns to the map with 30 cities and 113 actors including neutrals and an invariant measured native state across Save. Raw frames and save bytes remain owner-private.

[Original observation](original-campaign-observations/classic-rival-colony-cadence-continue-turn-240.json) · [Asset-free verifier](../test_classic_rival_colony_turn_240_reference.py)
