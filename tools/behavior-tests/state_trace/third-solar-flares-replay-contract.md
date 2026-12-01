# Original TRACE660 Solar Flares replay

[Case](cases/third-solar-flares-replay.json) · [Observation](observations/smacx-gog-2.0-third-solar-flares-replay.json)

The original Alien Crossfire save is `TRACE660.SAV`, a 236992-byte
save at native turn 661, MY2761. Its SHA-256 is
`25bc529f101f85715018387c470ae7dfd99b9edd7e5e408c3be15ba95ae65925`.
The recording binds the bytes to the sealed original Save receipt and
native world. Two fresh Wine 11.20 sessions use the original 1024×768
Load selector and date summary. The save follows the original third
Solar Flares announcement and research selection. The replay starts on
the settled MY2761 map after those actions.

## Observed stored energy

The fresh original reads flare word 1 at loaded MY2761, 2 at
settled MY2762, and 0 at settled MY2763. The 46 city slots retain
their owners and coordinates through these samples. Each city's
energy readback also agrees with the sealed uninterrupted value at
the corresponding date.

| Stored city energy | MY2761 | MY2762 | MY2763 |
| --- | ---: | ---: | ---: |
| Children of Earth, Gaian slot 45 at (0,38) | 3 | 9 | 3 |
| Hive, 42 bases combined | 118 | 118 | 369 |
| Peacekeepers, three bases combined | 41 | 41 | 132 |

At MY2763, 39 of 42 Hive bases had exactly three times their MY2761
stored energy. For example, Hive-controlled Morgan Industries at
(37,53) had 4, 4, then 18. The sample shows the phase offset and the
specific city readings. The production calculation between samples
remains unobserved.

The fresh Gaian treasury is 225 on the loaded map and 232 and 236
on the following two settled maps. The uninterrupted MY2761 pending
notice shows 223. Both later settled treasuries agree. The fresh
worlds have 139, 142 and 139 native units. The uninterrupted maps
have 139, 142 and 137. The loaded camera targets (32,28).

## Original controls and native scope

The recorder verifies the selected save's painted `TRACE660` stem and
that the fresh world matches the sealed native population, research,
cities and actors. It clicks the original Turn Complete at (890,584)
inside the measured glyph `[839,579,957,589]` for each of the next
two years. Each native date and settled map is measured separately.
The observed comparison covers the fresh MY2761–MY2763 maps and
original histories for the same dates. At MY2761, the uninterrupted
comparison's flare readback is from its pending notice.

The public recording carries native owner and coordinate rows for all
cities and units, the city intake words, all seven treasury values,
viewports and actual input points. Stored city intake and faction
reserves are separate reads. The two fresh original runs match at
all three checkpoints, including their complete private worlds. The
location index yields 564 native map points, 3 camera origins, 2
viewport input points and 27 viewport rectangles. The frame sequences
and exact source save remain private.

```sh
python3 tools/behavior-tests/original_locations.py --match third-solar-flares-replay --kind all
```
