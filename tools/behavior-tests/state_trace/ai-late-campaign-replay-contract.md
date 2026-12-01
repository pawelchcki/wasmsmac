# Original MY2451 reload, Weather Paradigm and University eradication

A fresh pinned Alien Crossfire original loads `TRACE350.SAV` from a private
copy. The 222656-byte file has SHA-256
`389d096b7eec7b76d6e123c62294163428a8209b0cadc8a84223e949f8fa7255` and its
original Save Game receipt records native turn 351, MY2451. The source
campaign used the declared seed-1 40×80 farm/resource map, Citizen difficulty,
stock factions and directed research. The case pins hashes for the save,
world receipts, the source campaign and the two primary modal receipts.
[Case](cases/ai-late-campaign-replay.json)

The original Load selector selects that file at 1024×768. Its summary confirms
MY2451. Hold and Turn Complete advance through MY2461. The replay captures
all seven faction slots, the living flags, native units, city ownership,
queues, complete directed relations and original map coordinates. Each
settled replay world compares against the corresponding private uninterrupted
receipt. The published trace includes the complete loaded world, city locations and the
seven faction slots at each checkpoint, four measured modal states, and scoped
target comparisons with the primary. Full replay worlds and differences are
captured privately at each checkpoint. Save bytes, original screenshots and
full primary receipts stay private. Viewport bounds are half-open pixels.

| Original event | Uninterrupted source | Fresh replay |
| --- | --- | --- |
| Lal authorizes Weather Paradigm | Native MY2456, pending MY2457 | Native MY2456, pending MY2457 |
| University eradication notice | Native MY2460, pending MY2461 | Native MY2459, pending MY2460 |

While the Weather Paradigm notice is open, Peacekeeper base slot 6 at
`(14, 60)` is already on native project −72 with seven minerals. The
original Netflash text identifies this as authorization. The subsequent
replay acknowledges the Synthetic Fossil Fuels breakthrough and chooses
Polymorphic Software from the three visible original research cards.

At the Security Chief notice, the native date still reads MY2459 and the
transition is waiting for acknowledgment. The University alive flag is
already clear, its owned base count is zero, and the last city, base slot 13
at `(17, 1)`, belongs to Spartans slot 5. The original HUD confirms MY2460
on settlement. The replay still records the transfer and dead faction slot
at MY2461. The uninterrupted source shows the same ownership and living
flag change in the following transition.

The freshly loaded native world matches the source's native world, queues,
prototypes, location list and map tiles at MY2451. Actor and tile states
already diverge from the primary at MY2452. Wider independent replay results
also vary. Two repeatable variants end MY2460/MY2461 with 45/44 or 43/43 units.
The 45/44 variant includes a neutral Spore Launcher at `(15, 55)` and Mind
Worms at `(14, 58)` in MY2460. The launcher is still present in MY2461. Other
fresh runs with the same unit counts also differed in unrelated actor
positions, research and resource readings. All observed variants preserve the
same transfer, alive flag and original modal timing. The repeat gate covers
those shared observations and physical controls. The full snapshots retain
the variable states. The timing measurements are native turn boundaries.
Wall-clock durations and the cause of replay variation remain open.

[Original observation](observations/smacx-gog-2.0-ai-late-campaign-replay.json)

```sh
python3 tools/behavior-tests/original_locations.py --match ai-late-campaign-replay --kind all
```
