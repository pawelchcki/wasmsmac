"""Observe original Peacekeeper aircraft dispatch, movement, and damage stores."""

import argparse
import hashlib
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

import ai_peacekeeper_air_sortie_win as sortie
from ai_hive_needlejet_repair_win import DAMAGE_OFFSET, DR3_BYTE_WRITE

combat, movement, turn = sortie.combat, sortie.movement, sortie.turn
DR2_DWORD_WRITE = 0x0D000000
DR2_LOCAL = 0x10
WATCHES = combat.EXECUTE_WATCHES | DR2_DWORD_WRITE | DR3_BYTE_WRITE
START = 461
DAMAGE_STORE_END = 0x00526671


class RepairObserver(sortie.SortieObserver):
    def arm(self, slot):
        if self.read(0x00400000, 2) != b'MZ' or self.word(turn.CURRENT_TURN) != START:
            raise RuntimeError('Original Peacekeeper repair observer did not arm in MY2561')
        self.slot = slot
        actor = self.tracked()
        if (slot, actor['tile'], actor['order'], actor['movement_spent'], actor['work'], actor['damage']) != (
                39, [1, 53], 0, 36, 0, 4):
            raise RuntimeError('Original Peacekeeper repair did not start at the pinned damaged aircraft')
        self.home = actor['home_base_id']
        matches = [index for index in range(self.word(combat.UNIT_COUNT))
                   if (unit := self.unit(index))['owner'] == sortie.OWNER and unit['prototype_id'] == sortie.DESIGN]
        if self.home != 17 or matches != [slot]:
            raise RuntimeError('Original Peacekeeper repair requires the sole matching aircraft and home')
        self.check_call(movement.ENEMY_VEHICLE_RETURN, movement.ENEMY_VEHICLE)
        self.check_call(sortie.prior.air_loss.REMOVE_RETURN, combat.VEH_KILL)
        self.check_call(sortie.prior.air_loss.DESTROY_RETURN, sortie.prior.air_loss.DESTROY)
        for after, (_, opcode, offset) in movement.WRITES.items():
            code = opcode + struct.pack('<I', turn.UNIT_TABLE + offset)
            if self.read(after - len(code), len(code)) != code:
                raise RuntimeError('Original Peacekeeper coordinate writer does not match the verified table')
        damage_store = b'\x88\x86' + struct.pack('<I', turn.UNIT_TABLE + DAMAGE_OFFSET)
        if self.read(DAMAGE_STORE_END - len(damage_store), len(damage_store)) != damage_store:
            raise RuntimeError('Original Peacekeeper damage writer does not match the watched vehicle byte')
        self.unit_position = self.address(slot)
        hooks = (movement.ENEMY_VEHICLE, combat.VEH_KILL, self.unit_position, self.unit_position + DAMAGE_OFFSET, 0, WATCHES)
        turn.ensure(self.api.SuspendThread(self.info.thread) != 0xFFFFFFFF)
        try:
            self.previous_registers = self.registers(self.context())
            self.replace_registers(hooks)
            actual = self.registers(self.context())
            if (actual[:4], actual[5]) != (hooks[:4], WATCHES):
                raise RuntimeError('Original Peacekeeper repair watches failed readback')
        finally:
            turn.ensure(self.api.ResumeThread(self.info.thread) != 0xFFFFFFFF)
        self.last_damage = actor['damage']
        self.emit('ready')

    def observe_hit(self):
        ctx = self.context()
        hit = ctx.Dr6 & 15
        common = {'turn': self.word(turn.CURRENT_TURN), 'active': self.word(turn.ACTIVE_FACTION),
                  'unit_count': self.word(combat.UNIT_COUNT)}
        if hit == 1:
            self.dispatch(ctx, common)
        elif hit == 2:
            returning = self.removal is not None
            self.remove(ctx, common)
            if self.removal is not None:
                ctx.Dr7 &= ~DR2_LOCAL
            elif returning and not self.dead:
                ctx.Dr2, ctx.Dr3 = self.unit_position, self.unit_position + DAMAGE_OFFSET
                ctx.Dr7 |= DR2_LOCAL
        elif hit == 4 and not self.dead:
            if ctx.Dr2 != self.unit_position:
                raise RuntimeError('Original Peacekeeper aircraft position watch lost its tracked slot')
            writer = movement.WRITES.get(ctx.Eip)
            self.emit('aircraft-coordinate-write', actor=self.tracked(), write=writer[0] if writer else None,
                      inside_dispatch=self.action is not None, instruction=ctx.Eip, **common)
        elif hit == 8 and not self.dead:
            if ctx.Dr3 != self.unit_position + DAMAGE_OFFSET:
                raise RuntimeError('Original Peacekeeper aircraft damage watch lost its tracked slot')
            actor = self.tracked()
            if (ctx.Eip, ctx.Esi, ctx.Eax & 0xFF) != (DAMAGE_STORE_END, self.slot * turn.UNIT_STRIDE, actor['damage']):
                raise RuntimeError('Original Peacekeeper damage watch reached an unverified native source')
            self.emit('aircraft-damage-write', actor=actor, previous_damage=self.last_damage,
                      source='indexed-vehicle-damage-byte-store',
                      inside_dispatch=self.action is not None, instruction=ctx.Eip, **common)
            self.last_damage = actor['damage']
        else:
            raise RuntimeError('Original Peacekeeper repair received an unexpected hardware observation')
        ctx.EFlags |= turn.RESUME_FLAG
        ctx.Dr6 = 0
        ctx.flags = turn.CONTEXT_CONTROL_DEBUG
        turn.ensure(self.api.Wow64SetThreadContext(self.info.thread, turn.c.byref(ctx)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('executable', 'events', 'arm', 'stop'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    exe = args.executable
    if exe.stat().st_size != turn.EXECUTABLE_SIZE or hashlib.sha256(exe.read_bytes()).hexdigest() != turn.EXECUTABLE_SHA256:
        raise RuntimeError('Unsupported original Peacekeeper aircraft repair executable fingerprint')
    with args.events.open('x', buffering=1, encoding='utf-8') as output:
        RepairObserver(output).run(exe, args.arm, args.stop)


if __name__ == '__main__':
    main()
