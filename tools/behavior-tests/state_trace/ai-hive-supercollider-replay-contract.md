# Hive Supercollider completion after original TRACE740 reload

Two fresh replays of the pinned GOG Alien Crossfire original under Wine 11.20 load the same 234,276-byte TRACE740.SAV through the original 1024×768 selector. The [fixture](cases/ai-hive-supercollider-replay.json) binds the save, campaign session and uninterrupted comparison checkpoints by SHA-256. The [observation](observations/smacx-gog-2.0-ai-hive-supercollider-replay.json) records eight matching checkpoints from original Load through the settled MY2844 map. Original modal paint and native turn counters are captured separately.

## Observed Hive production and assignment

| Original checkpoint | Native turn | Modal | Proletarian Knot project | Stock | Supercollider location slot |
| --- | ---: | ---: | ---: | ---: | ---: |
| TRACE740 loaded | 741 | 0 | −82 | 170 | −1 |
| Settled MY2842 | 742 | 0 | −82 | 171 | −1 |
| Secrets of the Manifolds notice | 742 | 1 | −82 | 192 | −1 |
| First sampled map after notice and settled MY2843 | 743 | 0 | −82 | 192 | −1 |
| Supercollider completion notice | 743 | 1 | −82 | 1 | 8 |
| First sampled map after completion and settled MY2844 | 744 | 0 | 157 | 1 | 8 |

Proletarian Knot kept owner slot 2, native city slot 8 and map tile (31,1). At the live completion notice, the native location registry already pointed index 12 to city slot 8. The other 63 registry values remain the same through all eight samples. The native queue still shows −82 during the notice and shows the follow-on queue 157 after acknowledgment.

Three actual Turn Complete inputs use (890,584), inside the measured label [839,579,957,589]. The camera target stays at (1,41), with top-left tile (30,28) and native tile pitch 96×48. The original Secrets of the Manifolds notice title is [407,266,612,276] and its OK control [181,342,841,362] receives (511,352). The original Operations Director message naming Proletarian Knot and The Supercollider is [389,413,722,428]. Its OK control [182,442,840,462] receives (511,452). All bounds use top-left viewport pixels.

## Comparison with the uninterrupted campaign

The uninterrupted run and both fresh runs match Proletarian Knot's stock and registry assignment at the five comparable direct registry samples. All 64 values agree at each of those samples. The uninterrupted run records follow-on queue 162 in MY2844. Both fresh runs record 157.

The original Secrets notification identifies the Hive research award. The native Hive record owns technology 84 when the real notice opens. In the first sampled map afterward, the fresh run has target 86, accumulated 249, and technology 86 is still unowned. The comparable uninterrupted MY2843 world owns 86 and has target 56, accumulated 222. Both fresh captures preserve this distinction through settlement.

Private raw captures preserve every native faction, city, actor and terrain location and the original frame for each checkpoint. The observation records the watched city and assignment, all 64 registry values, all seven faction treasuries and actor counts, the original camera, and the measured controls and clicks. The trace measures the completed project and its observed sequel through MY2844. AI decision scoring, the timing inside the intervals between samples, and later production remain unobserved by this case.
