"""Observe the original Spartan aircraft across action and removal edges."""

import argparse
import hashlib
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

import ai_hive_needlejet_loss_win as air_loss
import ai_rival_attack_win as combat
import ai_rival_movement_win as movement

turn = combat.turn
OWNER, DESIGN, HOME, START = 5, 327, 2, 374
COORDINATE_ENABLE = 0x40
TREASURY, FACTION_STRIDE = 0x0096CC00, 0x20CC
BASE_TABLE, BASE_STRIDE = 0x0097D040, 308


class AircraftObserver(combat.AttackObserver):
    def __init__(self, output):
        super().__init__(output)
        self.slot = None
        self.action = None
        self.removal = None
        self.dead = False

    @staticmethod
    def address(slot):
        return turn.UNIT_TABLE + slot * turn.UNIT_STRIDE

    def actor(self, slot):
        row = self.unit(slot)
        if 'owner' not in row:
            raise RuntimeError('Original aircraft slot is outside the native inventory')
        raw = self.read(self.address(slot), turn.UNIT_STRIDE)
        x, y = row.pop('x'), row.pop('y')
        result = {**row, 'coordinate_words': [x, y], 'movement_spent': raw[40], 'work': raw[37],
                  'home_base_id': struct.unpack_from('<h', raw, 46)[0]}
        if 0 <= x < 40 and 0 <= y < 80 and not (x + y) % 2:
            result['tile'] = [x, y]
        return result

    def tracked(self):
        actual = self.actor(self.slot)
        if (actual['owner'], actual['prototype_id']) != (OWNER, DESIGN):
            raise RuntimeError('Original aircraft changed owner or design while still tracked')
        return actual

    def check_call(self, returned, target):
        data = self.read(returned - 5, 5)
        if data[0] != 0xE8 or returned + struct.unpack_from('<i', data, 1)[0] != target:
            raise RuntimeError('Original observed return has no verified direct call')

    def arm(self, slot):
        if self.read(0x00400000, 2) != b'MZ' or self.word(turn.CURRENT_TURN) != START:
            raise RuntimeError('Original aircraft observer did not arm in MY2474')
        self.slot = slot
        actor = self.tracked()
        identity = ('slot', 'tile', 'home_base_id', 'damage', 'order', 'movement_spent', 'work')
        if tuple(actor[key] for key in identity) != (45, [12, 8], HOME, 0, 2, 30, 0):
            raise RuntimeError('Original aircraft observer did not arm at its proven home and birth state')
        matches = [index for index in range(self.word(combat.UNIT_COUNT))
                   if (unit := self.unit(index))['owner'] == OWNER and unit['prototype_id'] == DESIGN]
        if matches != [slot]:
            raise RuntimeError('Original aircraft has no unique starting owner/design match')
        design = air_loss.prior.DESIGNS + DESIGN * air_loss.prior.DESIGN_STRIDE
        if (self.read(design, 32).split(b'\0', 1)[0] != b'Chaos Penetrator' or
                self.read(design + 36, 4) != bytes((5, 5, 0, 1))):
            raise RuntimeError('Original aircraft no longer uses the pinned generated recipe')
        self.check_call(movement.ENEMY_VEHICLE_RETURN, movement.ENEMY_VEHICLE)
        self.check_call(air_loss.DESTROY_RETURN, air_loss.DESTROY)
        self.check_call(air_loss.REMOVE_RETURN, combat.VEH_KILL)
        aircraft_address = self.address(slot)
        registers = (movement.ENEMY_VEHICLE, combat.VEH_KILL, combat.BATTLE_COMPUTE,
                     aircraft_address, 0, turn.EXEC_AND_WRITE_WATCHES)
        turn.ensure(self.api.SuspendThread(self.info.thread) != 0xFFFFFFFF)
        try:
            self.previous_registers = self.registers(self.context())
            self.replace_registers(registers)
            actual = self.registers(self.context())
            if actual[:4] != registers[:4] or actual[5] != registers[5]:
                raise RuntimeError('Original Spartan aircraft watchpoints failed their readback')
        finally:
            turn.ensure(self.api.ResumeThread(self.info.thread) != 0xFFFFFFFF)
        self.unit_position = aircraft_address
        self.emit('ready')

    def dispatch(self, ctx, common):
        if self.action is None:
            caller, slot = struct.unpack('<Ii', self.read(ctx.Esp, 8))
            if self.dead or slot != self.slot:
                return
            if caller != movement.ENEMY_VEHICLE_RETURN or common['active'] != OWNER:
                raise RuntimeError('Original Spartan aircraft has an unexpected action caller')
            self.action = ctx.Esp + 4
            ctx.Dr0 = caller
            self.emit('aircraft-action-entry', actor=self.tracked(), **common)
        else:
            if (ctx.Eip, ctx.Esp, common['active']) != (movement.ENEMY_VEHICLE_RETURN, self.action, OWNER):
                raise RuntimeError('Original Spartan aircraft lost its saved action return')
            self.action = None
            ctx.Dr0 = movement.ENEMY_VEHICLE
            self.emit('aircraft-action-return', actor=None if self.dead else self.tracked(),
                      result=turn.c.c_int32(ctx.Eax).value, **common)

    def removal_context(self):
        data = self.read(BASE_TABLE + BASE_STRIDE * HOME, 84)
        city = {'native_slot': HOME, 'tile': list(struct.unpack_from('<hh', data)), 'owner': data[4],
                'minerals': struct.unpack_from('<i', data, 64)[0], 'project': struct.unpack_from('<i', data, 80)[0]}
        if (city['tile'], city['owner']) != ([12, 8], OWNER):
            raise RuntimeError('Original aircraft home changed while its removal was observed')
        return {'treasury': self.word(TREASURY + FACTION_STRIDE * OWNER), 'home': city}

    def remove(self, ctx, common):
        if self.removal is None:
            victim = self.word(ctx.Esp + 4)
            if self.dead or not 0 <= victim <= self.slot:
                return
            caller = self.word(ctx.Esp)
            self.check_call(caller, combat.VEH_KILL)
            original = self.tracked()
            self.removal = (caller, ctx.Esp + 4, victim, common, original)
            ctx.Dr1 = caller
            ctx.Dr7 &= ~COORDINATE_ENABLE
            via_destroy = caller == air_loss.REMOVE_RETURN
            destroy_caller = None
            if via_destroy:
                destroy_caller = self.word(ctx.Ebp + 4)
            self.emit('removal-entry', victim=self.actor(victim), aircraft=original,
                      aircraft_is_victim=victim == self.slot, via_destroy_wrapper=via_destroy,
                      known_crash_chain=destroy_caller == air_loss.DESTROY_RETURN,
                      caller_return=caller, destroy_caller_return=destroy_caller,
                      **self.removal_context(), **common)
        else:
            caller, stack, victim, before, previous = self.removal
            if ((ctx.Eip, ctx.Esp, common['turn'], common['active']) != (caller, stack, before['turn'], before['active']) or
                    common['unit_count'] != before['unit_count'] - 1):
                raise RuntimeError('Original Spartan observer missed removal return or count change')
            self.removal = None
            ctx.Dr1 = combat.VEH_KILL
            if victim == self.slot:
                self.dead = True
                replacement = None
            else:
                self.slot -= 1
                replacement = self.tracked()
                if replacement != dict(previous, slot=self.slot):
                    raise RuntimeError('Original Spartan aircraft changed across an unrelated slot compaction')
                self.unit_position = self.address(self.slot)
                ctx.Dr3 = self.unit_position
                ctx.Dr7 |= COORDINATE_ENABLE
            self.emit('removal-return', removed_slot=victim, aircraft=replacement, **self.removal_context(), **common)

    def observe_hit(self):
        ctx = self.context()
        hit = ctx.Dr6 & 15
        common = {'turn': self.word(turn.CURRENT_TURN), 'active': self.word(turn.ACTIVE_FACTION),
                  'unit_count': self.word(combat.UNIT_COUNT)}
        if hit == 1:
            self.dispatch(ctx, common)
        elif hit == 2:
            self.remove(ctx, common)
        elif hit == 4:
            attacker, defender = struct.unpack('<ii', self.read(ctx.Esp + 4, 8))
            if not self.dead and self.slot in (attacker, defender):
                self.emit('aircraft-battle-compute', attacker=self.actor(attacker), defender=self.actor(defender), **common)
        elif hit == 8 and not self.dead:
            self.emit('aircraft-coordinate-write', actor=self.tracked(), **common)
        else:
            raise RuntimeError('Original aircraft received an unrecognized hardware observation')
        ctx.EFlags |= turn.RESUME_FLAG
        ctx.Dr6 = 0
        ctx.flags = turn.CONTEXT_CONTROL_DEBUG
        turn.ensure(self.api.Wow64SetThreadContext(self.info.thread, turn.c.byref(ctx)))

    def restore(self):
        if self.action is not None or self.removal is not None:
            raise RuntimeError('Original aircraft observation ended inside a watched native call')
        super().restore()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('executable', 'events', 'arm', 'stop'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    exe = args.executable
    if exe.stat().st_size != turn.EXECUTABLE_SIZE or hashlib.sha256(exe.read_bytes()).hexdigest() != turn.EXECUTABLE_SHA256:
        raise RuntimeError('Unsupported original Spartan aircraft executable fingerprint')
    with args.events.open('x', buffering=1, encoding='utf-8') as output:
        AircraftObserver(output).run(exe, args.arm, args.stop)


if __name__ == '__main__':
    main()
