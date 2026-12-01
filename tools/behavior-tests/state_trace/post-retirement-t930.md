# Original Crossfire T920–T930

This continuation preserves eleven settled checkpoints from MY3021 through
MY3031 and 29 named original stages across 19 distinct native worlds. It
retains all seven faction slots, native actor and city locations, 390 main
frame rectangles, queues, both Save Game receipts, and four sealed audits.

At native 921, the original Orbital Attack View shows the Hive target
[13,599,236,619], the lab target [788,599,1011,619], and Attack
[265,477,759,497]. The original denial says there are no Orbital Defense
Pods and its OK is [182,454,840,474]. The denial changes modal 1 to 2, and
acknowledgment returns to 1 with both targets selected. A tab round-trip
preserves the selections. The original Close restores the same native map.
The report and registered widget geometry remain separate, including the
measured globe rectangles and original window-local coordinates. The location
index includes 1,364 native widgets in both coordinate spaces, with native
visibility and selection where measured. All 35
counters agree across the initial and return summaries, including Hive 5.
Counter fields are limited to original column, OCR, bounds, and ink RGB.

At native 922, Escape from Commlink opens the original Quit prompt.
The default No is recorded as Oops, no, wait!. The one Turn Complete
submission occurs while the prompt is active. The original OK [510,482]
allows that already-submitted turn to continue, with the Society Grid
Lab notice still pending on native 922. Acknowledgment leads to settled
native 923, and the original Commlink close [961,539] leaves that native
clock unchanged. The queueing input and closing point have no measured
pre-input rectangles in the seal. Their journal actions and separate
logical stage links are preserved.

Six Hive Sky Hydroponics Lab notices name U.N. Headquarters (14,60) or
Society Grid (17,13) during the MY3022, 3023, 3025, 3026, 3028 and 3029
boundaries. Each keeps its pending native clock and its exact previous,
pending and settled city stocks. The final Satellite Summary reads
Hive 11. The source comparison preserves the six notices and the net
counter change as separate observed facts.

At native 929, the Industrial Nanorobotics award adds tech 73. The
original painted entries include Robotic Assembly Plant, The Nano Factory,
Frictionless Surfaces, Digital Sentience, and Treaty/Pact commerce. The
Adaptive Economics card [352,158,668,636] and click [510,278] lead to
native target 81 with zero labs. The final reading is target 81 with 24.

Oak's native 927 queue changes from −11 with 47 minerals to −4 with
zero. The location index attaches the original build line and its OCR to
the separate advance frame. The final Oak readback locates Hologram
Theatre 11 and Hab Complex 24 at (4,38). The capital's measured Hab
Complex requirement line, final population 7, and facility list belong
to Children of Earth at (0,38). The native 931 final map has 41 cities
and 313 units. All 38 journal entries are retained, and 25 inputs link
to measured pre-input controls.

Run from tools/behavior-tests. Output is a new normalized file outside the
owner seal. Use --expected-sha256 to verify the accepted digest.

    python3 -m state_trace.post_retirement_t930_extract --root "$T930_SEAL" --out "$NORMALIZED_JSON"
    PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_post_retirement_t930

Save930 has 244580 bytes and SHA-256
78ecbdd985edcf58148820771f52ddc4490fa3d1848d2e01f3711b1979bc6045.
Two owner extractions were byte-identical with normalized SHA-256
8bb0f14ea03b79c5636eef76d6680cefe2dc90652814b41f885147cbae4fea41.
[Normalized archive](post-retirement-campaign-observations/citizen-gaian-my3031.json)
