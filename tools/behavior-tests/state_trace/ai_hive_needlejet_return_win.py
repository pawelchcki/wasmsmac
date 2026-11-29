"""Observe the original adjacent-launch Hive Needlejet through two AI phases."""

import argparse
import hashlib
from pathlib import Path
import struct
import sys

SOURCE = Path(__file__).resolve()
sys.path[:0] = [str(SOURCE.parent), str(SOURCE.parents[1])]
import ai_hive_needlejet_win as prior

combat, movement, turn = prior.combat, prior.movement, prior.turn


class CapitalReturnObserver(prior.NeedlejetObserver):
    def arm(self, slot):
        airplane, scout = self.unit(slot), self.unit(0)
        if ((slot, self.word(turn.CURRENT_TURN), self.word(combat.UNIT_COUNT), self.word(combat.BASE_COUNT))
                != (2, 1, 8, 7) or self.read(0x00400000, 2) != b'MZ'
                or (airplane['owner'], airplane['prototype_id'], airplane['x'], airplane['y'], airplane['damage'])
                    != (2, 128, 1, 5, 0)
                or (scout['owner'], scout['prototype_id'], scout['x'], scout['y'], scout['damage']) != (1, 2, 21, 67, 0)
                or self.read(turn.UNIT_TABLE + 39, 1) != b'\x04'):
            raise RuntimeError('Original near Needlejet observer armed outside its verified initial actor state')
        design = prior.DESIGNS + airplane['prototype_id'] * prior.DESIGN_STRIDE
        if (self.read(design, 32).split(b'\0', 1)[0] != b'Gun Penetrator'
                or self.word(design + 32) != 0 or self.read(design + 36, 4) != bytes((5, 0, 0, 1))):
            raise RuntimeError('Original near Needlejet observer requires the engine-generated Hive design')
        call = self.read(movement.ENEMY_VEHICLE_RETURN - 5, 5)
        if call[0] != 0xE8 or movement.ENEMY_VEHICLE_RETURN + struct.unpack_from('<i', call, 1)[0] != movement.ENEMY_VEHICLE:
            raise RuntimeError('Original near aircraft action caller does not match its return edge')
        self.slot = slot
        self.unit_position = turn.UNIT_TABLE + slot * turn.UNIT_STRIDE
        hooks = (turn.ENEMY_TURN, movement.ENEMY_VEHICLE, combat.BATTLE_FIGHT_2, self.unit_position, 0, prior.shared.WATCHES)
        turn.ensure(self.api.SuspendThread(self.info.thread) != 0xFFFFFFFF)
        try:
            self.previous_registers = self.registers(self.context())
            self.replace_registers(hooks)
            actual = self.registers(self.context())
            if actual[:4] != hooks[:4] or actual[5] != hooks[5]:
                raise RuntimeError('Original near Needlejet hardware watches failed readback')
        finally:
            turn.ensure(self.api.ResumeThread(self.info.thread) != 0xFFFFFFFF)
        self.pending = None
        self.emit('ready')

    def actor(self):
        actor = super().actor()
        if (actor['owner'], actor['prototype_id']) != (2, 128):
            raise RuntimeError('Original near Needlejet lost tracked owner or design')
        raw = self.read(self.unit_position, turn.UNIT_STRIDE)
        return dict(actor, work=raw[37], home_native_slot=struct.unpack_from('<h', raw, 46)[0])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('executable', 'events', 'arm', 'stop'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    exe = args.executable
    if exe.stat().st_size != turn.EXECUTABLE_SIZE or hashlib.sha256(exe.read_bytes()).hexdigest() != turn.EXECUTABLE_SHA256:
        raise RuntimeError('Unsupported original Hive Needlejet return executable')
    with args.events.open('x', buffering=1, encoding='utf-8') as output:
        CapitalReturnObserver(output).run(exe, args.arm, args.stop)


if __name__ == '__main__':
    main()
