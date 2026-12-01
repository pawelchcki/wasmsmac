# Original Crossfire T840–T850

This continuation covers eleven settled worlds from MY2941 through MY2951
and retains the original native 840 impact notice as its opening boundary.
The preceding settled MY2940 intake and project receipts are included
under the dust-cycle audit. Their world and frame are outside this seal.
The archive keeps all seven faction slots, native actor and city positions,
queues, grid digests, research, original viewport geometry, and both saves.

The original impact notice reported ten years of dust. Its native word
started at 10 and reached 0 at the original native 850 abatement notice,
ten ordinary turns later. Across the audit, 41 city sites and all 1,600
tile contour words persist. Other fields in the packed terrain rows do
change. The actual abatement acknowledgment [511,432] links to the
measured OK [182,422,840,442] after the pending and named crops match.

Direct city intake rows identify the native slot, owner and tile. Stored
city energy totals are 177 before the abatement notice, 177 pending, 174
settled and 400 the next turn. All 41 city energy values match from before
to pending. At settlement both Gaian cities rise by one. The next settled
sample has 25 rises, 13 falls and three unchanged values. These samples
do not establish why individual values changed.

The native 846 Silksteel Alloys award adds tech 11 and shows the original
Silksteel Armor line. The measured award OK is [512,658] and the measured
Photon/Wave Mechanics card selection is [510,278]. The actual native
choice becomes target 40. Oak’s next settled map shows its Hab Complex
bit 24 in addition to prior bits 3 and 6, with queue −24 and 63 minerals
becoming queue 67 and 0. The archive retains the measured Governor line
and its original OCR spelling.

At native 851 there are 41 cities and 194 actors, with no pending modal.
Capital Aerospace Complex remains queued at −29 with 49 minerals and
facility 29 absent. Oak has queue 67, four minerals and Hab Complex.
The Living Refinery remains installed at Society Grid (17,13), registry
slot 26. The final research targets and labs are Gaian 40 and 30, and
Hive 88 and 886.

The [normalized archive](post-retirement-campaign-observations/citizen-gaian-my2951.json)
contains 18 stages, 14 distinct native worlds and 51 measured rectangles.
The location index retains all 574 recorded city intake positions.

Run from `tools/behavior-tests`. The output is a new normalized file
outside the owner seal. The extractor prints its SHA-256 and accepts
`--expected-sha256 55bc43e0f42fd534173044b83d1c78bdf6c5f4c73399a7c3d637a84865570ffe`
to check a fresh reproduction.

```sh
python3 -m state_trace.post_retirement_t850_extract --root "$T850_SEAL" --out "$NORMALIZED_JSON"
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_post_retirement_t850
```

Save850 has 238392 bytes and SHA-256
`59a4bade5b8655691aa565a3bdaadf90fa37a98156dee018fd08a49588d8e1b5`.
