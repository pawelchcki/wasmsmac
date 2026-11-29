"""Observe the original Hive Scout's ordinary decision against the healthy target."""

import argparse
import hashlib
from pathlib import Path
import struct
import sys

SOURCE = Path(__file__).resolve()
sys.path[:0] = [str(SOURCE.parent), str(SOURCE.parents[1])]
import ai_hive_artillery_win as parent
from ai_hive_psi_attack_win import COMPUTE_RETURNS

combat, movement, debug = parent.combat, parent.movement, parent.turn
EXECUTE, POSITION, SPENT = 0x55, 0xD0000055, 0x10000055
SPENT_OFFSET = 40
SPENT_WRITE_END = 0x005C1D40


class HealthyScoutObserver(parent.ArtilleryObserver):
    def emit(self, kind, **fields):
        super().emit(kind.replace('air-action-', 'scout-action-'), **fields)

    def arm(self, slot):
        if (slot != 1 or self.word(debug.CURRENT_TURN) != 1 or self.word(combat.UNIT_COUNT) != 7
                or self.word(combat.BASE_COUNT) != 7 or self.read(0x00400000, 2) != b'MZ'):
            raise RuntimeError('Original Scout opponent watcher armed outside the staged opening')
        for identity, owner, tile in ((1, 2, (1, 5)), (0, 1, (2, 6))):
            actor = self.unit(identity)
            if (actor['owner'], actor['prototype_id'], actor['x'], actor['y'], actor['damage']) != (owner, 2, *tile, 0):
                raise RuntimeError('Original Scout opponent watcher did not find the exact healthy encounter pair')
        self.check_call(movement.ENEMY_VEHICLE_RETURN, movement.ENEMY_VEHICLE)
        if self.read(SPENT_WRITE_END - 7, 7) != b'\x88\x04\x95' + struct.pack('<I', debug.UNIT_TABLE + SPENT_OFFSET):
            raise RuntimeError('Original Scout opponent watcher lost the pinned dispatch movement store')
        self.slot = slot
        self.unit_position = debug.UNIT_TABLE + slot * debug.UNIT_STRIDE
        hooks = (debug.ENEMY_TURN, movement.ENEMY_VEHICLE, combat.BATTLE_FIGHT_2, self.unit_position, 0, POSITION)
        debug.ensure(self.api.SuspendThread(self.info.thread) != 0xFFFFFFFF)
        try:
            self.previous_registers = self.registers(self.context())
            self.replace_registers(hooks)
            actual = self.registers(self.context())
            if actual[:4] != hooks[:4] or actual[5] != POSITION:
                raise RuntimeError('Original Scout opponent watchpoints failed readback')
        finally:
            debug.ensure(self.api.ResumeThread(self.info.thread) != 0xFFFFFFFF)
        self.pending = self.battle_pending = self.computation = None
        self.finished_actions = 0
        self.spent_watch = False
        self.spent_finished = False
        self.emit('ready')

    def battle_edge(self, ctx, common):
        if ctx.Eip == combat.BATTLE_FIGHT_2:
            caller, slot, offset, x, y, table, option = struct.unpack('<I6i', self.read(ctx.Esp, 28))
            if slot != self.slot:
                return
            if self.pending is None or self.battle_pending is not None or (common['turn'], common['active']) != (1, 2):
                raise RuntimeError('Original Scout opponent battle call lost its vehicle action frame')
            self.check_call(caller, combat.BATTLE_FIGHT_2)
            self.battle_pending = (caller, ctx.Esp + 4, option)
            self.emit('scout-battle-entry', attacker=self.actor(), defender=self.unit(0), target=[x, y],
                      offset=offset, table_offset=table, option=option, **common)
            ctx.Dr2, ctx.Dr3, ctx.Dr7 = caller, combat.BATTLE_COMPUTE, EXECUTE
        elif self.battle_pending is not None and (ctx.Eip, ctx.Esp) == self.battle_pending[:2] and self.computation is None:
            self.emit('scout-battle-return', result=debug.c.c_int32(ctx.Eax).value, option=self.battle_pending[2],
                      attacker=self.actor(), defender=self.unit(0), **common)
            self.battle_pending = None
            ctx.Dr2, ctx.Dr3, ctx.Dr7 = combat.BATTLE_FIGHT_2, self.unit_position, POSITION
        else:
            raise RuntimeError('Original Scout opponent battle return missed its paired frame')

    def compute_edge(self, ctx, common):
        if ctx.Eip == combat.BATTLE_COMPUTE:
            caller, attacker, defender, offense, defense, combat_type = struct.unpack('<IiiIIi', self.read(ctx.Esp, 24))
            if ((attacker, defender) != (1, 0) or caller not in COMPUTE_RETURNS or self.computation is not None
                    or offense == defense or any(address % 4 or not ctx.Esp + 24 <= address <= ctx.Esp + 2048
                                                for address in (offense, defense))):
                raise RuntimeError('Original Scout opponent computation changed its actors or bounded outputs')
            self.check_call(caller, combat.BATTLE_COMPUTE)
            self.computation = (caller, ctx.Esp + 4, offense, defense, combat_type)
            self.emit('scout-compute-entry', attacker=self.unit(attacker), defender=self.unit(defender),
                      combat_type=combat_type, **common)
            ctx.Dr3 = caller
        else:
            caller, stack, offense, defense, combat_type = self.computation
            if (ctx.Eip, ctx.Esp) != (caller, stack):
                raise RuntimeError('Original Scout opponent computation missed its return stack')
            self.emit('scout-compute-return', offense=self.word(offense), defense=self.word(defense),
                      combat_type=combat_type, **common)
            self.computation = None
            ctx.Dr3 = combat.BATTLE_COMPUTE

    def observe_hit(self):
        ctx = self.context()
        hit = ctx.Dr6 & 15
        common = {'turn': self.word(debug.CURRENT_TURN), 'active': self.word(debug.ACTIVE_FACTION),
                  'unit_count': self.word(combat.UNIT_COUNT), 'base_count': self.word(combat.BASE_COUNT)}
        if hit == 1 and ctx.Eip == debug.ENEMY_TURN:
            self.emit('enemy-turn', faction=self.word(ctx.Esp + 4), **common)
        elif hit == 2:
            returning = self.pending is not None
            self.vehicle_edge(ctx, common)
            if returning:
                self.finished_actions += 1
                if self.finished_actions == 17:
                    self.spent_watch = True
                    ctx.Dr3, ctx.Dr7 = self.unit_position + SPENT_OFFSET, SPENT
        elif hit == 4:
            self.battle_edge(ctx, common)
        elif hit == 8 and self.battle_pending is not None:
            self.compute_edge(ctx, common)
        elif hit == 8 and self.spent_watch:
            actor = self.actor()
            if ((ctx.Eip, ctx.Edx * 4, ctx.Eax & 0xff) != (SPENT_WRITE_END, self.slot * debug.UNIT_STRIDE, actor['spent'])
                    or self.pending is not None or (common['turn'], common['active']) != (1, 2)):
                raise RuntimeError('Original Scout opponent dispatch reached an unexpected spent-store writer')
            self.emit('scout-dispatch-spent-write', actor=actor, **common)
            self.spent_watch = False
            self.spent_finished = True
            ctx.Dr3, ctx.Dr7 = self.unit_position, POSITION
        elif hit == 8:
            self.emit('scout-position-write', actor=self.actor(), **common)
        else:
            raise RuntimeError('Original Scout opponent watcher received an unexpected debug event')
        ctx.EFlags |= debug.RESUME_FLAG
        ctx.Dr6 = 0
        ctx.flags = debug.CONTEXT_CONTROL_DEBUG
        debug.ensure(self.api.Wow64SetThreadContext(self.info.thread, debug.c.byref(ctx)))

    def restore(self):
        if (not self.spent_finished or self.finished_actions != 17
                or any(frame is not None for frame in (self.pending, self.battle_pending, self.computation))):
            raise RuntimeError('Original Scout opponent watcher missed an action, movement store or paired return')
        super().restore()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('executable', 'events', 'arm', 'stop'):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    exe = args.executable
    if exe.stat().st_size != debug.EXECUTABLE_SIZE or hashlib.sha256(exe.read_bytes()).hexdigest() != debug.EXECUTABLE_SHA256:
        raise RuntimeError('Unsupported original healthy Scout executable')
    with args.events.open('x', buffering=1, encoding='utf-8') as output:
        HealthyScoutObserver(output).run(exe, args.arm, args.stop)


if __name__ == '__main__':
    main()
