# Original Drone Mound production redirection

Two fresh original Alien Crossfire processes load unchanged `TRACE520.SAV` in MY2621. The original runs repeat the [measured Gaia's Landing Recycling Tanks purchase and installation](ai-late-recycling-tanks-contract.md) and then advance ordinary rounds through MY2627. The measured capital route includes the original 128-credit full payment and verified installed facility. At the same settled checkpoints, Hive city 26 is The Drone Mound at (23, 5). It queues design 140, Trained Tachyon Speeder, with minerals rising from 42 to 52 over MY2621–2626. The waiting list stays empty.

In the original MY2626 processing round, with faction 2 active, a watched indexed city project store writes Recreation Commons (−6) over design 140 at 52 minerals. The paired Drone Mound production call then enters with Recreation Commons at 52 minerals. The same verified writer stores Hab Complex (−24) at 22 minerals while that production call is active. The call returns 0 with the Hab Complex project and 22 minerals. This trace isolates the two writes and their timing relative to the monitored call. The intermediate project has no separate settled checkpoint. The internal reasons for either change and the mineral calculation remain open.

Design 140 remains in the registry with the same recipe and cost. Its raw flags change from 389 to 261. The original late hardware observer records zero matching entries in the watched allocation and removal routines during the transition. A design 140 field actor is absent at the sampled modal and settled checkpoints. The fresh endpoint matches the uninterrupted campaign's subject, including the Hive's acquisition of Photon/Wave Mechanics and next target Doctrine: Flexibility. Other native world differences are preserved. The real MY2627 Gaian Crèche protest and Drone Riots dialogs open after the observed Hive changes. The measured Proceed focus keeps the sampled paused world unchanged before OK.

The route retains all seven native faction slots, cities, actor tiles and project queues. The original map, capital controls and unrest dialogs use top-left 1024×768 viewport rectangles and measured inputs. The Drone Mound is outside the monitored Gaian view. Original saves, game assets, screenshots and watched instruction addresses stay private.

## Re-record

Use the pinned original, Wine and Windows Python observer and the owner-only save and receipts named in the case.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/ai-hive-tachyon-switch.json \
  --command "python3 tools/behavior-tests/state_trace/ai_hive_tachyon_switch_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --inputs $SMAC_PRIVATE_TACHYON_SWITCH_INPUTS --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output $SMAC_PRIVATE_ARCHIVE --repeat 2 --jobs 1 --timeout 600
```
