# Original Classic Explore Automatically discovers a Monolith at 800×600

The original Conquer route matches the stock Ironholm Rover's Explore
Automatically command and verifies the declared original RNG seed. The
Rover travels from (26,20) through (26,18) to (28,18) using all
six movement thirds. Operations Director reports a Monolith discovery.
[Original compact Explore Automatically controls](classic-explore-viewport.md)

The original destination tile item word changes from 0x10001000 to
0x10103002. It stays at that value after acknowledging the notice and
reselecting the Rover. The tile panel then paints Monolith at
(28,18). The original has nine units throughout. The Rover retains
Ironholm as home and the campaign shows 91 energy. Reselecting the
Rover clears its measured exploration flag and leaves it on the tile.

| Original element | Measured viewport bounds |
| --- | --- |
| Operations Director title | [316,98,480,108] |
| Monolith discovery text | [357,125,577,137] |
| Notice OK | [153,322,644,342] |
| Monolith tile caption | [147,479,187,486] |

The route measures four matched original command checkpoints and
three new discovery checkpoints that agree in two fresh originals.
The location index returns 36 rectangles and 85 points. Native actor locations
cover all seven faction slots. The record measures the observed tile
item word and tile caption. Later Monolith interactions, upgrades
and native feature bits beyond the measured words remain open.
Viewport coordinates are unscaled top-left half-open pixels. Original
raw frames and saves stay private.

[Declared case](cases/classic-explore-monolith.json) · [Paired original observations](observations/smac-gog-classic-explore-monolith.json) · [Tests](../test_classic_explore_monolith.py)

Run from the repository root using the [original capture dependencies](../README.md#capture-or-compare-with-the-original).

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-explore-monolith.json \
  --command 'python3 tools/behavior-tests/ui/classic_explore_monolith_original.py --assets /path/to/smac-assets --wine /path/to/wine --artifacts /tmp/original-classic-explore-monolith' \
  --output /tmp/smac-gog-classic-explore-monolith.json \
  --repeat 2 --timeout 590 --jobs 1
PYTHONPATH=tools/behavior-tests python3 -m unittest test_classic_explore_monolith
```
