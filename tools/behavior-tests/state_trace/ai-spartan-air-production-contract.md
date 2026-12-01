# Original Spartan Chaos Penetrator production

The primary original Alien Crossfire campaign and two independently launched [MY2451 campaign replays](ai-late-campaign-replay-contract.md) establish the earlier design appearance. At MY2458 Spartan slot 5 still researches Doctrine: Air Power `39`, with 404 accumulated labs and no active design in slot `327`. MY2459 owns Air Power, and the original registers **Chaos Penetrator** in slot `327`. The two earlier replays observe the same recipe even though their next Spartan research targets are `80` and `13`. The primary campaign first selects that design at city slot `2` on `(12, 8)` in MY2462, with 21 minerals. All these points are explicitly marked as historical source context.

The independently repeated production route begins with a fresh original process and loads the unchanged private primary campaign `TRACE370.SAV` in MY2471. The source save SHA-256 is `fd5fe109ec3c67278eda74f2e31ee785bdba1cc87e3c5008af055608421ac7cf`. It uses the original Hold and Turn Complete controls for three rounds. The player acknowledges the original Peacekeeper project progress, completion and new-project notices. The scenario makes no live state writes after the load. The original reads the city name University Base, still owned by the Spartans on the recorded native tile.

| Settled original year | Project in Spartan city slot 2 | Stored minerals | Native owner-5 units of design 327 |
| --- | --- | --- | --- |
| MY2471 | Chaos Penetrator `327` | 47 | None |
| MY2472 | Chaos Penetrator `327` | 50 | None |
| MY2473 | Chaos Penetrator `327` | 53 | None |
| MY2474 | Recreation Commons `−6` | 1 | New aircraft `45` at `(12, 8)`, native home base `2` |

The original design uses Needlejet chassis `5`, Chaos Gun weapon `5`, armor `0`, Fission Plant `1` and no special ability bits. Its native stored cost is `5` and its prototyped flag is set. The stock original rules bind the Needlejet to Doctrine: Air Power `39` and Chaos Gun to Superstring Theory `16`, which the Spartans already own before Air Power. The new settled native aircraft uses the same slot and the original read captures its runtime ID, home base, owner, damage, movement and order. The record establishes dated original ownership, registration and production. It leaves the internal AI decision order and tactical scoring open.

Earlier design appearance and primary project selection are joined by the exact faction, design slot and recipe. The three-turn replay starts from a separate save boundary. Its initial world matches the primary source's native world, queues, registry and projected tiles. Full original replay worlds and differences are retained privately. The repeated observation retains the measured Gaian controls, all seven factions, their unit and city tile locations, all queues, directed relations, the camera, selected city and aircraft state. The original actor is outside the Gaian view and its location comes from native tiles. The independent replays differ from the primary in other actors, research and terrain after MY2471. The trace preserves those differences separately from the matching aircraft and city state. All painted bounds use half-open 1024×768 client pixels.

## Re-record

Use the isolated original runtime and an owner-only directory with the private source files pinned in `cases/ai-spartan-air-production.json`. Keep both independent original runs and raw inputs private. The reference runner verifies the same scoped observations in each run.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/ai-spartan-air-production.json \
  --command "python3 tools/behavior-tests/state_trace/ai_spartan_air_production_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --inputs $SMAC_PRIVATE_SPARTAN_INPUTS --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output $SMAC_PRIVATE_ARCHIVE --repeat 2 --jobs 1 --timeout 600
```
