# Original University Secrets and bonus research award

The pinned GOG Alien Crossfire executable repeats the seed-1 stock Gaians/Citizen campaign on the 40×80 arid map. The player holds Gaian units and advances ordinary original turns. The recorder checks every available stock checkpoint through MY2127. The watched original research contribution comes from University Base, native slot 2 at [12,8]. [Frozen stock campaign](ai-rival-expansion-stock.md)

| Native MY2126 phase | Observed University state |
| --- | --- |
| Capital contribution | Three labs raise stock from 21 to 24 against a requirement of 22 for Secrets of the Human Brain (48). |
| First ownership write and displayed notice | The target becomes −1. The University owns 48, has 24 labs and still lacks Ethical Calculus. |
| Original OK and acquisition return | The original returns from its first award. The next measured chooser entry has zero labs. |
| Additional choice and award | The chooser returns Ethical Calculus (44). The original acquisition receives faction 3, technology 44 and two zero arguments, then writes the associated ownership bit. |
| Next research target | The second chooser returns Industrial Base (1). The research routine returns with target 1, both newly owned technologies and zero labs. |

The observer verifies original direct calls and saved return stacks. At each award the changed bit in the full native technology ownership bitmap is the University bit for the observed technology. The open-notice checkpoint and debugger event prefix place the UI between the first ownership write and its acquisition return. Ethical Calculus is acquired at zero labs while the target remains unset. The choice scores and eligibility of other bonus technologies remain unobserved.

Three checkpoints include all seven factions, their bases and every occupied unit record. Actor counts are 12 before the turn, 11 with the notice open and 8 after the turn settles. Each state includes native map coordinates and a recoverable 1,600-tile census. The observer measures the original 1024×768 title, two text lines, frame rails and the OK control and glyph, then clicks that measured control. The settled Gaian map frames retain four measured glyphs each. Painted rival actors and the full frame timeline remain unobserved. The recorder requires two fresh repeats of 13 native events and three projected worlds. Original raw screenshots and debugger traces stay private.

```sh
python tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/ai-university-bonus.json \
  --command "python tools/behavior-tests/state_trace/ai_university_bonus_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output tools/behavior-tests/state_trace/observations/smacx-gog-2.0-ai-university-bonus.json \
  --repeat 2 --jobs 2 --timeout 600
```
