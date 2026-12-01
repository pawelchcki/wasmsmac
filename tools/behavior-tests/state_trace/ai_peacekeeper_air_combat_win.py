"""Observe original Peacekeeper aircraft combat and damage without changing game state."""

import argparse
import hashlib
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

import ai_peacekeeper_air_sortie_win as sortie
from ai_hive_needlejet_repair_win import DAMAGE_OFFSET, DR3_BYTE_WRITE

combat, turn = sortie.combat, sortie.turn
WATCHES = combat.EXECUTE_WATCHES | DR3_BYTE_WRITE


class AirCombatObserver(sortie.SortieObserver):
    def __init__(self, output):
        super().__init__(output)
        self.battle = None

    def arm(self, slot):
        if self.read(0x00400000, 2) != b'MZ' or self.word(turn.CURRENT_TURN) != 453:
            raise RuntimeError('Original Peacekeeper combat observer did not arm in MY2553')
        self.slot = slot
        actor = self.tracked()
        if (slot, actor['tile'], actor['order'], actor['movement_spent'], actor['work'], actor['damage']) != (
                47, [12, 48], 0, 36, 0, 0):
            raise RuntimeError('Original Peacekeeper combat starts after its verified return')
        self.home = actor['home_base_id']
        matches = [index for index in range(self.word(combat.UNIT_COUNT))
                   if (unit := self.unit(index))['owner'] == sortie.OWNER and unit['prototype_id'] == sortie.DESIGN]
        if self.home != 6 or matches != [slot]:
            raise RuntimeError('Original Peacekeeper combat requires the sole matching aircraft and home')
        self.check_call(sortie.prior.air_loss.REMOVE_RETURN, combat.VEH_KILL)
        self.check_call(sortie.prior.air_loss.DESTROY_RETURN, sortie.prior.air_loss.DESTROY)
        self.unit_position = self.address(slot)
        hooks = (combat.BATTLE_FIGHT_2, combat.VEH_KILL, combat.BATTLE_COMPUTE,
                 self.unit_position + DAMAGE_OFFSET, 0, WATCHES)
        turn.ensure(self.api.SuspendThread(self.info.thread) != 0xFFFFFFFF)
        try:
            self.previous_registers = self.registers(self.context())
            self.replace_registers(hooks)
            actual = self.registers(self.context())
            if (actual[:4], actual[5]) != (hooks[:4], WATCHES):
                raise RuntimeError('Original Peacekeeper combat watches failed readback')
        finally:
            turn.ensure(self.api.ResumeThread(self.info.thread) != 0xFFFFFFFF)
        self.discovered_damage = 0
        self.emit('ready')

    def participant(self, slot):
        if 0 <= slot < self.word(combat.UNIT_COUNT):
            return self.actor(slot)
        return {'slot': slot}

    def fight(self, ctx, common):
        if self.battle is None:
            caller, attacker, offset, x, y, table, option = struct.unpack('<I6i', self.read(ctx.Esp, 28))
            if self.dead:
                return
            aircraft = self.tracked()
            if attacker != self.slot and [x, y] != aircraft['tile']:
                return
            self.check_call(caller, combat.BATTLE_FIGHT_2)
            self.battle = (caller, ctx.Esp + 4)
            self.emit('aircraft-fight-entry', aircraft=aircraft, attacker=self.participant(attacker),
                      target_tile=[x, y], offset=offset, table_offset=table, option=option, **common)
            ctx.Dr0 = caller
        else:
            if (ctx.Eip, ctx.Esp) != self.battle:
                raise RuntimeError('Original Peacekeeper battle returned on an unexpected stack')
            self.emit('aircraft-fight-return', aircraft=None if self.dead else self.tracked(),
                      result=turn.c.c_int32(ctx.Eax).value, **common)
            self.battle = None
            ctx.Dr0 = combat.BATTLE_FIGHT_2

    def observe_hit(self):
        ctx = self.context()
        hit = ctx.Dr6 & 15
        common = {'turn': self.word(turn.CURRENT_TURN), 'active': self.word(turn.ACTIVE_FACTION),
                  'unit_count': self.word(combat.UNIT_COUNT)}
        if hit == 1:
            self.fight(ctx, common)
        elif hit == 2:
            returning = self.removal is not None
            self.remove(ctx, common)
            if returning and not self.dead:
                ctx.Dr3 = self.unit_position + DAMAGE_OFFSET
        elif hit == 4:
            caller, attacker, defender, _, _, combat_type = struct.unpack('<IiiIIi', self.read(ctx.Esp, 24))
            if not self.dead and self.slot in (attacker, defender):
                self.emit('aircraft-battle-compute', attacker=self.participant(attacker),
                          defender=self.participant(defender), inside_fight=self.battle is not None,
                          combat_type=combat_type, caller_return=caller, **common)
        elif hit == 8 and not self.dead:
            if ctx.Dr3 != self.unit_position + DAMAGE_OFFSET:
                raise RuntimeError('Original Peacekeeper aircraft damage watch lost its tracked slot')
            actor = self.tracked()
            self.emit('aircraft-damage-write', aircraft=actor, previous_damage=self.discovered_damage,
                      inside_fight=self.battle is not None, instruction=ctx.Eip, **common)
            self.discovered_damage = actor['damage']
        else:
            raise RuntimeError('Original Peacekeeper combat received an unexpected hardware observation')
        ctx.EFlags |= turn.RESUME_FLAG
        ctx.Dr6 = 0
        ctx.flags = turn.CONTEXT_CONTROL_DEBUG
        turn.ensure(self.api.Wow64SetThreadContext(self.info.thread, turn.c.byref(ctx)))

    def restore(self):
        if self.battle is not None:
            raise RuntimeError('Original Peacekeeper combat observation ended inside a watched fight')
        super().restore()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('executable', 'events', 'arm', 'stop'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    exe = args.executable
    if exe.stat().st_size != turn.EXECUTABLE_SIZE or hashlib.sha256(exe.read_bytes()).hexdigest() != turn.EXECUTABLE_SHA256:
        raise RuntimeError('Unsupported original Peacekeeper combat executable fingerprint')
    with args.events.open('x', buffering=1, encoding='utf-8') as output:
        AirCombatObserver(output).run(exe, args.arm, args.stop)


if __name__ == '__main__':
    main()
