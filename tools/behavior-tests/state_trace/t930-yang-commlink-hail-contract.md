# Original TRACE930 Yang Commlink hover and hail attempt

Two fresh GOG Alien Crossfire processes under Wine 11.20 use the original 1024×768 selector to load the sealed TRACE930.SAV at Mission Year 3031, native turn 931. The [fixture](cases/t930-yang-commlink-hail.json) pins the save, the source seal and the independently repeated earlier [Commlink Quit case](sunspot-commlink-quit-replay-contract.md). The [recorded observation](observations/smacx-gog-2.0-t930-yang-commlink-hail.json) has five checkpoints at the same native turn.

| Original action | Observed location and outcome |
| --- | --- |
| Open Commlink | The original (961,539) click is inside the HUD button [908,533,1014,547]. The native Commlink list [886,357,1024,513] opens and Yang is visible. |
| Move the pointer to Yang | The original pointer readback is (924,373) within the painted Yang text [897,369,932,378]. The row highlight appears at [887,363,1024,381] before a click. |
| Click Yang once | The actual click repeats (924,373), the same measured action that initiates the [wide original Hive opening](hive-commlink-negotiation.md) in its own fixture. This late save keeps the row highlight and Commlink list visible. The sampled modal, Commlink call, diplomacy session and peer fields all read 0 for at least 6 seconds following the click. |
| Close Commlink | The same (961,539) click hides the list and restores the measured map controls with the camera target at (35,1). |

The open list shows `1. YANG`, `TREATY` at [974,369,1015,376], and `VOTES: 17` at [927,500,983,507]. The native Council control remains at [896,474,1017,492]. Coordinates are top-left viewport pixels. The two runs preserve the same reloaded seven-faction world, 41 cities, 313 actors, 1,600 tiles, treasury and directed relationships, research, production queues, city intakes, projects, prototypes and active selection. The complete private polls retain individual samples and screenshots with measured elapsed time.

The sampled result establishes a contact row that responds to hover without opening a dialogue in this save. The earlier Sunspot notice belongs to the separate uninterrupted native 922 chronology. The cause of the MY3031 result and the current Sunspot countdown remain unobserved. Sound and transient events between the recorded samples remain outside this trace.
