"""Observe the second original Spartan Colony Pod without losing the first actor."""

import argparse
import hashlib
from pathlib import Path
import struct
import sys

SOURCE = Path(__file__).resolve()
sys.path[:0] = [str(SOURCE.parent), str(SOURCE.parents[1])]
import ai_spartan_colony_continuation_win as prior


debug, production, founding, movement = prior.debug, prior.production, prior.founding, prior.movement
completion = prior.prior
growth, gate, population = completion.growth, completion.gate, completion.population
allocation = completion.prior.allocation
OWNER, BASE, FIRST, LAST, BUILD = prior.OWNER, prior.HOME, 28, 30, 29


class SecondColonyObserver(prior.SpartanContinuationObserver):
    def __init__(self, output):
        super().__init__(output)
        self.city_frame = None
        self.birth_frame = None
        self.growth_frame = None
        self.watch_growth = False

    def arm(self, request):
        self.check_call(growth.GROWTH_RETURN, growth.GROWTH)
        super().arm(request)

    def end(self, ctx, index, turn, active):
        super().end(ctx, index, turn, active)
        if (index, turn, active) == (0, prior.PREFIX_END, OWNER):
            ctx.Dr2 = production.PRODUCTION_ENTRY

    def emit_city(self, event, **fields):
        self.emit(event, **self.city(BASE, current=True), **fields)

    def city_entry(self, ctx, common):
        if (common['active'] != OWNER or not FIRST <= common['turn'] <= LAST
                or self.word(production.CURRENT_BASE_ID) != BASE or self.word(ctx.Esp) != production.PRODUCTION_RETURN):
            return
        if self.pending or self.city_frame or self.birth_frame or self.watch_growth:
            raise RuntimeError('Original second Spartan production overlapped a watched original call')
        self.city_frame = (common['turn'], ctx.Esp + 4)
        ctx.Dr0, ctx.Dr1, ctx.Dr2 = allocation.CREATE, population.MINERAL_COMPARE, production.PRODUCTION_RETURN
        self.emit_city('second-production-entry', first_pod=self.actor(self.slot))

    def city_return(self, ctx, common):
        if ((common['turn'], ctx.Esp) != self.city_frame or common['active'] != OWNER or self.birth_frame
                or ctx.Eip != production.PRODUCTION_RETURN):
            raise RuntimeError('Original second Spartan production lost its native return')
        self.city_frame = None
        self.watch_growth = common['turn'] == BUILD
        ctx.Dr0, ctx.Dr2 = movement.ENEMY_VEHICLE, production.PRODUCTION_ENTRY
        ctx.Dr1 = growth.GROWTH if self.watch_growth else founding.ACTION_BUILD
        self.emit_city('second-production-return', result=debug.c.c_int32(ctx.Eax).value,
                       first_pod=self.actor(self.slot))

    def minerals(self, ctx):
        if ctx.Ecx != self.word(production.CURRENT_BASE_POINTER) or not 0 < ctx.Edi < 2000:
            raise RuntimeError('Original second Spartan production lost the mineral operands')
        if ctx.Eip == population.MINERAL_COMPARE:
            self.emit_city('second-mineral-compare', required_minerals=ctx.Edi)
            if self.city(BASE, current=True)['minerals'] >= ctx.Edi:
                ctx.Dr1 = gate.DEBIT
        elif ctx.Eip == gate.DEBIT:
            self.emit_city('second-mineral-debit-entry', required_minerals=ctx.Edi)
            ctx.Dr1 = founding.ACTION_BUILD
        else:
            raise RuntimeError('Unexpected original second Spartan production mineral boundary')

    def allocate(self, ctx, common):
        if self.birth_frame is None:
            if ctx.Eip != allocation.CREATE or self.word(ctx.Esp) != allocation.CREATE_RETURN:
                return
            design, owner, x, y = struct.unpack('<4i', self.read(ctx.Esp + 4, 16))
            city = self.city(BASE, current=True)
            if (design, owner, [x, y]) != (city['project_id'], OWNER, [city['x'], city['y']]):
                raise RuntimeError('Original second Spartan allocator arguments lost the producing city')
            actor = self.actor(self.slot)
            self.birth_frame = (common['turn'], ctx.Esp + 4, common['unit_count'], design, actor)
            ctx.Dr0 = allocation.CREATE_RETURN
            self.emit_city('second-allocation-entry', unit_count=common['unit_count'], first_pod=actor,
                           requested_design=design, requested_tile=[x, y])
            return
        turn, stack, count, design, first = self.birth_frame
        result = debug.c.c_int32(ctx.Eax).value
        born = self.unit(result)
        if ((ctx.Eip, ctx.Esp, common['turn'], common['unit_count']) != (allocation.CREATE_RETURN, stack, turn, count + 1)
                or (born['owner'], born['prototype_id'], born['home_native_slot']) != (OWNER, design, BASE)
                or born['slot'] == first['slot'] or self.actor(self.slot) != first):
            raise RuntimeError('Original second Spartan allocation lost the new or already existing actor')
        self.birth_frame = None
        ctx.Dr0 = allocation.CREATE
        self.emit_city('second-allocation-return', unit_count=common['unit_count'], first_pod=first, new_actor=born)

    def city_growth(self, ctx, common):
        if common['active'] != OWNER or common['turn'] != BUILD:
            raise RuntimeError('Original second Spartan growth did not finish during the watched faction upkeep')
        if self.growth_frame is None:
            if (self.word(ctx.Esp) != growth.GROWTH_RETURN
                    or self.word(production.CURRENT_BASE_ID) != BASE):
                return
            self.growth_frame = ctx.Esp + 4
            ctx.Dr1 = growth.GROWTH_RETURN
            self.emit_city('second-growth-entry')
        else:
            if (ctx.Eip, ctx.Esp) != (growth.GROWTH_RETURN, self.growth_frame):
                raise RuntimeError('Original second Spartan growth lost its native return')
            self.growth_frame = None
            self.watch_growth = False
            ctx.Dr1 = founding.ACTION_BUILD
            self.emit_city('second-growth-return')

    def start(self, ctx, index, common):
        if index == 2 and ctx.Eip == production.PRODUCTION_ENTRY:
            self.city_entry(ctx, common)
        elif index == 2 and self.city_frame is not None:
            self.city_return(ctx, common)
        elif index == 0 and self.city_frame is not None:
            self.allocate(ctx, common)
        elif index == 1 and self.city_frame is not None and ctx.Eip in (population.MINERAL_COMPARE, gate.DEBIT):
            self.minerals(ctx)
        elif index == 1 and self.watch_growth:
            self.city_growth(ctx, common)
        else:
            super().start(ctx, index, common)
            if index == 1 and 1 in self.pending:
                ctx.Dr2 = founding.BASE_INIT

    def finish_follow(self, ctx, index, common):
        super().finish_follow(ctx, index, common)
        if index == 1:
            ctx.Dr2 = production.PRODUCTION_ENTRY

    def restore(self):
        if self.city_frame or self.birth_frame or self.watch_growth or self.growth_frame:
            raise RuntimeError('Original second Spartan production trace ended inside a watched call')
        super().restore()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('executable', 'events', 'arm', 'stop'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    exe = args.executable
    if exe.stat().st_size != debug.EXECUTABLE_SIZE or hashlib.sha256(exe.read_bytes()).hexdigest() != debug.EXECUTABLE_SHA256:
        raise RuntimeError('Unsupported original Spartan second Colony Pod executable')
    with args.events.open('x', buffering=1, encoding='utf-8') as output:
        SecondColonyObserver(output).run(exe, args.arm, args.stop)


if __name__ == '__main__':
    main()
