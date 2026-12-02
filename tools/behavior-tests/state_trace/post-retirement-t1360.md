# Original Crossfire T1350–T1360

The authenticated recovery epoch overlaps the frozen MY3451 settlement
and Save 1208. Eleven strict settlements through MY3461 retain all seven
factions, 37 cities and 2,048 actors each. Journal entries 1209–1285
include ten ordinary turns.

Morgan Collections [1,53], Hive owner 2 and native slot 8, shows queue −66
at the MY3452 Nessus Mining Station notice and −67 at the MY3453 Orbital
Power Transmitter notice. Both phases retain the prior settled queue,
the pending native queue and the named paint receipt. The first
acknowledgment's actual frame differs from the measured frame and the
second matches exactly. Historical calibration applies to the measured
notice text only.

Oak queue 74 goes from 14 to zero minerals between strict MY3452 and
MY3453, and again between MY3460 and MY3461. Both boundaries have zero
observed Gaian design-74 actors on either side. The samples establish
the queue and roster readings at those maps.

At MY3461 Gaia has zero reserves and zero stake and deadline, Digital
Sentience (33) has 270 labs, and Hive has 178,779 reserves, stake 1,701
and deadline 1380. Save 1285 at [437,512] verifies 141 earlier files
unchanged. The later Market command is outside this tranche.

From `tools/behavior-tests`, use either pinned typed projection with the
exact frozen T1350 archive.

```sh
python -m state_trace.post_retirement_t1360_extract \
  --typed "$T1360_TYPED_FACTS" --prior-archive "$T1360_PRIOR_ARCHIVE" \
  --out /tmp/citizen-gaian-my3461.json
```

The command creates a new file and validates its stored read-back. Both
typed inputs produce 5,139,566 bytes with SHA-256
`1aa748d524e949dec71be5168bc4bc975c9d98d41918dd6b2ee39026042c696c`.
With those variables and `T1360_RECOVERY_FACTS` set, run
`python -m unittest -v test_post_retirement_t1360`.

The companion location record ties the Nessus Mining Station acknowledgment to the measured title, notice and OK using matching RGB regions from the two distinct original frames. The Orbital Power Transmitter acknowledgment shares the measured whole frame. Both original pending native city rows point to Morgan Collections `[1,53]`, owner 2 and native slot 8.
