# Children of Earth Heat Wave

Two fresh runs of the pinned GOG Alien Crossfire original under Wine 11.20 use the same 235,668-byte TRACE710.SAV from native turn 711 / MY2811. The source receipt, session and uninterrupted-campaign seal are bound by SHA-256 in the [fixture](cases/children-of-earth-heat-wave.json). The [observation](observations/smacx-gog-2.0-children-of-earth-heat-wave.json) records nine matching checkpoints from the independent reloads at 1024×768.

The game loads the actual save through the original file picker and repeats the [Recon Speeder deployment](recon-speeder-deployment-contract.md) from Resplendent Oak (4,38) to (6,38). The original `h` input changes the selected unit from order 0 to Hold (order 2) and clears the active selection. Five ordinary Turn Complete clicks at (890,584), inside the measured label [839,579,957,589], reach MY2816. The Speeder remains at (6,38) with home slot 46, even as its native unit slot changes during upkeep.

## Observed MY2816 transition

| Sample | Native clock | Modal | Children of Earth (0,38) | Resplendent Oak (4,38) | Global flare word |
| --- | ---: | ---: | ---: | ---: | ---: |
| Settled MY2815 | 715 | 0 | 3 | 1 | 0 |
| Heat Wave notice | 716 | 1 | 3 | 1 | 0 |
| First sampled map after OK | 716 | 0 | 9 | 1 | 0 |
| Settled MY2816 | 716 | 0 | 9 | 1 | 0 |

The table shows native stored city energy intake. All 47 city owner/location rows remain the same across these four samples. Only Children of Earth changes its stored nutrient, mineral or energy intake between the notice and settled sample. The first sampled map after OK and settled sample have matching native world, all-city intake and treasury readbacks.

The original Chief Planetologist notice names Children of Earth and reports +1 energy in every square for the next 10 years. The title occupies [430,266,590,276], message [389,293,827,308], duration [389,313,484,328] and OK button [182,422,840,442]. The actual acknowledgment is at (511,432). Bounds use top-left viewport pixels. Map samples also record the mission year and Turn Complete paint, native camera target (4,38), top-left tile (33,25) and 96×48 tile pitch.

## Independent reload and uninterrupted comparison

The sealed uninterrupted run supplies direct native intake readbacks for the notice and settled world. At both comparable checkpoints all 47 owners and tiles match the fresh runs, and 46 cities match all three intake fields. Hive Morgan Industries at (37,53) has stored intake (29,10,6) in the uninterrupted run and (22,6,4) in the fresh runs. At settlement the fresh runs have 103 native actors and the uninterrupted run has 104. Hive treasury is 603 fresh and 636 uninterrupted at the notice and settlement.

Private raw captures preserve every native faction, city, actor and terrain location at all nine selected checkpoints, along with seven treasuries, camera and the original frame for each sample. The public observation provides the 47 city coordinates and intake triples, faction actor/city counts, watched unit, original controls and recorded input points. Coverage ends at the settled MY2816 map. The trace measures stored intake at sampled boundaries and the notice’s reported duration. Tile-by-tile yield calculation, exact internal update order, later years and expiry remain unobserved by this case.
