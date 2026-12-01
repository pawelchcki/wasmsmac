# Original Prometheus Virus outbreak at New Jerusalem

Four checkpoints in one original Alien Crossfire Citizen campaign cover the settled MY2533 map, the actual MY2534 Operations Director notice, the settled year after the actual OK click, and MY2535. The source is the same seven-faction Gaian farm-map campaign, with the original turn-430 Save Game receipt, session and recorder digests, and an exact source frame and world digest for each checkpoint. The observation keeps all seven faction slots even when inactive, every native city and actor, city queues and faction designs. The grid digest covers original tile readback. Locations use staggered original map tiles or half-open top-left pixels in the original 1024 × 768 viewport.

The Operations Director names Prometheus Virus at New Jerusalem, says nearby bases within four squares are affected, and describes a medical-facility exception. The original OK control occupied `[182, 422, 840, 442]` and was clicked at `[511, 432]`. This record preserves the wording and measured glyph rectangles. It includes no independent test of the radius formula or medical exception.

| Original city | Owner | Native slot and tile | MY2533 | Pending MY2534 | Settled MY2534 | MY2535 |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| New Jerusalem | Spartans | 5, `[9, 13]` | 8 | 4 | 4 | 5 |
| Nearby city | Hive | 2, `[12, 8]` | 4 | 2 | 2 | 2 |

These were the only population decreases across the 24 cities between the MY2533 and pending MY2534 checkpoints. The original had already reached native turn 434 and both reductions were visible in the native readback before OK. The next settled year showed New Jerusalem at population 5. The trigger calculation, health facility checks and attribution of other changes during the surrounding turns remain unobserved by this excerpt. This is a single-campaign observation. It establishes neither independent original repeatability nor candidate agreement.

```sh
python3 tools/behavior-tests/state_trace/prometheus_campaign_record.py validate tools/behavior-tests/state_trace/prometheus-campaign-observations/citizen-gaian-my2534.json
PYTHONPATH=tools/behavior-tests python3 -m unittest discover -s tools/behavior-tests -p test_prometheus_campaign_record.py
```
