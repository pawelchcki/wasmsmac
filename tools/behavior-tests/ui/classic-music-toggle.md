# Original Classic MUSIC toggle and software audio

Two fresh stock Classic originals reach the [Gaian MY2101 landing](classic-landing-locations.md). Ctrl+P opens Preferences and the actual **Audio/Visual Preferences** tab opens the four volume controls. The trace uses painted Classic settings and locates the tab, checkboxes, four volume faces and sliders, Cancel, and OK.

| Original step | Measured control or visible state | Software audio |
| --- | --- | --- |
| Open Audio/Visual Preferences | Tab `[195,248,409,268]`, MUSIC ON | Signal |
| Click MUSIC | Toggle `[421,506,541,526]` becomes MUSIC OFF | Silence |
| Click Cancel and return to the map | Cancel `[195,510,409,530]` | Silence |
| Reopen Audio/Visual | MUSIC ON is visible again | Silence |
| Select MUSIC OFF again and confirm | OK `[195,487,409,507]` | Silence on the map |
| Reopen after OK | MUSIC OFF | Silence |
| Click MUSIC to restore ON | Toggle `[421,506,541,526]` | Signal while the panel is open |
| Confirm and reopen again | MUSIC ON persists in the session | Signal on the map and in Preferences |

Cancel restores the visible MUSIC ON label while the subsequent sampled output stays silent. Explicitly switching MUSIC on after the confirmed off state restores output in the measured window. MAIN, VOICE and SFX stay visibly ON throughout. Their independent audio effects and cold restart persistence are outside this trace.

Each original uses a separate software monitor. The recorder verifies a single `terran.exe` stream at both edges of twelve complete 44,100 Hz stereo PCM windows per path. The sampled windows follow an 800 ms idle wait with a 2.2-second recording request. Raw waveforms, full original actor and map data, and screenshots stay private.

The 16 UI and audio checkpoints match across both runs. Within each original, all seven faction slots, seven bases and seven actors, their native positions, sampled production and every captured tile's item and landmark fields remain unchanged. The two fresh stock maps have different native layouts. The Gaian base and unit are at `(30,40)` and `(79,43)` in the respective runs, and the observation keeps all seven native faction sites per run. No turn advance or Save Game input occurs.

[Declared case](cases/classic-music-toggle.json) · [Original observations](observations/smac-gog-classic-music-toggle.json) · [Asset-free verifier](../test_classic_music_toggle_reference.py)
