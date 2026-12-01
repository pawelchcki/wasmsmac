# Original University Probe downloads a world map or research

Both cases use the pinned original Alien Crossfire, seven stock faction identities and a seeded 40×80 arid Citizen map. A private University source bonus supplies stock Probe design 6 to faction slot 3. One branch also gives the University Centauri Ecology through its original faction source. The original creates the Probe in native slot 3 at University Base [12,8]. The shared declared setup moves it to [19,69], beside the held Gaian Scout and Gaia’s Landing [19,67]. It sets the two directed Vendetta words to 24 and adds local University sight to the two target-area tiles and Gaian capital record. The original executes all later actions after the measured Turn Complete click.

| Original observation | University already owns Ecology | University starts with stock technology |
| --- | --- | --- |
| Active MY2101 Probe | Slot 3 targets Gaian base 0 from [19,69] | Same original actor, target and native call |
| Operations Director notice | Downloads the Gaian world map | Downloads Centauri Ecology |
| First watched write after original OK | Tile [18,64] visibility `0x02` to `0x0a` | Ecology ownership `0x02` to `0x0a` |
| Settled University map visibility | 42 tiles, including all 19 Gaian-known tiles it lacked at the notice | 23 tiles, retaining its starting view and two declared sight anchors |
| Settled Probe | Survives at [12,8], native home slot −1, order 0 and six movement thirds spent | Same original survival and return |

Each original sequence has nine native events through the painted notice and five more after OK. The effect occurs before the coordinate writes that return the Probe to University Base. The coordinate observer retains transient negative pairs as raw writes. The valid native landing coordinates remain distinct. Both routes already have the ordinary first-round Applied Physics award when the notice appears. The University capital has Formers selected at 10 then 11 minerals in the pre-owned branch. In the stock-technology branch it starts with Scout Patrol at five minerals and has Colony Pod at six by the notice. This records the original capital-state difference associated with the single modified source bonus.

Four checkpoints per route capture every faction, eight actors, seven cities, the full directed relationship records, base knowledge and a recoverable 1,600-tile grid with locations and contours. Actual map paint supplies the Gaian city, mission year and Turn Complete rectangles. Both original Operations Director notices have individually measured text, frame and OK rectangles in the 1024×768 top-left viewport. The window’s registered widget tree, AI scoring and the specific interpretation of intermediate coordinate writes remain unobserved. Two fresh original runs per branch must match. Raw original frames, licensed game bytes and native diagnostics stay private.

```sh
python tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/ai-university-probe-tactics.json \
  --output tools/behavior-tests/state_trace/observations/smacx-gog-2.0-ai-university-probe-tactics.json \
  --repeat 2 --jobs 2 --timeout 600 \
  --command "python tools/behavior-tests/state_trace/ai_university_probe_tactics_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --artifacts $SMAC_PRIVATE_ARTIFACTS"
```
