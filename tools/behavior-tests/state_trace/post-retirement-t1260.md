# Original Alien Crossfire T1250–T1260

The same recovery epoch continues from the frozen MY3351 settlement and
Save action 374. The trace retains eleven strict settlements through
MY3361, all seven faction rows and native positions, and all 83 journal
entries (375–457), including ten ordinary turns. The MY3352 Market
measurement keeps its frame digest under measurement.measured_paint
and has no matching input link.

The second observed Oak rollover has five exact MY3355 boundary samples.
Queue 74 holds stock 15 through the selected Civil Disorder stage and
shows stock 1 at settlement. Each sample has 2048 actors and zero Gaian
design-74 actors. The earlier rollover is matched to the frozen T1250
record. At MY3358, the Market bracket keeps the prior settled reserve
77143, pending 81378 at native 1257, and next settled 20344 at native
1258. The last two readings share stake 1701 and deadline 1277. These
are observed endpoints without a measured cause.

The MY3361 Field Modulation award retains its original paint and native
labs 297→308 with award target −1. Action 453 records the Bio-Engineering
choice at [510,200] and target 50 with zero labs. The typed bundle
contains the choice receipt and actual pre-click frame digest. It does
not contain the measured chooser cards, so the trace emits no card
geometry or unselected options. Save action 457 at [437,512] records
the actual fallback save receipt and 131 unchanged preceding files.

From tools/behavior-tests, run each typed bundle with the same frozen
T1250 archive. The CLI rereads and validates the stored output.


The location index includes 22,962 native positions, 46 physical pointer
inputs and 312 measured rectangles. The separate geometry archive pins
260 Civil Disorder rectangles to 20 actual original pre-input frames.
The original directed chooser has three measured cards and title rows.
The exact whole frame preceding the original action 453 contains the
Bio-Engineering card at `[352, 158, 668, 636]`. The measured Field
Modulation award links its separate action 451 to the full OK control.

```sh
python -m state_trace.post_retirement_t1260_extract \
  --typed "$T1260_TYPED_FACTS" --prior-archive "$T1260_PRIOR_ARCHIVE" --out "$OUTPUT"
python -m state_trace.post_retirement_t1260_extract \
  --typed "$T1260_RECOVERY_FACTS" --prior-archive "$T1260_PRIOR_ARCHIVE" --out "$MIRROR_OUTPUT"
cmp "$OUTPUT" "$MIRROR_OUTPUT"
python -m unittest -v test_post_retirement_t1260
```

Export the three input variables for the focused tests. Both typed inputs
produce 5,149,315 bytes with SHA-256
111190f1db2896d30f2da4353ec9a812b099137ce909fc7f48b5d85715e8ce38.
