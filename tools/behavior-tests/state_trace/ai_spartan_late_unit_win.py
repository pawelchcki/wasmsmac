"""Observe late original Spartan production and the resulting native actor."""

import argparse
import hashlib
from pathlib import Path
import struct
import sys

SOURCE = Path(__file__).resolve()
sys.path[:0] = [str(SOURCE.parent), str(SOURCE.parents[1])]
import ai_spartan_second_colony_win as prior


debug, production, founding, movement = prior.debug, prior.production, prior.founding, prior.movement
allocation, population, gate = prior.allocation, prior.population, prior.gate
OWNER, BASE, FIRST_TURN, LAST_TURN = 5, 4, 37, 44


class GarrisonObserver(prior.SecondColonyObserver):
    def __init__(self, output):
        super().__init__(output)
        self.late = False
        self.late_calls = {}
        self.defender = None

    def finish_follow(self, ctx, index, common):
        super().finish_follow(ctx, index, common)
        if (index, common['turn'], common['active']) == (0, 36, OWNER):
            if self.pending or self.city_frame or self.birth_frame or self.growth_frame:
                raise RuntimeError('Original Spartan garrison missed its clean late handoff')
            self.late = True
            ctx.Dr0, ctx.Dr1, ctx.Dr2, ctx.Dr3 = (
                movement.ENEMY_VEHICLE, population.MINERAL_COMPARE, production.PRODUCTION_ENTRY, founding.VEH_KILL)

    def actor_read(self, slot):
        result = self.unit(slot)
        if (result['owner'], result['prototype_id'], result['home_native_slot']) != (OWNER, self.defender[1], BASE):
            raise RuntimeError('Original Spartan military actor lost its actual owner, design or home')
        return result

    def start_late(self, ctx, index, common):
        if not FIRST_TURN <= common['turn'] <= LAST_TURN:
            return
        if index == 2:
            self.production_start(ctx, common)
        elif self.city_frame is not None and index in (0, 1):
            if index == 0:
                self.allocation_start(ctx, common)
            else:
                self.mineral_boundary(ctx)
        elif self.defender is not None and index in (0, 3):
            self.actor_start(ctx, index, common)

    def remember_late(self, ctx, index, target, common, data):
        caller = self.word(ctx.Esp)
        self.check_call(caller, target)
        self.late_calls[index] = (caller, ctx.Esp + 4, common, data)
        self.register(ctx, index, caller)

    def production_start(self, ctx, common):
        if (ctx.Eip != production.PRODUCTION_ENTRY or common['active'] != OWNER
                or self.word(production.CURRENT_BASE_ID) != BASE or self.word(ctx.Esp) != production.PRODUCTION_RETURN):
            return
        if self.late_calls:
            raise RuntimeError('Original Spartan late production overlapped an existing call')
        self.remember_late(ctx, 2, production.PRODUCTION_ENTRY, common, None)
        self.city_frame = common['turn']
        ctx.Dr0, ctx.Dr1 = allocation.CREATE, population.MINERAL_COMPARE
        self.emit_city('garrison-production-entry')

    def mineral_boundary(self, ctx):
        city = self.city(BASE, current=True)
        if ctx.Ecx != self.word(production.CURRENT_BASE_POINTER) or not 0 < ctx.Edi < 2000:
            raise RuntimeError('Original Spartan late mineral comparison lost its native operands')
        if ctx.Eip == population.MINERAL_COMPARE:
            self.emit('garrison-mineral-compare', **city, required_minerals=ctx.Edi)
            if city['minerals'] >= ctx.Edi:
                ctx.Dr1 = gate.DEBIT
        elif ctx.Eip == gate.DEBIT:
            self.emit('garrison-mineral-debit-entry', **city, required_minerals=ctx.Edi)
            ctx.Dr1 = population.MINERAL_COMPARE
        else:
            raise RuntimeError('Original Spartan late production hit an unknown mineral watch')

    def allocation_start(self, ctx, common):
        if ctx.Eip != allocation.CREATE or self.word(ctx.Esp) != allocation.CREATE_RETURN:
            return
        design, owner, x, y = struct.unpack('<4i', self.read(ctx.Esp + 4, 16))
        city = self.city(BASE, current=True)
        if (owner, design, x, y) != (OWNER, city['project_id'], city['x'], city['y']):
            raise RuntimeError('Original Spartan late allocator differs from its original project and base')
        self.remember_late(ctx, 0, allocation.CREATE, common, (design, [x, y]))
        self.emit('garrison-allocation-entry', **city, requested_design=design, unit_count=common['unit_count'],
                  requested_tile=[x, y])

    def actor_start(self, ctx, index, common):
        slot = self.word(ctx.Esp + 4)
        tracking_slot, _ = self.defender
        if index == 0 and (common['active'] != OWNER or slot != tracking_slot
                           or self.word(ctx.Esp) != movement.ENEMY_VEHICLE_RETURN):
            return
        if index == 3 and not 0 <= slot <= tracking_slot:
            return
        actor = self.actor_read(tracking_slot)
        target = movement.ENEMY_VEHICLE if index == 0 else founding.VEH_KILL
        name = 'garrison-action-entry' if index == 0 else 'garrison-removal-entry'
        self.remember_late(ctx, index, target, common, (actor, slot))
        self.emit(name, **common, actor=actor, addressed_slot=slot)

    def end_late(self, ctx, index, common):
        caller, stack, old, data = self.late_calls.pop(index)
        if (ctx.Eip, ctx.Esp, common['turn'], common['active']) != (caller, stack, old['turn'], old['active']):
            raise RuntimeError('Original Spartan late call lost its exact native return')
        result = debug.c.c_int32(ctx.Eax).value
        if index == 2:
            self.city_frame = None
            ctx.Dr0, ctx.Dr1, ctx.Dr2 = movement.ENEMY_VEHICLE, population.MINERAL_COMPARE, production.PRODUCTION_ENTRY
            self.emit_city('garrison-production-return', result=result)
        elif index == 0 and self.city_frame is not None:
            design, tile = data
            born = self.unit(result)
            if ((born['owner'], born['prototype_id'], born['home_native_slot'], born['tile']) != (OWNER, design, BASE, tile)
                    or common['unit_count'] != old['unit_count'] + 1):
                raise RuntimeError('Original Spartan late allocator lost its actual native birth')
            if self.defender is None:
                self.defender = (result, design)
            ctx.Dr0 = allocation.CREATE
            self.emit_city('garrison-allocation-return', unit_count=common['unit_count'], born=born)
        elif index == 0:
            ctx.Dr0 = movement.ENEMY_VEHICLE
            actor = None if self.defender is None else self.actor_read(self.defender[0])
            self.emit('garrison-action-return', **common, actor=actor, result=result)
        else:
            ctx.Dr3 = founding.VEH_KILL
            before, victim = data
            if common['unit_count'] != old['unit_count'] - 1:
                raise RuntimeError('Original Spartan late removal did not decrement the native count')
            if victim == before['slot']:
                self.defender = None
                after = None
            else:
                self.defender = (before['slot'] - 1, before['prototype_id'])
                after = self.actor_read(self.defender[0])
                if after != dict(before, slot=self.defender[0]):
                    raise RuntimeError('Original Spartan defender lost identity through table compaction')
            self.emit('garrison-removal-return', **common, actor=after, addressed_slot=victim)

    def observe_hit(self):
        if not self.late:
            return super().observe_hit()
        ctx = self.context()
        hit = ctx.Dr6 & 15
        if hit not in (1, 2, 4, 8):
            raise RuntimeError('Unexpected original Spartan late hardware edge')
        index = hit.bit_length() - 1
        common = self.common()
        if index in self.late_calls:
            self.end_late(ctx, index, common)
        else:
            self.start_late(ctx, index, common)
        ctx.EFlags |= debug.RESUME_FLAG
        ctx.Dr6 = 0
        ctx.flags = debug.CONTEXT_CONTROL_DEBUG
        debug.ensure(self.api.Wow64SetThreadContext(self.info.thread, debug.c.byref(ctx)))

    def restore(self):
        if self.late_calls:
            raise RuntimeError('Original Spartan garrison stopped inside a watched call')
        super().restore()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('executable', 'events', 'arm', 'stop'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    exe = args.executable
    if exe.stat().st_size != debug.EXECUTABLE_SIZE or hashlib.sha256(exe.read_bytes()).hexdigest() != debug.EXECUTABLE_SHA256:
        raise RuntimeError('Unsupported original Spartan garrison executable')
    with args.events.open('x', buffering=1, encoding='utf-8') as output:
        GarrisonObserver(output).run(exe, args.arm, args.stop)


if __name__ == '__main__':
    main()
