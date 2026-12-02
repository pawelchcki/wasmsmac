# Original Crossfire T1530–T1550

The two archives cover MY3631–3641 and MY3641–3651 in the authenticated
recovery epoch. Each has 11 strict settled worlds, ten original Turn Complete
actions, seven faction rows, 37 cities and 2,048 actors. The T1550 opening map,
Market witness and preceding Save match the exact normalized T1540 endpoint.

Run from `tools/behavior-tests` with the owner-projected typed fixtures and
the frozen T1530 normalized archive. Choose unused output paths.

```sh
python -B -m state_trace.post_retirement_t1540_t1550_extract \
  --turn 1540 --typed "$typed1540" --prior-archive "$prior1530" --out "$out1540"
python -B -m state_trace.post_retirement_t1540_t1550_extract \
  --turn 1550 --typed "$typed1550" --prior-archive "$out1540" --out "$out1550"
T1540_TYPED_FACTS="$typed1540" T1540_RECOVERY_FACTS="$mirror1540" \
T1550_TYPED_FACTS="$typed1550" T1550_RECOVERY_FACTS="$mirror1550" \
  python -B -m unittest -v test_post_retirement_t1540_t1550
```

The focused tests use the named original and recovery typed copies. They compare
serialized bytes, re-read temporary outputs and validate their archive pins.

| Archive | Bytes | SHA-256 |
| --- | ---: | --- |
| T1540 | 5,166,600 | `074a1c005a011b77926860655cb7181f744704139eb2064da80f96c8ef782ef5` |
| T1550 | 5,197,747 | `cea562f83cc4eeb9a4e08b1131b933110989124b8e3c3868b8b3d42c22072a33` |

`route` and `worlds` retain the strict native queues, actor and city locations,
registry, research and terrain digest. `original_journal` contains 73 and 65
rows respectively. `audit.ui_measurements` preserves ten Market notices per
window and the observed ten and two Civil Disorder pairs. Native pending
clocks, painted deadlines and following settlement years have separate fields.

`audit.episodes` retains measured epidemic, starvation, Golden Age, Oak
stock reset, research and Hercules evidence. The two full typed Golden Age
focus snapshots are checked for exact equality before projection to digest,
clock, city and census fields. The epidemic's named paint and actual
acknowledgment carry separate frame hashes. `input` links require exact
pre-click frame equality. The original reported epidemic radius and Hercules
statement remain paint, alongside separate native observations. The Oak
reset and the MY3643 reserve comparison establish sampled values only.
