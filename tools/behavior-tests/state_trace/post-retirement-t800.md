# Original Crossfire T790–T800

This package projects one uninterrupted original campaign from the T790 overlap
at MY2891 through the verified T800 map at MY2901. It includes eleven settled
years, 30 named native boundaries, all seven faction slots, native actor and
city locations, queues, annual research and both original Save Game receipts.
The [normalized archive](post-retirement-campaign-observations/citizen-gaian-my2901.json)
contains 19 distinct native worlds and 79 measured rectangles. It retains a
digest of every full tile grid and direct packed terrain at the focal site.

The native design 70 Formers begins held at Children of Earth. The first
activation confirms Colony Pod slot 20. The second confirms the Formers at
slot 140. Three original north steps and an ordinary movement reset reach the Gaian tile (0,32),
outside both recorded city workable areas. The original Planetary Ecologist
form offered Continue with Cancel action initially selected. The actual
Continue and OK inputs have measured form geometry. The committed order 15
starts at work 2 with the Farm still present. The settled work samples reach
4, 6, 8 and 10 before completion at native 797 changes the item word from
`0x20108402` to `0x20100422`.

The original help Close and Terraform Remove Fungus controls have separate
paint receipts. Order 14 begins at work 2, reaches work 4 and clears at native
800. The resulting word `0x20100402` retains the other bits and the Farm
remains absent. The selected original actor at verified native 801 is slot
136, owner 1, design 70, home 44, at (0,32). Native slot numbers are stage
readbacks. These work counts describe the observed route.

The separate native 799 Orbital Spaceflight award and Advanced Spaceflight
card choice record acquisition 77 and new target 66. The final Gaian and Hive
lab readings are 14 and 1825, respectively. Chooser OCR preserves the
original imperfect `RRAIN` read. Keyboard and other journal actions without a
qualifying measured rectangle are retained by receipt without a geometry link.
The two measured secondary clicks have direct stage receipts. The form OK points to the measured original form
before focus changed.

From `tools/behavior-tests`, the owner can project from the sealed directory.
The command creates a new file outside the seal and emits its SHA-256. After
verification, use `--expected-sha256 e2cf91ef0b53bd0d6ce0b93d1488b059b54f1334753c2b70cd55847889eeaf37`.

```sh
python3 -m state_trace.post_retirement_t800_extract --root "$T800_SEAL" --out "$NORMALIZED_JSON"
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_post_retirement_t800
```

The extractor checks receipt digests and raw save bytes within the owner seal. The T800 save is 237812 bytes with SHA-256
`2dcfda5607324da8be0891c070762610b6fc44787a7280e5000ae1fc297876fd`.
