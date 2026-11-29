# Original Pirates land Scout Rover at Port Svensgaard

The pinned original GOG Alien Crossfire game uses the accepted Pirates coastal opening and offshore delivery inputs. There are no additional fixture edits. The recorder checks the earlier MY2102 and MY2103 naval worlds, all three offshore delivery checkpoints, all three return checkpoints, and the 80 original native events of the delivery and return. [Naval construction](ai-pirate-naval-contract.md) · [Offshore delivery](ai-pirate-boarded-contract.md) · [Foil return](ai-pirate-delivery-return-contract.md)

During original MY2102, Port Svensgaard at shelf tile `[37,75]` has Scout Patrol project 2. The scoped selector returns Scout Rover design 448 with 13 minerals available. The original queue call receives 448 and returns with that project and 10 minerals. The design table identifies the Rover as land domain 0, chassis 1, weapon 0, armor 0 and reactor 1. The trace measures the mineral change in the queue call. Its internal calculation and project scoring remain open.

During MY2106 the city enters production with Scout Rover 448 and 19 minerals. The selector and queue call retain 448 at 22 minerals. The original compares available stock 22 against required minerals 20 and executes the debit. The allocator receives design 448 and `[37,75]` with two minerals remaining. It appends the Rover in native slot 9 at that city and assigns native home base slot 7 before returning. The next selector returns Sea Colony Pod 450, and the queue and production returns retain it with two minerals. The original design table identifies the new project as water domain 1.

The Rover’s first original action returns 0 on its original city tile. Its order words change from `[-1,-1]` to `[39,71]`, an independently observed empty shelf tile. The next 16 action calls also return 0 in place, with zero movement spent. The coordinate watch records no writes during these 17 calls. A separate native write after the last return sets movement spent to six thirds for the same Rover before the frozen Foil and Scout actions. The MY2107 readback confirms the home, tile, zero damage and movement spend. This capture shows an assigned coordinate and a stationary sequence. It leaves the reason for the repeated calls and the original route decision beyond these samples open.

Two independent runs preserve 53 new native events and two full all-faction checkpoints. The checkpoints retain every unit and city, research, treasury and relationships, the original map digest and named water sites, native tile visibility, and four measured Gaian HUD glyphs in 1024×768 top-left coordinates. Original assets, private process diagnostics and raw pictures stay outside the repository.

```sh
python tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/ai-pirate-seaport-rover.json \
  --command "python tools/behavior-tests/state_trace/ai_pirate_seaport_rover_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output tools/behavior-tests/state_trace/observations/smacx-gog-2.0-ai-pirate-seaport-rover.json \
  --repeat 2 --jobs 1 --timeout 600
```
