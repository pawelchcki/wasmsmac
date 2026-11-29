# Original Field Gun fire on a Hive Scout under Truce

This installed GOG Alien Crossfire case runs at physical 1024×768. Each
recording replays the 21 accepted [Field Gun birth checkpoints](design-workshop-heavy-artillery.md).
The original uses the same seed-1 Citizen Gaian opening, flat arid 40×80 map,
and declared private Gaian `Physic`, `Poly` and +100-credit start. At the
end of that prefix the named Field Gun is live unit 7 at Gaia's Landing
(19,67) in MY 2102, with its move available.

The first additional checkpoint opens the original Scenario Editor score
warning. The default is No. Selecting Yes enables the editor and marks the
game as editor-used. View mode identifies the clicked empty tile as (21,67)
in both the original HUD and native camera state. The Scenario → Create Unit
dialog allows selecting Hive in the original Player picker and Scout Patrol
in the original unit picker. Placement creates the original runtime unit 8
for the Hive at that exact tile with no home base, damage, order or movement
spent. All eight preceding actors stay in their native positions. The
installed original opens Chairman Yang's Channel 10 immediately. Choosing
No, close the channel leaves mutual Truce and known contact, with recorded
raw relationship words `0xC801000C` in both directions. Ctrl+K disables the
editor for the remainder of the case.

The Field Gun's real Action menu exposes Long Range Fire and its F key.
The recorder reads the original camera projection and measures the red
part of the painted targeting reticle when the pointer reaches the
occupied tile. Clicking it opens the Protocol Director's Vendetta question
with Cancel focused. Accepting Cancel preserves the Truce, both unit
records, both tiles and the available move. Invoking Long Range Fire a
second time at the same tile opens the same question. Moving focus to
Pronounce Vendetta leaves the Truce and actors unchanged until confirmation.

Confirming the second question clears Truce and sets mutual Vendetta.
The original combat cards name Field Gun and Hive Scout Patrol. Both
cards show strength 1.50, and the defender card shows Open Ground +50%.
The Field Gun remains at (19,67), spends 3 movement in raw native units and
loses active selection. The Hive Scout stays at (21,67) with zero damage
after the cards close. All other actors, cities, treasuries and design rows
stay fixed through the editor and fire route, with the contact and Vendetta
updates captured across the seven factions. This case covers a confirmed
shot that caused no observed damage. A damaging shot, other target
formations, and editor changes to negotiated terms remain unverified.

The 31 additional checkpoints index 661 viewport rectangles and 644 native
map points. Measured viewport bounds use an upper-left origin and exclusive
right and bottom edges. The native geometry captures both tiles and the camera
projection. The recorded frame size also qualifies every projected viewport point. A private framebuffer sampler captures the transient combat cards
during the confirmation keypress. The recorder reads the native result after
the keypress and separately verifies the restored map. Animation phases,
raw sprites, sound and combat timing are outside this case.

Record two fresh original games with `compare.py record --repeat 2 --jobs 1`
using the original adapter and an owner-only artifact directory. Private
original assets, runtime files and raw screenshots are needed only for
recording. The focused `test_workshop_artillery_target.py` suite checks
the frozen evidence without them.
