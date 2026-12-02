# Original Classic Former automation and routes

The pinned GOG Classic `terran.exe` is observed in a physical 1024×768
viewport. Each case starts a fresh original process with a declared
40×80 flat arid map, seed 1 and a stock Gaian Former from the private
faction starting declaration. Tube cases add Monopole Magnets. The fungus
case adds one Xenofungus tile at (39,53). The recorder preserves all seven
faction rosters and reserves, active actors, bases, camera and the digest of
the 1,600-tile census at each checkpoint. Full tile rows and original
screenshots remain private.

The original begins with an independent Scout and an independent Former
at Gaia's Landing (36,52). Hold leaves the Scout in place and selects
Former slot 1. The actual Action menu's enabled Set Home Base row
`[140,212,418,232]` changes the Former’s native home from −1 to 0.
A genuine southeast move reaches (37,53). The worker is active and has
zero movement spent again at the settled MY2102 checkpoint. It then
receives the original measured Terraform command for its case.

## Comparable observations

Automatic Roads and Automatic Tubes both reach the original Operations
Director no-more-connections notice. Each spends 3 movement thirds while
leaving the Former's tile, order, work, waypoints and all terrain records
unchanged. The actual OK closes the notice and clears the active selection
in this same year. This matches the bounded one-city outcome observed in
[Alien Crossfire automation](gaian-former-automation-contract.md).

Automatic Sensors starts native order 13 with work 2 and accumulates
work 4 then 6 while the worker remains at (37,53). The first settled MY2105
boundary contains its Sensor Array and order 0. Automatic Fungus Removal
initially moves the worker east to the sampled Xenofungus, then uses order
14 with work 2, 4 and 6 through settled MY2105. The Xenofungus remains
present. Autoimprove Home Base builds its initial Road at (37,53)
immediately, moves to (37,51) in MY2103 and adds that tile's Road in MY2104.
It reaches (38,52) by MY2105. Fully Automate also builds the initial Road,
then passes through Gaia's Landing in MY2103 and adds a Road at (36,50)
in MY2105. These two broader modes take different routes within the same
Classic fixture.

The corresponding Crossfire cases also observe Sensor Array completion,
fungus progress and distinct broad automation routes. Classic activation
and cancellation after automated work and positive automatic connections
between cities remain outside this pack.

Construct Road To and Construct Tube To both open the original map
destination picker. Read-only Classic camera fields project (39,53) to the
click at (672,336). The actual click binds order 27 or 28 to that native
waypoint and builds a Road immediately at (37,53). Road To adds its
destination Road in MY2104 and clears order 27 at the first settled MY2105
boundary. Tube To adds its first Mag Tube at (37,53) in settled MY2105 and
moves to the requested tile with order 28 still active in MY2106.

The ordinary MY2105 continuation samples the genuine Confirm Research
Priorities interruption separately. Explore is initially checked. The
recorder clicks the independently measured OK without changing a priority
and waits for the native year and returned world to settle. The active
modal and the settled readback therefore remain distinct records.

[Alien Crossfire construction routes](gaian-former-work-and-routes.md)
record the same two order codes and their separately sampled follow-up.
The edition fixtures have different native starting coordinates and
different original research interruption histories. These comparisons
describe the sampled commands and their actual outcomes.

## Evidence and reproduction

[Cases](cases/classic-former-automation.json) ·
[Recorder](classic_former_automation_original.py) ·
[Common original Classic fixture](classic_former_original.py) ·
[Original observations](observations/smac-gog-classic-former-automation.json) ·
[Asset-free verifier](../test_classic_former_automation_reference.py)

The eight cases contain 117 checkpoints. Each partition is generated with
`compare.py record --repeat 2 --jobs 2` and independently started games.
The four two-case partitions use the same executable, pinned OCR model and
source fingerprint. `combine_observations.py` combines the verified
partitions without changing any result.

Run the recorded-case verifier without original assets.

```sh
python3 -m unittest discover -s tools/behavior-tests -p test_classic_former_automation_reference.py -v
```
