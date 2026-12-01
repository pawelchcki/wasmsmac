# Original Design Workshop with no Gaian cities

The original Alien Crossfire replay uses a verified copy of `BR636.SAV`
at MY2737. Gaia has zero cities and nine actors at native tile (5,29).
The stack contains three Colony Pods, one Formers and five Recon Rovers.
All nine show native home slot −1. The native active selection is
Colony Pod slot 139. The loaded Workshop roster retains the old Laser
Squad, Recon Rover, Laser Penetrator, Rover Formers and Rover Probe Team.
The source comparison identifies the primary idle diplomacy peer field
7 and the reloaded value 0. Unit home fields come from the live replay.

On the map, the original shows Colony Pod placement advice. Pressing U
opens Design Workshop while the Colony Pod remains selected in native
state. Clicking original roster entries selects Laser Penetrator
(slot 66, 16 minerals), Rover Formers (slot 67, 40 minerals), and Recon
Rover (slot 65, 32 minerals in red). These original choices establish
that the three existing designs are available for examination.

Changing the Recon Rover's Synthmetal armor to Plasma Steel opens a
separate slot 68 draft. The preview reads Plasma Defensive and the
quote is 40 minerals in red. The actual Apply control allocates slot 68
without opening a separate confirmation. The original registry records
Speeder chassis 1, Laser weapon 1, Plasma Steel armor 2, Fission reactor
1, no abilities, stored cost 5 and flags 1. It is unprototyped. The
older designs and all seven faction treasuries are unchanged. The new
entry moves within the painted roster row as the selected slot changes.

Done returns to the original map. The original HUD now shows Colony Pod,
(0-1-1), Independent, Moves: 1 and No Orders. Reopening the Workshop
shows free draft slot 69 and the visible `5. PLASMA` row. Clicking it
reopens registered slot 68 with the same recipe and quote. The final
Done returns to the unchanged cityless stack without advancing the
year. The trace ends before any founding, production or other orders.

The recorded Load dialog, tutorial, map HUD, Workshop roster, Armor
picker and applied controls use physical top-left 1024×768 rectangles
with exclusive right and bottom edges. Camera origins and native
unit/city tiles retain their original spaces. Four checkpoints publish
all factions and native actors. Each original replay also preserves
the complete private world at every checkpoint. Original saves and
raw original screenshots remain private.

## Re-record

Supply the pinned expansion runtime and owner-only source files named
in the case. Each repetition loads a fresh copy.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/workshop-cityless.json \
  --command "python3 tools/behavior-tests/state_trace/workshop_cityless_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --inputs $SMAC_PRIVATE_CITYLESS_INPUTS --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output "$SMAC_PRIVATE_ARCHIVE" --repeat 2 --jobs 1 --timeout 600
```
