# Original Classic Planetary Datalinks at 800×600

Two fresh sequential sessions generate and load the original Conquer save, then open Planetary Datalinks from Headquarters on a physical 800×600 display. The first three checkpoints match the earlier compact map and Headquarters route. The following ten capture the original library, two ways of following a link, and the return to the map. [Conquer save](classic-conquer-save-resume.md) · [Compact Headquarters](classic-reports-viewport.md)

| Original input | Measured result |
| --- | --- |
| Headquarters → Datalinks | All Categories is selected. The article is Zone of Control, while the 20 visible library rows start at `'Copter`. |
| Tech Advances | Adv. Ecological Engineering is the selected first row. The technology card is at `[416, 115, 592, 259]` and the Fusion Power link at `[247, 141, 397, 181]`. |
| Fusion Power link → Back | Fusion Power becomes the last visible row and the library starts at Biomachinery. The original paints the Fusion Power card and the Pre-Sentient Algorithms link outline. Back restores the first Tech Advances card and list. |
| Library Down → Up | Down moves Advanced Military Algorithms to the first visible row while Adv. Ecological Engineering remains open. The thumb moves from y=54 to y=56. Up restores the prior row and thumb. |
| Back → Probe teams → Back | Back restores Zone of Control under Basic Concepts. Its inline Probe teams link at `[251, 168, 338, 179]` opens Probe Team in Basic Unit Types. This article has its own scrollbar and a 13-row library. Back restores the Basic Concepts list and Zone of Control. |
| Exit | The original closes Datalinks and restores the measured MY2169 Conquer map and HUD controls. The minimap water paint changes from `[655, 472, 715, 503]` to `[656, 472, 715, 502]` on this redraw. |

The trace indexes 1,075 viewport rectangles and 234 map-space points, counting repeated checkpoint locations separately. The rectangles are half-open viewport pixels. They cover all 16 category buttons, the visible library rows and selection, pane frames and headings, article and quotation glyph bands, technology links, card outlines, painted connectors, the Probe Team illustration, both kinds of scrollbar, and Back and Exit. The native Conquer guard checks the original projection of all seven player slots, six bases, nine units, and three selected terrain tiles at all 13 checkpoints. The source save bytes remain intact throughout the route.

Other category destinations, unexercised links, article scroll inputs, native Classic Datalinks control state, rendering timing and audio remain open. Raw screenshots and original saves stay private.

[Case](cases/classic-datalinks-viewport.json) · [Recorder](classic_datalinks_viewport_original.py) · [Repeat-verified observations](observations/smac-gog-classic-datalinks-viewport.json) · [Asset-free tests](../test_classic_datalinks_viewport.py)

## Reproduce

Use the pinned Classic installation, Wine, Xvfb, xdotool, ImageMagick and Tesseract, with the repository's [original capture environment](../README.md#capture-or-compare-with-the-original).

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-datalinks-viewport.json \
  --command 'python3 tools/behavior-tests/ui/classic_datalinks_viewport_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/classic-datalinks-800-raw' \
  --output /tmp/smac-gog-classic-datalinks-viewport.json --timeout 550 --repeat 2 --jobs 1

PYTHONPATH=tools/behavior-tests python3 -m unittest test_classic_datalinks_viewport
```
