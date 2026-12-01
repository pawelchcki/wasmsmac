# Original MY2481 reload and Merchant Exchange completion

Two fresh original Alien Crossfire processes loaded a private copy of
`TRACE380.SAV`. The 223600-byte save has SHA-256
`a9bf215f37327bc6f441c92495933f8566aa824420fd9844a16e822ac455c434`.
The original 1024×768 Load selector shows the selected filename and the
Load Summary confirms MY2481. The source was the seed-1 40×80 farm/resource
campaign on Citizen difficulty with stock factions and directed research.
The verification pins the original save, the source session, its ordinary
world checkpoints and the original primary project-completion receipt.
[Case](cases/ai-merchant-exchange-replay.json)

Ordinary Hold and Turn Complete advance the replay through MY2488.
Peacekeeper U.N. Headquarters is native base slot 6 at tile `(14, 60)`.
It works on The Merchant Exchange (project −73) with 134 minerals at load and
214 minerals at the settled MY2486 map. Weather Paradigm location index 2
already points to HQ throughout the replay. Merchant Exchange location
index 3 is unbuilt (`−1`) at the MY2486 map and points to slot 6 by the
original Operations Director notice. At that notice the native clock still
reads MY2486, the transition is pending MY2487, and the same base has project
−73 and ten minerals. The notice identifies the HQ as the builder. The
first replay sample with the Merchant Exchange assigned is the build notice.
The installation time within the turn remains unmeasured.

After the completion notice, the Gaian Polymorphic Software breakthrough
and original research chooser appear on native MY2487 before the map settles.
The Gaian native target is `−1` with 111 accumulated research while both
screens are open. Technology 22 is already owned. The recorder selects
Doctrine: Air Power through its measured card. The settled Gaian target is
39, with progress 1 in MY2487 and 5 in MY2488. The Peacekeepers' target
changes from Field Modulation (79) to Doctrine: Air Power (39) by MY2484,
when the original also records ownership of 79. The trace keeps both factions'
research targets, progress and ownership for these three technologies.

By the breakthrough screen, the HQ is working on The Planetary Transit
System (−77) with ten minerals, an empty waiting queue and both earlier
Secret Project assignments still present. That state persists through the
settled MY2487 map. MY2488 shows 26 minerals with the same project.

The published observation contains measured original selector controls, map
HUD glyphs, notice labels and OK bounds, research card outlines and the native
HQ tile. Viewport bounds are half-open pixels. The selected research card
has verified text. Incidental card titles retain the raw OCR readings, which
include an unread title and a misread letter in Secrets of the Human Brain.
All seven original faction slots, unit and base locations, production queues,
directed relationships, all native research, the map and the complete
64-slot project table are kept in owner-only checkpoints. All 11 complete
checkpoint JSONs matched byte-for-byte across the two fresh replays.
Merchant Exchange was the sole changed entry in either run's project table.
The uninterrupted source comparison retains unrelated replay differences
privately. Save bytes, original frames and full world checkpoints stay private.

[Original observation](observations/smacx-gog-2.0-ai-merchant-exchange-replay.json)

```sh
python3 tools/behavior-tests/original_locations.py --match ai-merchant-exchange-replay --kind all
```
