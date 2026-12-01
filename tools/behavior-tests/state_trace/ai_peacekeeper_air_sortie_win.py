"""Observe an existing original Peacekeeper aircraft's actual dispatch and coordinates."""

import argparse
import hashlib
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

import ai_spartan_air_dispatch_win as prior

combat, movement, turn = prior.combat, prior.movement, prior.turn
OWNER, DESIGN, START = 7, 458, 451


class SortieObserver(prior.AircraftObserver):
    def tracked(self):
        actor = self.actor(self.slot)
        if (actor['owner'], actor['prototype_id']) != (OWNER, DESIGN):
            raise RuntimeError('Original Peacekeeper aircraft changed owner or design while still tracked')
        return actor

    def arm(self, slot):
        if self.read(0x00400000, 2) != b'MZ' or self.word(turn.CURRENT_TURN) != START:
            raise RuntimeError('Original Peacekeeper aircraft observer did not arm in MY2551')
        self.slot = slot
        actor = self.tracked()
        if (slot, actor['tile'], actor['order'], actor['movement_spent'], actor['work'], actor['damage']) != (
                47, [12, 48], 2, 36, 0, 0):
            raise RuntimeError('Original Peacekeeper aircraft differs from the sealed starting checkpoint')
        self.home = actor['home_base_id']
        if self.home != 6 or not 0 <= self.home < self.word(combat.BASE_COUNT):
            raise RuntimeError('Original Peacekeeper aircraft has no valid native home base')
        self.removal_context()
        matches = [index for index in range(self.word(combat.UNIT_COUNT))
                   if (unit := self.unit(index))['owner'] == OWNER and unit['prototype_id'] == DESIGN]
        if matches != [slot]:
            raise RuntimeError('Original Peacekeeper aircraft has no unique starting owner/design match')
        source = prior.air_loss.prior
        address = source.DESIGNS + DESIGN * source.DESIGN_STRIDE
        if (self.read(address, 32).split(b'\0', 1)[0] != b'Chaos Needlejet' or
                self.read(address + 36, 4) != bytes((5, 5, 0, 2)) or self.word(address + 32) != 2):
            raise RuntimeError('Original Peacekeeper aircraft does not match the sealed recipe')
        self.check_call(movement.ENEMY_VEHICLE_RETURN, movement.ENEMY_VEHICLE)
        self.check_call(prior.air_loss.REMOVE_RETURN, combat.VEH_KILL)
        self.check_call(prior.air_loss.DESTROY_RETURN, prior.air_loss.DESTROY)
        for after, (_, opcode, offset) in movement.WRITES.items():
            code = opcode + struct.pack('<I', turn.UNIT_TABLE + offset)
            if self.read(after - len(code), len(code)) != code:
                raise RuntimeError('Original Peacekeeper coordinate writer does not match the verified table')
        self.unit_position = self.address(slot)
        registers = (movement.ENEMY_VEHICLE, combat.VEH_KILL, combat.BATTLE_COMPUTE,
                     self.unit_position, 0, turn.EXEC_AND_WRITE_WATCHES)
        turn.ensure(self.api.SuspendThread(self.info.thread) != 0xFFFFFFFF)
        try:
            self.previous_registers = self.registers(self.context())
            self.replace_registers(registers)
            actual = self.registers(self.context())
            if actual[:4] != registers[:4] or actual[5] != registers[5]:
                raise RuntimeError('Original Peacekeeper aircraft watchpoints failed their readback')
        finally:
            turn.ensure(self.api.ResumeThread(self.info.thread) != 0xFFFFFFFF)
        self.emit('ready')

    def dispatch(self, ctx, common):
        if self.action is None:
            caller, slot = struct.unpack('<Ii', self.read(ctx.Esp, 8))
            if self.dead or slot != self.slot:
                return
            if caller != movement.ENEMY_VEHICLE_RETURN or common['active'] != OWNER:
                raise RuntimeError('Original Peacekeeper aircraft has an unexpected action caller')
            self.action = ctx.Esp + 4
            ctx.Dr0 = caller
            self.emit('aircraft-action-entry', actor=self.tracked(), **common)
        else:
            if (ctx.Eip, ctx.Esp, common['active']) != (movement.ENEMY_VEHICLE_RETURN, self.action, OWNER):
                raise RuntimeError('Original Peacekeeper aircraft lost its saved action return')
            self.action = None
            ctx.Dr0 = movement.ENEMY_VEHICLE
            self.emit('aircraft-action-return', actor=None if self.dead else self.tracked(),
                      result=turn.c.c_int32(ctx.Eax).value, **common)

    def removal_context(self):
        data = self.read(prior.BASE_TABLE + prior.BASE_STRIDE * self.home, 84)
        city = {'native_slot': self.home, 'tile': list(struct.unpack_from('<hh', data)), 'owner': data[4],
                'minerals': struct.unpack_from('<i', data, 64)[0], 'project': struct.unpack_from('<i', data, 80)[0]}
        return {'treasury': self.word(prior.TREASURY + prior.FACTION_STRIDE * OWNER), 'home': city}

    def observe_hit(self):
        ctx = self.context()
        hit = ctx.Dr6 & 15
        if hit != 8:
            return super().observe_hit()
        if self.dead:
            raise RuntimeError('Original Peacekeeper aircraft write occurred after removal')
        writer = movement.WRITES.get(ctx.Eip)
        self.emit('aircraft-coordinate-write', actor=self.tracked(), write=writer[0] if writer else None,
                  instruction=ctx.Eip, turn=self.word(turn.CURRENT_TURN), active=self.word(turn.ACTIVE_FACTION),
                  unit_count=self.word(combat.UNIT_COUNT))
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
        raise RuntimeError('Unsupported original Peacekeeper aircraft executable fingerprint')
    with args.events.open('x', buffering=1, encoding='utf-8') as output:
        SortieObserver(output).run(exe, args.arm, args.stop)


if __name__ == '__main__':
    main()
