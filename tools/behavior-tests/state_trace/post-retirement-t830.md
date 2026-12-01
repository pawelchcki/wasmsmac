# Original Crossfire T820–T830

This continuation covers eleven settled maps and thirteen named stages from
MY2921 through MY2931. It preserves all seven faction slots, native actor
and city locations, queue and research readbacks, grid digests, original
viewport controls, and both numbered Save Game receipts. The observer
handoff receipt records the strict reader resuming at native 821 with an
exact prior world at the map. The
[normalized archive](post-retirement-campaign-observations/citizen-gaian-my2931.json)
contains 13 distinct native worlds and 34 measured rectangles.

Both native city inventories were read after Advanced Spaceflight. Resplendent
Oak had 27 entries and Children of Earth had 24. Neither offered a satellite
in these recorded pickers. Each original Cancel click at [665,515] used a
measured control. Oak kept Hab Complex and Children of Earth kept Aerospace
Complex. Each inventory belongs to its original picker and native city slot.

The Living Refinery NETFLASH carries MY2922 in its recording name and
native 821 in the original checkpoint. Hive city 8 at (31,1) changes from
queue 179 with 81 minerals to queue −93 with 102. The two named project
readbacks report no installed location for project index 23. Native settled −93 queues at
(31,1) are followed by two settled samples without −93, then by −93 at
(17,13). The final queue there is city 30 with 170 minerals. The separate Hive city at
(31,5) has population 1 and worked mask 3 at MY2928 and is absent at MY2929.
The city count drops from 46 to 45. The two Gaian city tiles remain fixed
while their packed slots change from 44 and 45 to 43 and 44.

The original recession notice at native 830 follows the audited native
810 notice by 20 native years. The current native rosters show 12 neutral
actors before the notice, 16 pending, 13 settled, and 11 at the final map.
The older window rows come from the sealed summary. Both notice controls
are linked to the named stage only after matching the measured OK crop
against the pending input frame in RGB.

The original native 831 census is 45 cities and 184 units, with no pending
modal. Capital queue −29 has 29 minerals, treasury 1092, and installed
facilities [1,3,4,6,7]. Oak queue −24 has 48 minerals. Both final readbacks
show Gaian target 11 with 68 labs and Hive target 88 with 2672 labs.

Run from `tools/behavior-tests`. The output is a new normalized file
outside the owner seal. The extractor prints its SHA-256 and accepts
`--expected-sha256 6b2f7f250afef2a28c16fe1eb3e095b27ac7eb454f2ac20cccacc7e1df485709`.

```sh
python3 -m state_trace.post_retirement_t830_extract --root "$T830_SEAL" --out "$NORMALIZED_JSON"
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_post_retirement_t830
```

Save830 has 239072 bytes and SHA-256
`f007b849c6f13b2ae69ffb8d63bc7a49e8013c5fffdae6fc205911019a6f0df5`.
