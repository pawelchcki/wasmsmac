"""Observe original Spartan city production, mineral debit, and unit birth."""

import argparse
import ctypes as c
import hashlib
from pathlib import Path
import struct
import sys

SOURCE = Path(__file__).resolve()
sys.path[:0] = [str(SOURCE.parent), str(SOURCE.parents[1])]
import ai_spartan_recon_use_win as prior
import ai_city_growth_win as growth
import ai_spartan_completion_gate_win as gate
import ai_spartan_colony_population_win as population

debug, production = prior.debug, prior.production
OWNER, BASE, START, END = 5, 4, 13, 20


class CompletionObserver(prior.ReconUseObserver):
    def __init__(self, output):
        super().__init__(output)
        self.entries = (production.PRODUCTION_ENTRY, production.SELECTION_ENTRY, population.MINERAL_COMPARE,
                        prior.allocation.CREATE)

    def arm(self, request):
        for address, guard in ((population.MINERAL_COMPARE, population.COMPARE_BYTES),
                               (gate.DEBIT, bytes.fromhex(gate.GUARD_BYTES[gate.DEBIT]))):
            if self.read(address, len(guard)) != guard:
                raise RuntimeError('Original colony completion lost its mineral read or debit edge')
        super().arm(request)

    def city(self, slot, current=False):
        state = super().city(slot, current)
        address = production.BASE_TABLE + slot * production.BASE_STRIDE
        return dict(state, resources=growth.decode_base(self.read(address, production.BASE_STRIDE)))

    def spartan_units(self):
        actors = super().spartan_units()
        for actor in actors:
            address = debug.UNIT_TABLE + actor['slot'] * debug.UNIT_STRIDE
            prefix = self.read(address + 40, 8)
            owner = self.read(address + debug.UNIT_OWNER_OFFSET, 1)[0]
            if owner != OWNER:
                raise RuntimeError('Original Spartan Colony Pod allocator lost its owner')
            actor.update(owner=owner, home=struct.unpack_from('<h', prefix, 6)[0], movement_spent=prefix[0])
        return actors

    def begin(self, ctx, index, turn, active):
        if active != OWNER or not START <= turn <= END:
            return
        current = self.word(production.CURRENT_BASE_ID)
        if index == 0 and current == BASE and self.word(ctx.Esp) == production.PRODUCTION_RETURN:
            self.store(ctx, index, ('production-entry', 'production-return'), self.city(BASE, current=True), BASE)
            self.register(ctx, 2, population.MINERAL_COMPARE)
        elif index == 1 and self.word(ctx.Esp + 4) == BASE and self.word(ctx.Esp) in prior.SELECTION_RETURNS:
            self.store(ctx, index, ('selection-entry', 'selection-return'), self.city(BASE), BASE)
        elif index == 3 and current == BASE and 0 in self.frames:
            design, owner, x, y = struct.unpack('<4i', self.read(ctx.Esp + 4, 16))
            if owner != OWNER or self.word(ctx.Esp) != prior.allocation.CREATE_RETURN:
                return
            city = self.city(BASE, current=True)
            if (city['x'], city['y'], city['project_id']) != (x, y, design):
                raise RuntimeError('Original Spartan Colony Pod allocation lost its producing city')
            fields = dict(city, prototype=design, unit_count=self.word(prior.movement.UNIT_COUNT))
            self.store(ctx, index, ('allocation-entry', 'allocation-return'), fields, BASE)

    def observe_hit(self):
        ctx = self.context()
        if ctx.Dr6 & 15 != 4:
            return super().observe_hit()
        turn, active = self.word(debug.CURRENT_TURN), self.word(debug.ACTIVE_FACTION)
        if active == OWNER and START <= turn <= END and 0 in self.frames:
            self.observe_minerals(ctx)
        ctx.EFlags |= debug.RESUME_FLAG
        ctx.Dr6 = 0
        ctx.flags = debug.CONTEXT_CONTROL_DEBUG
        debug.ensure(self.api.Wow64SetThreadContext(self.info.thread, c.byref(ctx)))

    def observe_minerals(self, ctx):
        city = self.city(BASE, current=True)
        if ctx.Ecx != self.word(production.CURRENT_BASE_POINTER) or not 0 < ctx.Edi < 2000:
            raise RuntimeError('Original colony completion lost its active native mineral field')
        if ctx.Eip == population.MINERAL_COMPARE:
            self.emit('production-mineral-compare', **city, required_minerals=ctx.Edi)
            if city['minerals'] >= ctx.Edi:
                self.register(ctx, 2, gate.DEBIT)
        elif ctx.Eip == gate.DEBIT:
            self.emit('production-mineral-debit-entry', **city, required_minerals=ctx.Edi)
            self.register(ctx, 2, population.MINERAL_COMPARE)
        else:
            raise RuntimeError('Invalid original colony completion hardware boundary')

    def end(self, ctx, index, turn, active):
        if index == 0:
            self.register(ctx, 2, population.MINERAL_COMPARE)
        super().end(ctx, index, turn, active)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('executable', 'events', 'arm', 'stop'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    exe = args.executable
    if exe.stat().st_size != debug.EXECUTABLE_SIZE or hashlib.sha256(exe.read_bytes()).hexdigest() != debug.EXECUTABLE_SHA256:
        raise RuntimeError('Unsupported original Spartan Colony Pod executable')
    with args.events.open('x', buffering=1, encoding='utf-8') as output:
        CompletionObserver(output).run(exe, args.arm, args.stop)


if __name__ == '__main__':
    main()
