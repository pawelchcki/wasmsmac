# Original Crossfire T910–T920

This continuation preserves eleven settled worlds from MY3011 through
MY3021 and 30 named original stages. The archive retains all seven faction
slots, native actor and city locations, original viewport geometry and
separate Workshop-local geometry, queue and research readbacks, and both
numbered saves.

The original Workshop Hovertank card shows movement 3 and measures
[459,172,564,263]. The final native draft uses chassis 2, Laser 1, No Armor
0, Fusion 2, and no abilities. The preview paints Recon Tank and a
24-mineral quote. Apply registers design 71 with stored cost 3 and flags 1.
The capital picker paints the Recon Tank card at [176,69,308,174] and
its native entry reports 23 turns and 2-1-3*2. Queue −69 becomes 71 with
one mineral. The original full payment of 144 changes the Gaian treasury
from 714 to 570 and the stock from 1 to 24. Other treasury entries agree.

The native 912 birth shows actor 283, home 39, at (0,38), with no movement
spent. The original Builds line and Moves: 3 are measured. Original
KP_Right takes the same slot and home to (2,38) with three movement spent,
unchanged order, and painted Moves: 2. The keyboard journal is linked to
native before and after checkpoints. Design 71 becomes prototyped and
design 68 becomes obsolete between observed registry boundaries.
The exact timing inside that interval remains unobserved. Annual tank
positions are snapshot-local readbacks and slots can compact.

Hive Satellite Summary shows two, three, four, and five labs across
the four reports. The three original build notices name U.N. Headquarters
and then Society Grid twice. The named builder rows, actual OK inputs,
and adjacent original native city queues remain separately attributed.
Counters retain only the original column, OCR, bounds, and ink RGB,
including counter copies embedded in the audit. Independently, at U.N.
Headquarters (14,60), original queue 10 with 79 minerals becomes queue
−65 with 11. The later roster samples Hive Locusts of Chiron slot 282
at the same tile, order 2, movement spent 24. The exact upkeep sequence
and allocator behavior remain unobserved.

All 45 journal entries remain in the archive. Twenty-one link to measured
pre-input geometry. The final native 921 settled map has 41 cities and
300 actors. The Gaian and Hive research readings are 73 with 114 labs
and 88 with 1379. The settled span has no newly owned technology IDs.

Run from tools/behavior-tests. Output is a new normalized file outside the
owner seal. Use --expected-sha256 after independent pinning.

    python3 -m state_trace.post_retirement_t920_extract --root "$T920_SEAL" --out "$NORMALIZED_JSON"
    PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_post_retirement_t920

The expected public archive path is
state_trace/post-retirement-campaign-observations/citizen-gaian-my3021.json.
Save920 has 243904 bytes and SHA-256
f1afde802d08d3bce100e67e3cab1a442dfec749c0c40796dff15829738b70d8.
Two independent owner extractions produced normalized SHA-256
8d6f3357bd5874227d6dcc25391c0bc37af54189ad1a3d06a610123482421d0e.
The location index includes the Recon Tank’s original home and positions,
both endpoints for its keyboard move and the named Hive builders.
