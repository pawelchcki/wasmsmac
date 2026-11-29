"""Read original Spartan yields, production and population correction."""

import argparse
import ctypes as c
import hashlib
from pathlib import Path
import sys

SOURCE = Path(__file__).resolve()
sys.path[:0] = [str(SOURCE.parent), str(SOURCE.parents[1])]
import ai_spartan_recon_use_win as prior
import ai_city_growth_win as growth


debug, production = prior.debug, prior.production
BASE, OWNER = 4, 5
FIRST, LAST = 68, 69
UPKEEP_YIELD_RETURN = 0x004F7A20
MINERAL_COMPARE = 0x004F0B6F
COMPARE_BYTES = b'\x39\x79\x40'


class PopulationObserver(prior.ReconUseObserver):
    def arm(self, request):
        self.check_call(UPKEEP_YIELD_RETURN, growth.YIELD)
        self.check_call(growth.GROWTH_RETURN, growth.GROWTH)
        if self.read(MINERAL_COMPARE, len(COMPARE_BYTES)) != COMPARE_BYTES:
            raise RuntimeError('Original Spartan mineral comparison does not read the expected native field')
        super().arm(request)

    @staticmethod
    def late(turn, active):
        return FIRST <= turn <= LAST and active == OWNER

    def current_sparta(self):
        return (self.word(production.CURRENT_BASE_ID), self.word(production.CURRENT_BASE_POINTER)) == (
            BASE, production.BASE_TABLE + BASE * production.BASE_STRIDE)

    def city(self, slot, current=False):
        state = super().city(slot, current)
        if self.late(state['turn'], state['owner']) and slot == BASE:
            address = production.BASE_TABLE + slot * production.BASE_STRIDE
            state['resources'] = growth.decode_base(self.read(address, production.BASE_STRIDE))
        return state

    def hook(self, ctx, index, target):
        entries = list(self.entries)
        entries[index] = target
        self.entries = tuple(entries)
        self.register(ctx, index, target)

    def begin(self, ctx, index, turn, active):
        if index == 2 and self.entries[index] != prior.UPGRADE:
            if not self.late(turn, active) or not self.current_sparta():
                return
            targets = {growth.YIELD: (UPKEEP_YIELD_RETURN, 'yield'),
                       growth.GROWTH: (growth.GROWTH_RETURN, 'growth')}
            if self.entries[index] not in targets:
                raise RuntimeError('Original Spartan upkeep lost its yield or growth watch')
            returned, kind = targets[self.entries[index]]
            if self.word(ctx.Esp) == returned:
                self.store(ctx, index, (kind + '-entry', kind + '-return'), self.city(BASE, current=True), BASE)
            return
        super().begin(ctx, index, turn, active)
        if index == 0 and self.late(turn, active) and index in self.frames:
            self.hook(ctx, 1, MINERAL_COMPARE)

    def end(self, ctx, index, turn, active):
        if index == 2 and self.late(turn, active):
            returned, stack, kind, before, slot = self.frames.pop(index)
            if not self.current_sparta() or (ctx.Eip, ctx.Esp, turn) != (returned, stack, before['turn']):
                raise RuntimeError('Original Spartan upkeep lost its exact return stack and city')
            self.emit(kind, **self.city(slot, current=True))
            self.hook(ctx, index, growth.GROWTH if kind == 'yield-return' else growth.YIELD)
            return
        super().end(ctx, index, turn, active)
        if (turn, active, index) == (FIRST - 1, OWNER, 1):
            # The last frozen stock selection has completed. Use its idle upgrade
            # register for actual upkeep on the two declared continuation rounds.
            self.hook(ctx, 2, growth.YIELD)
        if index == 0 and self.late(turn, active):
            self.hook(ctx, 1, production.SELECTION_ENTRY)

    def observe_hit(self):
        ctx = self.context()
        hit = ctx.Dr6 & 15
        if hit != 2 or ctx.Eip != MINERAL_COMPARE:
            return super().observe_hit()
        turn, active = self.word(debug.CURRENT_TURN), self.word(debug.ACTIVE_FACTION)
        if not self.late(turn, active) or 0 not in self.frames or not self.current_sparta():
            raise RuntimeError('Original Spartan mineral comparison escaped its production frame')
        if ctx.Ecx != self.word(production.CURRENT_BASE_POINTER) or not 0 < ctx.Edi < 2000:
            raise RuntimeError('Original Spartan mineral comparison missed its native cost or city')
        self.emit('production-mineral-compare', **self.city(BASE, current=True), required_minerals=ctx.Edi)
        ctx.EFlags |= debug.RESUME_FLAG
        ctx.Dr6 = 0
        ctx.flags = debug.CONTEXT_CONTROL_DEBUG
        debug.ensure(self.api.Wow64SetThreadContext(self.info.thread, c.byref(ctx)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('executable', 'events', 'arm', 'stop'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    exe = args.executable
    if exe.stat().st_size != debug.EXECUTABLE_SIZE or hashlib.sha256(exe.read_bytes()).hexdigest() != debug.EXECUTABLE_SHA256:
        raise RuntimeError('Unsupported original Spartan population executable')
    with args.events.open('x', buffering=1, encoding='utf-8') as output:
        PopulationObserver(output).run(exe, args.arm, args.stop)


if __name__ == '__main__':
    main()
