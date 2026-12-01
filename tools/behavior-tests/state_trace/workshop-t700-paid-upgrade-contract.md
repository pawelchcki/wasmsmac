# Original TRACE700 paid Recon Speeder field upgrade

Two fresh original Alien Crossfire processes load the same sealed
`TRACE700.SAV`. Each reproduces the already recorded five opening
checkpoints through the original MY2805 free Production Chief proposal.
The opening is linked to the frozen two-No reference by archive digest.

The real Yes to All and OK switch Resplendent Oak (4,38), native city
46, from Recon Rover project 65 to Recon Speeder project 64. Its
21 minerals and empty waiting queue stay in place. Children of Earth
(0,38), city 45, retains its project, stock and queue. Original
registry slot 64 retains the Fusion recipe and its flags change
389→133. The five standing units still use design 65.

The actual Operations Director offers a separate upgrade of the
standing Recon Rovers for 150 of the available 333 energy credits.
The original default is No. Clicking the measured Yes row changes
the painted focus while the native world and reserves stay identical.
The actual original OK leads to the Chief Engineer notice. Gaia has
183 energy credits and every other faction keeps its prior reserve.

The five original native actor slots 42–46 now contain design 64,
Recon Speeder, rather than design 65, Recon Rover. Each retains owner
1, tile (0,38), home slot −1, order 2, movement spent zero, damage
and work. Their model IDs and names are the only sampled native unit
fields that change. Every other actor, city, project, queue and tile
location is retained across the paid confirmation.

At the same reply-through-notice boundary, original design slot 65
contains Laser Needlejet with reactor 2. Fusion Formers and Fusion
Speeder Probe Team appear at slots 66 and 67. The original source
that accepts the free production switch and declines the paid offer
retains Recon Rover in design slot 65, fields the same older units
and shows Laser Needlejet in slot 69. These are native registry and
actor comparisons across the observed boundary. They leave the
internal ordering and slot allocation criteria open.

The five focal checkpoints retain both original choices, complete
native design registries, actor and city positions for all seven
factions, and relevant painted control and text bounds. Physical
rectangles are 1024×768 viewport pixels with exclusive right and
bottom edges. Private original saves and screenshots stay outside
the repository. The replay stops at the Chief Engineer notice.

## Re-record

Supply the pinned expansion runtime and owner-only TRACE700 source
files declared in the earlier free-upgrade case.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/workshop-t700-paid-upgrade.json \
  --command "python3 tools/behavior-tests/state_trace/workshop_t700_paid_upgrade_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --inputs $SMAC_PRIVATE_T700_INPUTS --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output "$SMAC_PRIVATE_ARCHIVE" --repeat 2 --jobs 1 --timeout 600
```
