# Original Crossfire T830–T840

This continuation preserves eleven settled worlds, two pending original
notices, and two verified map endpoints from MY2931 through MY2941. It
keeps all seven faction slots, native actor and city locations, queue and
research readbacks, grid digests, original viewport controls, and both
numbered Save Game receipts. The
[normalized archive](post-retirement-campaign-observations/citizen-gaian-my2941.json)
contains 13 distinct native worlds and 29 measured rectangles.

The Living Refinery completion is named MY2940 and retains original native
turn 839. Society Grid at (17,13) is slot 30 in both the prior settled map
and completion notice. Its native queue −93 goes from 396 to 17 minerals
while project index 23 changes from unset to slot 30. The original build
glyph is [389,459,708,474]. The live OK [511,498] is measured within
[182,488,840,508].

The next original notice is the asteroid report near Hero’s Waypoint at
native 840. The two measured acknowledgments have no intervening Turn
Complete in this scope. The second OK [511,432] is measured within
[182,422,840,442]. The extractor links these controls to the named notices
only after comparing the corresponding pending and named OK crops in RGB.

Between the two pending native worlds, the four Hive sites (24,28),
(28,28), (28,32), and (32,28) disappear from the native roster. The combined
audit records 361 changed terrain rows, of which 25 have changed contour
words. Each exported contour row gives its native tile and both words,
with both named native boundaries in the audit. The original city records
precede this boundary. Their names are separately attributed to the MY2741
historical source. The notice reports casualties and ten years of reduced energy production.
The indexed coordinates retain both measured transition stages.

Society Grid remains at (17,13), now slot 26, with the Refinery location
index pointing there and replacement queue 131. Its minerals are 17 at
the asteroid and settled MY2940 samples and 29 at MY2941. Both Gaian city
sites persist as slots 39 and 40. The dust word reads 10 pending, 10 settled,
and 9 at MY2941. The three dedicated receipts preserve all 41 city intake
rows and seven treasuries at each boundary.

The final original census is 41 cities and 182 actors. Capital Aerospace
Complex remains queued at −29 with 39 minerals and facility 29 absent.
Oak has queue −24 with 58 minerals. The final research targets and labs
are Gaian 11 and 130, and Hive 88 and 1864. The annual readbacks show no
newly owned technology IDs.

Run from `tools/behavior-tests`. The output is a new normalized file
outside the owner seal. The extractor prints its SHA-256. Use
`--expected-sha256 77989a1fbd62a8ed201bc17721426cdbc7f68141b252440cd936e182ad357b5d`
to check a fresh reproduction.

```sh
python3 -m state_trace.post_retirement_t840_extract --root "$T840_SEAL" --out "$NORMALIZED_JSON"
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_post_retirement_t840
```

Save840 has 237768 bytes and SHA-256
`f7ceef46888c0db80669ce63f047bc0d48e09df1673b75f625cef38d2b04a4a9`.
