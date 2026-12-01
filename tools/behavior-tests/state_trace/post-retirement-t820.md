# Original Crossfire T810–T820

This package covers one uninterrupted original campaign from MY2911 to
MY2921, with eleven settled maps and eleven named native stages. It preserves
all seven faction slots, native actor and city locations, queues, annual
research, original 1024×768 control geometry, and both Save Game receipts.
The [normalized archive](post-retirement-campaign-observations/citizen-gaian-my2921.json)
contains 13 distinct native worlds and 54 measured rectangles.

At native 819 the stock observer guard stopped on Hive city slot 19 at
(31,5), owner 2. Three original readbacks recorded population 4, specialists
5, and worked mask 1041. The sealed sidecar preserves the raw city fields and
leaves only the derived worker count null. At native 818 the corresponding
population, specialist, worked-mask and worker values were 7, 2, 33821 and 5.
At native 820 they were 3, 0, 29 and 3. The normalized validator permits
exactly this n819 exception. It checks the sealed audit and its references,
including the reported hash of the 308-byte record. The cause was unobserved.

In the original capital picker, Aerospace Complex was at native index 19
of the measured 23-entry catalogue, which contains no orbital item. The
card showed 55 turns and a +2 air morale detail. The actual card click
[782,445] and OK [561,515] link to their measured pre-input stages. The
queue changed from 70 to −29 with minerals 9 and treasury 1012 unchanged.
The measured city readbacks retain facilities 1, 3, 4, 6 and 7. At native
821, the project remained queued with 19 minerals and treasury 1052.

The separate native 821 Advanced Spaceflight award recorded acquisition 66
and the painted Orbital Power Transmitter text. The actual award OK
[512,658] and Silksteel Alloys card click [510,278] link to measured controls.
The final Gaian target was 11 with 4 labs, and Hive target 88 had 2232.
The Hive project index 12 still pointed to city 8 at (31,1), queue 179 with
81 minerals. The final original census was 46 cities and 191 actors.

Run from `tools/behavior-tests`. The output is a new normalized file outside
the owner seal. The extractor prints its SHA-256. Use
`--expected-sha256 9a001a9cfa7d4e23ad1cc8df29cea92321af09fbcbd95979db52a12f21b001de`
to check a fresh reproduction.

```sh
python3 -m state_trace.post_retirement_t820_extract --root "$T820_SEAL" --out "$NORMALIZED_JSON"
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_post_retirement_t820
```

Save820 has 239736 bytes and SHA-256
`8270b64cc2eb11894356a82b5131545a7fe19db29cf6b7815a07e716be413ca0`.
