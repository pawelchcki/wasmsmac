# Original TRACE950 Super Former improvements

The original GOG Alien Crossfire Workshop route starts from the same
protected TRACE950 save as the [Super Former production and support
capture](workshop-t950-super-former-stock-contract.md). A fresh original
process repeats the accepted Load, Workshop Apply, unit birth and field
route before choosing each improvement. The original size is 1024×768.
The resulting Gaian design 72 works at native tile `[5,37]` with its
native home at Oak slot 39. The work tile projects to `[576,288]`.

| Original Terraform menu | Actual click | Native order | Settled work samples after selection | Ordinary advances after assignment | Target item change |
| --- | --- | --- | --- | ---: | --- |
| Construct Bunker (3 turns) | `[315,151]` | 11 | 4, 8, 0 | 2 | adds `0x800` |
| Construct Airbase (5 turns) | `[315,171]` | 12 | 4, 8, 12, 16, 0 | 4 | adds `0x40000` |
| Construct Echelon Mirror (6 turns) | `[315,291]` | 17 | 4, 8, 12, 16, 20, 0 | 5 | adds `0x800000` |

The first work sample comes from the same original year as the click.
The movement-spent field reads three in each settled work sample. The pending original
Operations Director and Chief Economist notices preserve the previous work
sample and target items. The first settled completion clears work and the
order, retains the original Farm and changes the target's item word.
Each checkpoint records the original actor, its city and the native world
across seven faction slots. The native worker's runtime slot can shift
with rival changes. The observer retains the original slot, owner, design
and home fields at each checkpoint. The viewport catalogue links the
original inputs with their same-stage controls.

The result covers the selected original stock rules, this authored
worker and this existing land Farm. The effect of an Airbase on air
operations, a Bunker on combat and a Mirror on adjacent energy need
separate original cases. Renderer asset choice and exact animation
pacing also have their own trace scopes.

Use the existing original runtime, a guarded owner-only TRACE950 source
and fresh owner-only artifact storage for field replay. The same ordinary
recording command accepts the two-case military suite and the independent
one-case Mirror suite through their respective original adapters.

```sh
python3 tools/behavior-tests/compare.py record --repeat 2 --timeout 600 \
  --cases tools/behavior-tests/state_trace/cases/workshop-t950-military-terraforming.json \
  --output "$SMAC_PRIVATE_RECORDING" \
  --command "python3 tools/behavior-tests/state_trace/workshop_t950_military_terraforming_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --inputs $SMAC_PRIVATE_TRACE950 --artifacts $SMAC_PRIVATE_ARTIFACTS"
python3 -B -m unittest discover -s tools/behavior-tests -p test_workshop_t950_military_terraforming_reference.py
```

[Military observations](observations/smacx-gog-2.0-workshop-t950-military-terraforming.json) ·
[Mirror observations](observations/smacx-gog-2.0-workshop-t950-echelon-mirror.json)
