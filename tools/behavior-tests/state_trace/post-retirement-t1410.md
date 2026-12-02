# Original Crossfire T1400–T1410

The authenticated recovery epoch overlaps the frozen MY3501 map and Save
1737. It retains 11 strict settlements through MY3511, seven faction slots,
37 cities per map and the observed actor counts. Journal entries 1760–1834
include ten ordinary turns.

Separate actions 1738–1759 retain the post-Save Workshop and capital
queue bridge. The previously blank chassis rectangle now shows the raw
OCR “SRAVSHIP”, independently identified as native Gravship chassis 7.
The observed draft flags change 0 → 1024 → 0 across the Rover Struts
and Gravship stages. Apply 1750 registers Quantum Skybase in slot 75.
Two scroll inputs, focus, and Queue OK 1758 retain their action points
and source receipt references. At [0,38] the capital changes from queue
−69 to 75 with zero minerals. The bridge validates the other native
rows and prior registry entries against the saved anchor.

The typed projection pins the quote paint, picker and scroll reports,
and capital paint by digest. Their detailed numeric price, page-offset,
scroll-bound and defense-label readings are absent from this projection.

The two Scout receipts retain the 160-turn first-observed scope and
two direct home reads of 36. Across the ten ordinary turns the capital
stays at queue 75 and zero minerals, with zero observed design-75 actors.
Oak ends on queue 74 with ten minerals. The MY3511 Nessus notice and
action 1827 retain distinct frame receipts. Applied Gravitonics ends
with 160 labs, and Hive reserves reach 326,438 with stake 1,762 and
deadline 1430. Save 1834 at [437,512] verifies 146 earlier files intact.

From `tools/behavior-tests`, use either pinned typed projection with the
exact frozen T1400 archive.

```sh
python -m state_trace.post_retirement_t1410_extract \
  --typed "$T1410_TYPED_FACTS" --prior-archive "$T1410_PRIOR_ARCHIVE" \
  --out /tmp/citizen-gaian-my3511.json
```

The command creates a new file and validates its stored read-back. Both
typed inputs produce 5,562,051 bytes with SHA-256
`2130f35d9b305d77e1f031d12c42c6228effea14fed7f4090ae557ebf09be099`.
With those variables and `T1410_RECOVERY_FACTS` set, run
`python -m unittest -v test_post_retirement_t1410`.

The companion location record maps all 20 real Workshop and capital clicks to measured controls. Seventeen match their complete pre-click frames. Actions 1739, 1741 and 1753 match exact activated regions across distinct frames. The original picker arrows and the two native order measurements retain separate source frames. The companion also records the capital’s measured mineral and production labels and the original cost quotes. The direct original Scout witness locates the design at Oak `[4,38]` and preserves both home-slot reads. The original second asteroid acknowledgment links to the measured heading, notice and confirmation regions in its separate pre-click frame.
