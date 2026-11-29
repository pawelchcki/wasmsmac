# Original Alien Crossfire Applied Physics audio

The directed research source is the original Workshop research setup with its declared Gaian research bonus and fixed map. The recorder checks the original scenario input bytes and compares the factions, research, prototypes, actors and city queues with the earlier original readbacks. Its additional inputs use the actual Audio/Visual controls and preserve the observed research progress and acquisition. [Earlier original research route](design-workshop-research-auto-design.md)

| Original route | Quiet map before breakthrough | Breakthrough | Later measured input |
| --- | --- | --- | --- |
| Voice alone, then wait | Silent | Signal on discovering Applied Physics in MY2105 | A 2.7-second request verifies silence before the original click at `(724,618)`. Output is silent in the sample around that click. |
| All individual audio off, then wait | Silent | Silent at the same research boundary | The same measured original click remains silent. |
| Voice alone, then early OK | Silent | Signal | A new sample begun after the painted next research chooser is visible contains signal. |

The result records the four committed audio switch faces, both research chooser layouts, the breakthrough frame, its artwork and labels, the five quotation line locations, the two icon controls and OK. The left quote-area control face is `[712,603,736,634]`. It is identified by its position. Its action binding remains unconfirmed. The early OK route uses its measured face center `(512,659)` and records the chooser separately from the input window. Viewport rectangles are half-open 1024×768 pixels.

The virtual monitor identifies the original Wine playback stream. The published record classifies complete stereo PCM samples as signal or silence. The recording command requests the listed duration. Raw sample counts, timings, waveforms, images and original quotation text stay private. This case covers one original breakthrough, the specified audio settings and the sampled inputs and windows. Other research advances, device output and the exact narration duration remain open.

One diagnostic original run still contained a brief signal at the first sampled stationary map frame. The recorder waits for a measured quiet window before pressing Turn Complete. The diagnostic sample stays in the private record.

[Declared cases](cases/crossfire-research-voice.json) · [Paired observations](observations/smacx-gog-2.0-crossfire-research-voice.json) · [Tests](../test_crossfire_research_voice.py)

Run from the repository root. [Original capture environment](../README.md#capture-or-compare-with-the-original)

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/crossfire-research-voice.json \
  --command 'python3 tools/behavior-tests/ui/crossfire_research_voice_original.py --assets /path/to/smac-assets --wine /path/to/wine --artifacts /tmp/original-research-voice' \
  --output /tmp/smacx-gog-2.0-crossfire-research-voice.json \
  --timeout 600 --repeat 2 --jobs 1

PYTHONPATH=tools/behavior-tests python3 -m unittest test_crossfire_research_voice
```
