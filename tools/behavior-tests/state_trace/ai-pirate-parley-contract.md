# Original Pirates Commlink refusal after naval combat

The pinned GOG Alien Crossfire replays the accepted MY2103 Pirates naval battle on the seed-1 coastal ridge map. The original creates the same settled world and all 18 archived native events. The Gaian player next uses the ordinary Commlink controls from the postbattle camera at Safe Haven [2,76]. [Frozen Pirates battle](ai-pirate-combat-contract.md)

The original Commlink lists Svensgaard. Clicking his measured row opens a Communications Officer notice that the Pirates are ignoring transmissions. The original native session and modal flags become 1 with faction 7 as peer. The contact list stays painted at the right edge behind the notice. Clicking the measured OK closes the notice and returns to the list. A second hail produces the same refusal and the same OK return. Toggling Commlink closes the list and returns to the Gaian map.

All seven factions, their treasuries and research, eight bases, eight actors and 1,600 tile coordinates are checked at each of seven checkpoints. The immediately postbattle Gaian→Pirates and Pirates→Gaian relationship words remain 3355475992 and 3355476248. All other native diplomacy fields within the faction relationship records also match. The trace covers two ignored transmissions with the original contact still available after each call. Eligibility conditions in other diplomatic contexts remain open.

The original 1024×768 display supplies the Svensgaard contact glyph bounds, the Commlink relationship indicator and Council label, and the notice's frame rails, heading, body, OK paint and OK glyph. The native Commlink button and its contacts subtree are recorded separately from paint. The registered portrait popup stays hidden. Focus and other modal registries remain outside the trace. The original contact list and acknowledgment share their measured geometry across the retry. The fixture and region-limited contour scope come from the frozen naval battle. Raw screenshots, original game files and native capture logs stay private. Two fresh originals are required.

```sh
python tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/ai-pirate-parley.json \
  --command "python tools/behavior-tests/state_trace/ai_pirate_parley_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output tools/behavior-tests/state_trace/observations/smacx-gog-2.0-ai-pirate-parley.json \
  --repeat 2 --jobs 2 --timeout 480
```
