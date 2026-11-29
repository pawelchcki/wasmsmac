"""Observe the same original Hive Needlejet after its recorded first flight."""

import argparse
import hashlib
from pathlib import Path
import struct
import sys

SOURCE = Path(__file__).resolve()
sys.path[:0] = [str(SOURCE.parent), str(SOURCE.parents[1])]
import ai_hive_needlejet_win as prior


combat, movement, turn = prior.combat, prior.movement, prior.turn
OWNER, DESIGN, END = 2, 128, 3
COORDINATE_ENABLE = 0x40
AIR_TURN_COMPARE = 0x00599090
CHASSIS_LIMIT = 0x0094A37A
CHASSIS_STRIDE = 144
DESTROY = 0x005C0B00
DESTROY_RETURN = 0x00599334
REMOVE_RETURN = 0x005C0C24
CRASH_LABEL = 0x00690058


class NeedlejetContinuationObserver(prior.NeedlejetObserver):
    def __init__(self, output):
        super().__init__(output)
        self.late = False
        self.removal = None
        self.dead = False
        self.fuel_observed = False

    def check_call(self, returned, target):
        code = self.read(returned - 5, 5)
        if code[0] != 0xE8 or returned + struct.unpack_from('<i', code, 1)[0] != target:
            raise RuntimeError('Original late Needlejet saw an unrecognized native caller')

    def arm(self, slot):
        super().arm(slot)
        self.check_call(DESTROY_RETURN, DESTROY)
        self.check_call(REMOVE_RETURN, combat.VEH_KILL)
        if (self.read(AIR_TURN_COMPARE, 8) != bytes.fromhex('3b c8 0f 8c 2a 03 00 00')
                or self.read(CRASH_LABEL, 11) != b'PLANECRASH\x00'
                or self.read(0x00599358, 5) != b'\x68' + struct.pack('<I', CRASH_LABEL)):
            raise RuntimeError('Original late Needlejet lost its pinned fuel comparison or crash message link')

    def fuel_boundary(self, ctx, common):
        if ctx.Edi != self.slot * turn.UNIT_STRIDE:
            return
        if (common['active'], common['turn']) != (OWNER, 2) or self.pending is None or self.dead:
            raise RuntimeError('Original late Needlejet fuel comparison escaped the observed action')
        actor = self.live_actor()
        chassis = self.read(prior.DESIGNS + DESIGN * prior.DESIGN_STRIDE + 36, 1)[0]
        limit = self.read(CHASSIS_LIMIT + CHASSIS_STRIDE * chassis, 1)[0]
        if (chassis, ctx.Ecx, ctx.Eax) != (5, actor['work'] + 1, limit):
            raise RuntimeError('Original late Needlejet fuel comparison lost its actual operands')
        self.emit('late-air-fuel-compare', **common, actor=actor, compared_turns=ctx.Ecx, chassis_turn_limit=ctx.Eax)
        self.fuel_observed = True
        ctx.Dr0 = turn.ENEMY_TURN

    def live_actor(self):
        actor = self.actor()
        if (actor.get('owner'), actor.get('prototype_id')) != (OWNER, DESIGN):
            raise RuntimeError('Original late Needlejet lost the tracked actor identity')
        raw = self.read(self.unit_position, turn.UNIT_STRIDE)
        actor.update(work=raw[37], home_native_slot=struct.unpack_from('<h', raw, 46)[0])
        return actor

    def return_caller(self, ctx, target):
        caller = self.word(ctx.Esp)
        self.check_call(caller, target)
        return caller

    def remove(self, ctx, common):
        if self.removal is None:
            victim = self.word(ctx.Esp + 4)
            if self.dead or not 0 <= victim <= self.slot:
                return
            caller = self.return_caller(ctx, combat.VEH_KILL)
            actor = self.live_actor()
            self.removal = (caller, ctx.Esp + 4, common, victim, actor)
            ctx.Dr2 = caller
            ctx.Dr7 &= ~COORDINATE_ENABLE
            fields = {}
            if victim == self.slot:
                if (not self.fuel_observed or caller != REMOVE_RETURN or self.word(ctx.Ebp + 4) != DESTROY_RETURN):
                    raise RuntimeError('Original late Needlejet removal did not come from the pinned fuel-loss branch')
                fields['path'] = 'plane-crash'
            self.emit('late-air-removal-entry', **common, victim_slot=victim, aircraft=actor, **fields)
            return
        caller, stack, before, victim, old = self.removal
        if ((ctx.Eip, ctx.Esp, common['turn'], common['active']) != (caller, stack, before['turn'], before['active'])
                or common['unit_count'] != before['unit_count'] - 1):
            raise RuntimeError('Original late Needlejet removal lost its native frame or unit count')
        if victim == self.slot:
            self.dead = True
            alive = None
        else:
            self.slot -= 1
            self.unit_position = turn.UNIT_TABLE + self.slot * turn.UNIT_STRIDE
            alive = self.live_actor()
            if alive != dict(old, slot=self.slot):
                raise RuntimeError('Original late Needlejet lost exact continuity across vehicle compaction')
            ctx.Dr3 = self.unit_position
            ctx.Dr7 |= COORDINATE_ENABLE
        self.removal = None
        ctx.Dr2 = combat.VEH_KILL
        self.emit('late-air-removal-return', **common, victim_slot=victim, aircraft=alive)

    def late_vehicle(self, ctx, common):
        if self.pending is None:
            if self.dead or self.word(ctx.Esp + 4) != self.slot:
                return
            if (ctx.Eip, self.word(ctx.Esp), common['active']) != (
                    movement.ENEMY_VEHICLE, movement.ENEMY_VEHICLE_RETURN, OWNER):
                raise RuntimeError('Original late Needlejet vehicle action entered from an unexpected caller')
            self.pending = ctx.Esp + 4
            ctx.Dr1 = movement.ENEMY_VEHICLE_RETURN
            self.emit('late-air-action-entry', actor=self.live_actor(), **common)
        else:
            if (ctx.Eip, ctx.Esp, common['active']) != (movement.ENEMY_VEHICLE_RETURN, self.pending, OWNER):
                raise RuntimeError('Original late Needlejet lost its actual vehicle action return')
            self.pending = None
            ctx.Dr1 = movement.ENEMY_VEHICLE
            self.emit('late-air-action-return', actor=None if self.dead else self.live_actor(),
                      result=turn.c.c_int32(ctx.Eax).value, **common)

    def observe_hit(self):
        ctx = self.context()
        hit = ctx.Dr6 & 15
        common = {'turn': self.word(turn.CURRENT_TURN), 'active': self.word(turn.ACTIVE_FACTION),
                  'unit_count': self.word(combat.UNIT_COUNT), 'base_count': self.word(combat.BASE_COUNT)}
        if not self.late:
            super().observe_hit()
            if (common['turn'], common['active'], hit, ctx.Eip) == (2, 0, 1, turn.ENEMY_TURN):
                self.late = True
                ctx = self.context()
                ctx.Dr2 = combat.VEH_KILL
                ctx.flags = turn.CONTEXT_CONTROL_DEBUG
                turn.ensure(self.api.Wow64SetThreadContext(self.info.thread, turn.c.byref(ctx)))
            return
        if common['turn'] <= END:
            if hit == 1 and ctx.Eip == turn.ENEMY_TURN:
                self.emit('late-enemy-turn', faction=self.word(ctx.Esp + 4), **common)
                if (common['turn'], common['active']) == (2, OWNER):
                    ctx.Dr0 = AIR_TURN_COMPARE
            elif hit == 1 and ctx.Eip == AIR_TURN_COMPARE:
                self.fuel_boundary(ctx, common)
            elif hit == 2:
                self.late_vehicle(ctx, common)
            elif hit == 4:
                self.remove(ctx, common)
            elif hit == 8 and not self.dead:
                self.emit('late-air-position-write', actor=self.live_actor(), **common)
            else:
                raise RuntimeError('Original late Needlejet received an unexpected watchpoint')
        ctx.EFlags |= turn.RESUME_FLAG
        ctx.Dr6 = 0
        ctx.flags = turn.CONTEXT_CONTROL_DEBUG
        turn.ensure(self.api.Wow64SetThreadContext(self.info.thread, turn.c.byref(ctx)))

    def restore(self):
        if self.pending is not None or self.removal:
            raise RuntimeError('Original late Needlejet capture ended inside a watched call')
        super().restore()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('executable', 'events', 'arm', 'stop'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    exe = args.executable
    if exe.stat().st_size != turn.EXECUTABLE_SIZE or hashlib.sha256(exe.read_bytes()).hexdigest() != turn.EXECUTABLE_SHA256:
        raise RuntimeError('Unsupported original Hive Needlejet continuation executable')
    with args.events.open('x', buffering=1, encoding='utf-8') as output:
        NeedlejetContinuationObserver(output).run(exe, args.arm, args.stop)


if __name__ == '__main__':
    main()
