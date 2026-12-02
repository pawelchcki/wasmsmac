# Original Alien Crossfire MY3251–MY3261

The projection follows one original process across native turns 1151–1161.
It preserves 11 strict settled native worlds, including all seven factions,
original actor and city locations, queues, design registry and terrain
digests. Pending stages retain exact checkpoint and frame digests, native
clock and owner census, and a normalized-world digest. Viewport rectangles
use physical 1024×768 top-left pixels. Native tiles and the calculated
centers in the seven-tile companion receipts are separate measurements.

The action map preserves 113 journal rows, with 111 identical rows shared by
the two journal windows. It preserves 73 single-click controller receipts
for 63 clicks and ten ordinary Turn Complete actions. Three double-clicks
and one keypress have their original journal and frame evidence. The 28
Workshop and queue inputs each retain their exact before and after frames.
The previous TRACE1150 confirmation is the frozen seam. Current TRACE1160
confirmation is action 5221 at [437,512]. Named and pre-click frames retain
separate hashes. Only matching bounded RGB regions carry named geometry over
to the actual pre-click frame.

The measured Oak Workshop stages retain the five quote frames, the final
Fission Trance design and Apply, and the original production picker and
queue confirmation. The two 8 quotes include the Fission draft before
Trance and the final Fission Trance draft. The final applied design is
original slot 72. At Oak [4,38] the queue changes from −69 to 72 while stock
remains 1. In two later groups of original samples stock goes from pending
7 to settled 1, with no Gaian design-72 actor in the scoped worlds. Entity
creation, removal and the reason for the rollover remain unmeasured.

The original MY3252 award and four-card chooser retain the actual Planetary
Economics and Quantum Power controls. The original Hive Morgan Collections
readbacks track the Ascetic Virtues from authorization through pending
installation and settled continuation at [1,53]. Market stages preserve all
seven reported channels and both original HQ sites. Routine riot stages keep
their native census and exact original pre-click frame where matched.
Other unmeasured controls retain journal points without rectangles.

The existing route[].paint, input_control_links, named_project_readback, and
market_witness fields expose most locations. Workshop input frame pairs are
in audit.workshop.inputs. The two direct local native scopes are in
audit.workshop.rollovers[].native_scope. Each has seven native tile rows with
separately calculated canvas centers. Compact pending route entries have
census and world_sha256 and omit the full world reference.

From tools/behavior-tests, project the owner-only seal and its recovery
copy independently. Write each result outside the seal to a new file.
Supply the first result's SHA-256 with --expected-sha256 for the mirror.
The extractor checks the 24 MB output ceiling.

```sh
python -m state_trace.post_retirement_t1160_extract \
  --root "$T1160_SEAL" --out "$T1160_OUTPUT" --prior-archive "$T1150_ARCHIVE"
python -m unittest -v test_post_retirement_t1160
```

For the asset-free rehearsal, set T1160_TYPED_FACTS to the typed evidence and
T1160_PRIOR_ARCHIVE to the exact public T1150 archive before running the
focused tests.

The independently verified source and recovery projections match
`7e24bb5fc847468e7efad87e3b1e243046fb31ee6a3897ac92441dc0767b1c14`
at 5,825,279 bytes. The index emits 31,426 points and 289 rectangles. It
retains 76 actual physical points, including three original double-clicks
with their own pre-click frames. The original Workshop keyboard shortcut
remains a separate non-positional receipt. Five Save confirmation regions
match exactly in the original named and pre-click frames.
