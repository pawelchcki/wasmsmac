# Original TRACE700 free Recon Speeder production offer

Two fresh original Alien Crossfire processes load the same sealed
`TRACE700.SAV` in MY2801. The original Gaian research targets Fusion
Power, native technology 10. Its stored labs move from 52 to 55, 58
and 61 through ordinary turns. Resplendent Oak (4,38), city slot 46,
keeps Recon Rover project 65 and rises from 18 to 21 minerals.
Children of Earth (0,38), slot 45, retains project −69 and two
minerals. The fresh opening agrees with the sealed initial native
source. The subsequent original replays and uninterrupted campaign
have some different opponent states.

At native turn 705, the Production Chief actually offers to upgrade
all future Recon Rover (2-2-2) production to Recon Speeder
(2-2-2*2) at no cost. Fusion Power is already owned, the research
target reads −1 and stored labs are 63. Native slot 64 is now
Recon Speeder with chassis 1, weapon 1, armor 1, reactor 2, cost
3 and flags 389. The new Laser Infantry slot 68 also has reactor 2.
Old Recon Rover slot 65 is already marked obsolete for Gaia with
native mask 2. Five actual Gaian actors still use old design 65.

The initial original choices are Yes, No and Yes to All. The
first measured No focus preserves the complete native observation.
The actual OK changes only slot 65 flags from 5 to 13 and opens
the same visible free proposal with the default Yes focus again.
The second measured No and OK reach the Chief Engineer notice.
Resplendent Oak keeps project 65, 21 minerals and an empty waiting
queue. All five existing Recon Rovers retain their observed native
identity and positions. Gaia still holds 333 energy credits.

The second reply-through-notice boundary records slot 64 flags
389→133, and slot 65 flags 13→525 and obsolete mask 2→0. It also
records the original Fusion Formers, Fusion Speeder Probe Team,
and Laser Needlejet records in slots 66, 67, and 69. The Chief
Engineer notice announces a Fusion update. Original rows including
Recon Rover and stock Formers still read reactor 1. The case stops
at this notice and preserves its observed OK control.

The uninterrupted original uses measured Yes to All and actual
OK. Its Oak project changes from 65 to 64 with 21 minerals
unchanged and slot 64 flags 389→133. The five standing Recon Rovers
remain design 65. A separate original Operations Director prompt
offers the field upgrade for 150 of 333 energy credits. The
uninterrupted original declines that offer and reaches the same
Chief Engineer notice. At that common boundary, it holds Oak project
64, d65 flags 5 and obsolete mask 2, and the same balance of 333.
The two-No replay reached the Chief Engineer after the second free
offer. The source preserves complete design registries, actor and
city rows, all seven faction balances and other world differences.
It leaves the internal sequencing and causes of these changes open.

Original modal, map, and selection geometry uses physical top-left
1024×768 rectangles with exclusive right and bottom edges. Native
unit, city and camera positions retain their source spaces. Original
assets and private screenshots stay outside the repository.

## Re-record

Supply the pinned expansion runtime and the owner-only TRACE700
and original campaign source receipts named in the case.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/workshop-t700-free-upgrade.json \
  --command "python3 tools/behavior-tests/state_trace/workshop_t700_free_upgrade_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --inputs $SMAC_PRIVATE_T700_INPUTS --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output "$SMAC_PRIVATE_ARCHIVE" --repeat 2 --jobs 1 --timeout 600
```
