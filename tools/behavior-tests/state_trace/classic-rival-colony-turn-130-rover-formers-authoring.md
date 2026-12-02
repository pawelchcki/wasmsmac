# Original Classic Rover Formers registration and production after a turn-130 Load

Two independent original Classic processes load a protected copy of the exact [turn-130 `RIVALTIG.SAV`](classic-rival-colony-cadence-turn-130.md), SHA-256 `c0b1340d6268c1c8ab9eb8f3092ea0aa7c58ec48591c638f740177ba051438cb`. Both originals paint MY2231 and match the original source census of 22 cities and 72 actors, all seven faction rosters and the same map-sample digest. Each fresh namespace routes the original embedded Save directory into its own game directory and mounts the previous evidence read-only. Neither branch issues a Save or Turn Complete. The original cadence process is separate from both runs.

## Workshop draft and real registration

`u` opens the original Workshop at 1024×768. It displays the existing Scout Rover with a Speeder chassis and Hand Weapons while the roster shows design slot 2 empty. The Weapon card `[243,266,348,357]` opens the original component picker. Hand Weapons, Colony Module and Terraforming Unit are the three labeled choices. Selecting Terraforming Unit `[243,454,348,545]` produces the original Rover Formers preview. It reads `COST: 50`, `PROTOTYPE COMPLETE` and `0-1-2`.

The preview changes only native temporary slot 63 across the 512 sampled design records. Native slot 65 is still empty. Original Apply `[243,489,348,509]` registers Rover Formers in slot 65 and the status changes to `EXAMINING PREVIOUS DESIGN`. Design 64 remains byte-identical. The preview’s `PROTOTYPE COMPLETE` text does not establish a newly built actor. No actor, map or city field in the sampled census changes on Apply. Actual Done `[243,515,348,535]` returns to the MY2231 map.

## Actual city choice

Clicking the painted Gaia’s Landing label `[488,328,569,339]` opens native base 0 at `(67,57)`. The real tour Close `[327,725,624,745]` exposes city controls. Change `[139,714,237,734]` opens nine labeled production cards. The current Stockpile Energy card starts selected. The new Rover Formers card at `[581,69,713,174]` shows a 50-turn estimate. A physical click moves focus without changing any sampled native world field. The original picker OK `[512,505,612,525]` changes the city’s active project `−38` to native 65. The city still has 0 minerals and all waiting slots empty. The city and map both display Rover Formers after selection. No other sampled native world field changes. The evidence ends at the original map without a build or elapsed year.

Both runs agree on the measured gameplay geometry, all 12 gameplay checkpoints, design deltas, native world states and 11 inputs. Raw frames differ during animated presentation. The earlier Load filename selection paint varies by one pixel at the right and bottom edges between runs, and the original file glyph, selector focus, controls and native Load results match. Both private frame digests and both measured selection rectangles are preserved.

[Original observation](original-campaign-observations/classic-rival-colony-turn-130-rover-formers-authoring.json) · [Asset-free verifier](../test_classic_rival_colony_rover_formers_reference.py)
