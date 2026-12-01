"""Observe original Needlejet damage writes after the verified capital return."""

import argparse
import hashlib
from pathlib import Path
import sys

SOURCE = Path(__file__).resolve()
sys.path[:0] = [str(SOURCE.parent), str(SOURCE.parents[1])]

import ai_hive_needlejet_return_win as near


turn, combat = near.turn, near.combat
DAMAGE_OFFSET = 16
DR3_MODE_MASK = 0xF0000000
DR3_BYTE_WRITE = 0x10000000


class AircraftRepairObserver(near.CapitalReturnObserver):
    def arm(self, slot):
        self.damage_watch = None
        super().arm(slot)

    def observe_hit(self):
        ctx = self.context()
        hit = ctx.Dr6 & 15
        year = self.word(turn.CURRENT_TURN)
        if hit == 8 and self.damage_watch is not None:
            if ctx.Dr3 != self.damage_watch or (ctx.Dr7 & DR3_MODE_MASK) != DR3_BYTE_WRITE:
                raise RuntimeError('Original aircraft damage write changed the checked hardware operand')
            actor = self.actor()
            self.emit('air-damage-write', actor=actor, turn=year, active=self.word(turn.ACTIVE_FACTION),
                      unit_count=self.word(combat.UNIT_COUNT), base_count=self.word(combat.BASE_COUNT))
            ctx.EFlags |= turn.RESUME_FLAG
            ctx.Dr6 = 0
            ctx.flags = turn.CONTEXT_CONTROL_DEBUG
            turn.ensure(self.api.Wow64SetThreadContext(self.info.thread, turn.c.byref(ctx)))
            return
        super().observe_hit()
        if (self.damage_watch is None and year == 2 and hit == 1 and ctx.Eip == turn.ENEMY_TURN
                and self.word(ctx.Esp + 4) == 0):
            actor = self.actor()
            if (self.pending is not None or actor['damage'] != 0 or (actor['x'], actor['y']) != (1, 3)):
                raise RuntimeError('Original aircraft damage watch requires the verified healthy capital arrival')
            self.damage_watch = self.unit_position + DAMAGE_OFFSET
            ctx = self.context()
            ctx.Dr3 = self.damage_watch
            ctx.Dr7 = (ctx.Dr7 & ~DR3_MODE_MASK) | DR3_BYTE_WRITE
            ctx.flags = turn.CONTEXT_CONTROL_DEBUG
            turn.ensure(self.api.Wow64SetThreadContext(self.info.thread, turn.c.byref(ctx)))
            checked = self.context()
            if checked.Dr3 != self.damage_watch or (checked.Dr7 & DR3_MODE_MASK) != DR3_BYTE_WRITE:
                raise RuntimeError('Original aircraft damage watch failed its hardware readback')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('executable', 'events', 'arm', 'stop'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    exe = args.executable
    if exe.stat().st_size != turn.EXECUTABLE_SIZE or hashlib.sha256(exe.read_bytes()).hexdigest() != turn.EXECUTABLE_SHA256:
        raise RuntimeError('Unsupported original aircraft repair executable')
    with args.events.open('x', buffering=1, encoding='utf-8') as output:
        AircraftRepairObserver(output).run(exe, args.arm, args.stop)


if __name__ == '__main__':
    main()
