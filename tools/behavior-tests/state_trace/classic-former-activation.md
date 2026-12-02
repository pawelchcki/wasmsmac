# Original Classic Former activation and cancellation

Every branch repeats its full 15-checkpoint original
[Classic automation prefix](classic-former-automation.md) before the
keyboard Activate input. The original starts this additional observation
at settled MY2105 with no active unit. The scene uses the same physical
1024×768 display, camera and cursor as its earlier measured case.

On Automatic Fungus Removal, A opens the Operations Director with unit
type Formers, the automatic Remove Fungus order and four turns remaining.
Never Mind is selected by default. The Cancel Orders row at
`[182,382,839,402]` is selected through (310,392). The two observed modal
states preserve order 14, work 6 and movement spent 3. Clicking OK at
(510,444) in the measured `[182,434,839,454]` control activates the same
Former at (39,53), clears order and automation, leaves work 4 and records
movement spent 0. Xenofungus and the full terrain census are unchanged.
The [Alien Crossfire case](gaian-former-automation-contract.md) samples
the same work and movement values on its separate map.

After the automatic Sensor Array completes at (37,53), A activates
Former slot 1 and clears native automation bit `0x200` with no modal.
The Sensor Array and all other tiles stay unchanged. The worker keeps
movement spent 3. This also matches the sampled Crossfire activation.

The two branches use separate pairs of fresh originals and contain four
additional checkpoints. All native faction/actor records, reserves and
terrain digests accompany each stage. Fully Automate activation remains
outside this Classic result.

[Cases](cases/classic-former-activation.json) ·
[Recorder](classic_former_activation_original.py) ·
[Original observations](observations/smac-gog-classic-former-activation.json) ·
[Asset-free verifier](../test_classic_former_activation_reference.py)

```sh
python3 -m unittest discover -s tools/behavior-tests -p test_classic_former_activation_reference.py -v
```
