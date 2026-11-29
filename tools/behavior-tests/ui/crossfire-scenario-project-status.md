# Alien Crossfire Secret Project reset and destruction at physical 800×600

The pinned GOG Alien Crossfire original runs under Wine 11.20 in a private, unscaled 800×600 display. It uses the seeded Gaian Citizen opening. The recorded route repeats the proven 27-checkpoint positive assignment of The Weather Paradigm to Gaia's Landing. A shorter diagnostic route exposed an Edit Base tooltip over the status text, so the recorder uses the full opening sequence. [Original assignment trace](crossfire-scenario-project-apply.md).

- **Reset to unbuilt.** The location chooser opens with Reset to unbuilt focused at `[149,216,649,232]`. The painted OK at `[149,395,397,415]` changes signed project index 2 from base slot 0 to −1. Base Facilities loses The Weather Paradigm. The reopened project picker shows Available at `[530,228,582,239]`. Selecting Gaia's Landing and clicking the location OK restores base slot 0 and the Facilities label.
- **Set to destroyed.** Down focuses Set to destroyed at `[149,235,649,251]`. It remains focused with slot 0 until the painted OK writes −2. Base Facilities again loses The Weather Paradigm. The reopened picker shows Destroyed at `[527,228,584,242]`.
- **Reassignment from Destroyed.** The original picker still opens the location chooser for the Destroyed entry. Two Down inputs reach Gaia's Landing, and OK writes base slot 0 directly. Gaia's Landing is original owner 1 at `[19,67]`. The Weather Paradigm paints again in Base Facilities at `[607,72,716,81]`.

Each checkpoint reads the 64 native signed assignment slots. The other 63 remain −1. The case also guards all seven players, bases, units, city facility masks, production queues, treasuries and the camera at MY2101. The reset and destroyed states are both reversible through the ordinary original Scenario Editor picker in the same process. The captured route ends after the second reassignment with the editor active.

Two fresh original runs matched at all 56 checkpoints. The location index lists 1,958 physical viewport rectangles. Original binaries, game frames and runtime captures stay private. [Case](cases/crossfire-scenario-project-status.json), [original recorder](crossfire_scenario_project_status_original.py), [normalized observations](observations/smacx-gog-2.0-crossfire-scenario-project-status.json), [asset-free tests](../test_crossfire_scenario_project_status.py).

```sh
python tools/behavior-tests/original_locations.py --case crossfire-scenario-project-status-800 --viewport 800x600 --summary
python tools/behavior-tests/original_locations.py --case crossfire-scenario-project-status-800 --checkpoint reassign-destroyed-weather-focus --match Destroyed
```
