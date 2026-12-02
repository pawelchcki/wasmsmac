# Original Crossfire T1580–T1600

Two windows cover MY3681–3691 and MY3691–3701 in the authenticated recovery
epoch. Each retains 11 strict settlements, ten ordinary turns, seven faction
slots and 37 cities. T1600 opens on the exact frozen T1590 terminal world and
Save anchor. T1600 also retains the distinct 2,041 and 2,040 actor samples
at MY3693 and MY3694.

From `tools/behavior-tests`, set `typed_dir` to the owner-projected fixture
directory, `prior` to the frozen MY3681 archive, and `output_dir` to an
existing scratch directory with unused output paths.

```sh
scope=live
python -B -m state_trace.post_retirement_t1590_t1600_extract \
  --turn 1590 --typed "$typed_dir/$scope-1590.json" \
  --prior-archive "$prior" --out "$output_dir/citizen-gaian-my3691.json"
python -B -m state_trace.post_retirement_t1590_t1600_extract \
  --turn 1600 --typed "$typed_dir/$scope-1600.json" \
  --prior-archive "$output_dir/citizen-gaian-my3691.json" \
  --out "$output_dir/citizen-gaian-my3701.json"
```

Repeat with `scope=mirror` in a fresh output directory. Set
`CROSSFIRE_T1590_T1600_TYPED_DIR` and `CROSSFIRE_T1590_T1600_PRIOR` to run
the private fixture checks with
`python -B -m unittest -v test_post_retirement_t1590_t1600`. The calendar
and archive seam check also runs with both variables unset.

| Archive | Bytes | SHA-256 |
| --- | ---: | --- |
| MY3691 | 5,176,600 | `6f65ee3c7b0fd8e64ae9cb81254c9a53cb7efb66fc0d8e74b6761f8d88a01cd3` |
| MY3701 | 5,190,244 | `c4ac15c9c1f7872e1850f939c1805b603a43bdf67d9fd93cf519b55accdbcb61` |

`audit.growth_city_samples` holds the city rows, measured intakes and
typed receipt and raw-row hashes. Oak grows from six to seven at MY3682.
`audit.ui_measurements` retains ten Market measurements per window and
seven then ten paired Civil Disorder phases. The acknowledgment preserves
the actual point and pre-click digest. An `input` link requires the full
pre-click frame digest to match the measured paint digest.

The Oak reset episode preserves the five native samples and signed
owner-projected design deltas at the Market boundary. The typed bundle
supplies no full pending design distribution. The separately derived
`strict_hive_design_counts` come from the complete MY3694 and MY3695
settled rosters, with each world's receipt and digest. The observed stocks
and census describe those sampled stages.
