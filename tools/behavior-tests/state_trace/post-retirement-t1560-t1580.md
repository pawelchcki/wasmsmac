# Original Crossfire T1550–T1580

The three archives cover MY3651–3681 in one authenticated recovery epoch.
Each interval has 11 strict settlements, ten ordinary turns, seven faction
slots, 37 cities and 2,048 actors. Each new archive verifies the preceding
archive, save receipt and shared settlement.

Run from `tools/behavior-tests`. Set `prior` to the frozen MY3651 normalized
archive and `typed_dir` to the directory of the owner-projected typed JSON
files. Run in an empty scratch output directory by setting a separate
`output_dir`. To reproduce the alternate chain, set `scope=recovery` and
use a fresh output directory and the same frozen MY3651 prior.

```sh
scope=original
for turn in 1560 1570 1580; do
  out="$output_dir/t$turn.json"
  python -B -m state_trace.post_retirement_t1560_t1580_extract \
    --turn "$turn" --typed "$typed_dir/wasmsmac-t$turn-typed-$scope-facts-dec02.json" \
    --prior-archive "$prior" --out "$out" || break
  prior="$out"
done
```

For focused private verification, set `CROSSFIRE_T1560_T1580_TYPED_DIR` to the
typed fixture directory and `CROSSFIRE_T1560_T1580_PRIOR` to the frozen
MY3651 archive. Then run `python -B -m unittest -v test_post_retirement_t1560_t1580`.
With the fixture variables unset, only the public calendar and pin check runs.

| Archive | Bytes | SHA-256 |
| --- | ---: | --- |
| T1560 | 5,175,308 | `4208306f624e566418cc1f179ba01812d265dbb1de1ebbbc98e0542973125d8b` |
| T1570 | 5,153,620 | `0783232e3ab399643880c40f4bb49124dbd721e522c416cc09b92a083394b95a` |
| T1580 | 5,176,725 | `6daac405d394a7c7413623c3926394e65182d1074ed7d8b3e4fbad68602f93cc` |

`audit.growth_city_samples` retains strict checkpoint and frame receipts,
city names and coordinates, native city rows, stored intakes and raw-row
hashes. The capital grows in MY3655, MY3665 and MY3675. Both T1580 typed city
receipts and strict worlds show Oak at population 6 in all 11 samples.

`audit.ui_measurements` and the Market episode preserve all seven faction
brackets, the independently observed pending clocks and the painted dates.
The MY3660 Hive reserve comparison is an observed pair of values. The Morgan
Collections build notices have their own native receipts and acknowledgments.

`audit.episodes` retains the research and Pholus project paint, native clocks
and exact receipts. Acknowledgment records preserve actual journal points
and pre-click digests. The `input` link requires equality with the measured
frame digest. Named paint and actual input evidence remain available for
owner-side regional verification when their full-frame digests differ.
