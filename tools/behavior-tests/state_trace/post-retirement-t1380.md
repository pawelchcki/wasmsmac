# Original Crossfire T1370–T1380

The authenticated recovery epoch overlaps the frozen MY3471 settlement
and Save 1370. Eleven strict settlements through MY3481 retain all seven
factions, 37 cities and 2,048 actors per map. Journal entries 1374–1446
include ten ordinary turns.

Separate MY3471 Social Engineering actions 1371–1373 open the screen
with `e`, focus Cybernetic at [361,459] and Cancel at [676,525]. The
painted model columns move from [2,0,0,0] to [2,0,0,1]. EFFIC changes
from +4 to +6, POLICE from −1 to −4, PLANET from +1 to +3, and RESEARCH
from 0 to +2. The displayed estimate moves from 31 to 26 turns with
net income −6 in both views. The typed witness records persistent world
equality on Cancel. These are preview values.

The typed input provides four native policy receipt references. Detailed
policy arrays, allocations and city lab reads across the preview are
unavailable in this projection. The archive retains those references
and both cities' settled native specialist data.

The last map records Oak queue 74 with eight minerals, Graviton Theory (21)
with 165 labs, and Hive reserves 233,593 with stake 1,701 and deadline 1400.
Save 1446 at [437,512] verifies 143 earlier files unchanged.

From `tools/behavior-tests`, use either pinned typed projection with the
exact frozen T1370 archive.

```sh
python -m state_trace.post_retirement_t1380_extract \
  --typed "$T1380_TYPED_FACTS" --prior-archive "$T1380_PRIOR_ARCHIVE" \
  --out /tmp/citizen-gaian-my3481.json
```

The command creates a new file and validates its stored read-back. Both
typed inputs produce 5,148,719 bytes with SHA-256
`48ca71229ebea08173d38e808a93e7f144ec1020b10360b09d9a379daec1a182`.
With those variables and `T1380_RECOVERY_FACTS` set, run
`python -m unittest -v test_post_retirement_t1380`.

The companion location record joins both physical inputs to their exact whole original frames. It records painted model choices, selection, the forecast, rating glyphs and dismissal controls. Four independently checked native policy receipts preserve the same seven active and pending policy arrays, allocations and both city energy and specialist rows. The draft alone changes `[2,0,0,0]` to `[2,0,0,1]`, and the protected map returns after Cancel.
