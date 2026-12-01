# Original Pirates Gunship naval attack

The pinned original GOG Alien Crossfire uses the accepted seven-faction Gaians/Citizen coastal ridge map and seed 1. Its stock Pirates faction occupies slot 7. The first two worlds match the existing original naval recording. By MY2102, the stock Unity Gunship is in native slot 6 at Safe Haven [2,76]. [Frozen Pirates naval opening](ai-pirate-naval-contract.md)

The declared encounter converts the existing held Gaian Scout, native slot 0, to the loaded stock Unity Gunship design 22 with native damage 9. It moves the prepared defender from Gaia's Landing [13,53] to empty shelf tile [1,75], already visible to the Pirates. The fixture updates the two native occupancy records and adds Commlink and Vendetta bits 24 in both directions. It reads back the complete actor and base census, all relationship fields and all 1,600 tile records at preparation. The Gaian player's next gameplay action uses the ordinary Turn Complete control.

| Original AI event | Measured state |
| --- | --- |
| Pirates dispatch | All seven factions remain present. The original turn reaches the Pirates with nine actors and eight bases. |
| Battle assessment | The Pirate Gunship evaluates [1,75] with option 0. Computations use the staged Gaian Gunship as defender with type codes 2 and 0. |
| Reciprocal assessment | An option-0 call uses the Gaian Gunship as an attacker operand against the Pirate port stack. The active native faction remains 7, and the original computes against its Scout and Gunship records. |
| Committed attack and removal | The Pirate Gunship enters option 1 with order 88. The original removes the Gaian Gunship at [1,75] with native damage 13. |
| Settled MY2103 | The Pirate survivor is in slot 5 at Safe Haven with damage 2 and 15 movement thirds spent. The Gaian unit is absent and all eight bases remain. |

Two fresh original captures must match on 18 native events and three complete worlds. Each checkpoint retains all factions, bases, actors, treasuries, relationships and native coordinates. The full map projection preserves every tile coordinate and available native fields. Encounter and origin tiles include measured contour. The other contour values are unspecified in the projection and retained with raw evidence. The 1024×768 Gaian viewport records eight identifiable glyph bounds across the three checkpoints, and native camera state is recorded independently. Battle-frame paint, the interpretation of the combat type codes and comparative attack scoring remain unobserved.

```sh
python tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/ai-pirate-combat.json \
  --command "python tools/behavior-tests/state_trace/ai_pirate_combat_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output tools/behavior-tests/state_trace/observations/smacx-gog-2.0-ai-pirate-combat.json \
  --repeat 2 --jobs 2 --timeout 480
```
