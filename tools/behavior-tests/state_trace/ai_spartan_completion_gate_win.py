"""Observe original production test and return edges inside Spartan upkeep."""

import argparse
import ctypes as c
import hashlib
from pathlib import Path
import sys

SOURCE = Path(__file__).resolve()
sys.path[:0] = [str(SOURCE.parent), str(SOURCE.parents[1])]
import ai_spartan_colony_population_win as prior


debug, production = prior.debug, prior.production
NUTRIENT_TEST = 0x004F086F
NUTRIENT_EDGE = 0x004F0871
NUTRIENT_EXIT = 0x004F08E7
COST_EDGE = 0x004F0B72
ROLE_TEST = 0x004F0BF6
ROLE_EDGE = 0x004F0BFD
SIZE_TEST = 0x004F0C03
SIZE_EDGE = 0x004F0C07
FACTION_TEST = 0x004F0C10
FACTION_EDGE = 0x004F0C17
ACTOR_TEST = 0x004F0C26
ACTOR_EDGE = 0x004F0C28
DIFFICULTY_EDGE = 0x004F0C36
AI_HANDLING = 0x004F0C43
AI_EXIT = 0x004F0CB7
DEBIT = 0x004F101C
EPILOGUE = 0x004F1EFE
DESIGNS, DESIGN_STRIDE = 0x009AB868, 52
FACTION_WORD, FACTION_STRIDE = 0x0096C9E8, 0x20CC
DIFFICULTY = 0x009A64C4
ZERO, SIGN, OVERFLOW = 0x40, 0x80, 0x800

GUARD_BYTES = {
    NUTRIENT_TEST: '85 c9 7d 79', NUTRIENT_EXIT: 'e9 12 16 00 00',
    COST_EDGE: '7d 79',
    ROLE_TEST: '80 bb 92 b8 9a 00 08 0f 85 83 03 00 00',
    SIZE_TEST: '80 79 06 01 0f 85 79 03 00 00',
    FACTION_TEST: '83 ba e8 c9 96 00 01 0f 8e 69 03 00 00',
    ACTOR_TEST: '84 d0 0f 85 8e 00 00 00',
    DIFFICULTY_EDGE - 3: '83 f8 03 7e 0b',
    AI_HANDLING: 'c7 85 d0 ab ff ff', AI_EXIT: 'e9 42 12 00 00',
    DEBIT: '8b 71 40 2b f7 89 71 40', EPILOGUE: '8d 8d 00 de ff ff',
}


class GateObserver(prior.PopulationObserver):
    def __init__(self, output):
        super().__init__(output)
        self.route = None
        self.cost = None

    def arm(self, request):
        for offset, source in GUARD_BYTES.items():
            expected = bytes.fromhex(source)
            if self.read(offset, len(expected)) != expected:
                raise RuntimeError('Original Spartan gate has an unverified instruction edge')
        super().arm(request)

    def begin(self, ctx, index, turn, active):
        super().begin(ctx, index, turn, active)
        if index == 0 and self.late(turn, active) and index in self.frames:
            self.route = None
            self.cost = None
            self.hook(ctx, 1, NUTRIENT_EDGE)
            self.hook(ctx, 2, DEBIT)

    def end(self, ctx, index, turn, active):
        if index == 0 and self.late(turn, active):
            if self.route is None or self.entries[1] != production.SELECTION_ENTRY:
                raise RuntimeError('Original Spartan production returned before its watched exit completed')
            self.hook(ctx, 2, prior.growth.GROWTH)
        super().end(ctx, index, turn, active)

    def gate(self, ctx):
        turn, active = self.word(debug.CURRENT_TURN), self.word(debug.ACTIVE_FACTION)
        if not self.late(turn, active) or not self.current_sparta() or 0 not in self.frames or 1 in self.frames:
            raise RuntimeError('Original Spartan gate escaped the watched production frame')
        if self.word(ctx.Ebp + 4) != self.frames[0][0]:
            raise RuntimeError('Original Spartan gate lost the production return stack')
        city = self.city(prior.BASE, current=True)
        here = ctx.Eip
        calls = {
            NUTRIENT_EDGE: self.nutrient,
            NUTRIENT_EXIT: self.early_exit,
            prior.MINERAL_COMPARE: self.cost_operand,
            COST_EDGE: self.cost_edge,
            ROLE_EDGE: self.role,
            SIZE_EDGE: self.size,
            FACTION_EDGE: self.faction_word,
            ACTOR_EDGE: self.owner,
            DIFFICULTY_EDGE: self.difficulty,
            AI_HANDLING: self.size_one_path,
            AI_EXIT: self.early_exit,
            EPILOGUE: self.epilogue,
        }
        calls[here](ctx, city)

    def nutrient(self, ctx, city):
        stored = city['resources']['nutrients_stored']
        defers = bool(ctx.EFlags & SIGN)
        if c.c_int32(ctx.Ecx).value != stored or bool(ctx.EFlags & OVERFLOW) or defers != (stored < 0):
            raise RuntimeError('Original Spartan nutrient test lost the signed native operand')
        self.emit('gate-nutrient-test', **city, below_zero=defers)
        if defers:
            self.route = 'negative-nutrients'
        self.hook(ctx, 1, NUTRIENT_EXIT if defers else prior.MINERAL_COMPARE)

    def cost_operand(self, ctx, city):
        if ctx.Ecx != self.word(production.CURRENT_BASE_POINTER) or not 0 < ctx.Edi < 2000:
            raise RuntimeError('Original Spartan project cost lost its live native city or operand')
        self.cost = ctx.Edi
        self.emit('production-mineral-compare', **city, required_minerals=self.cost)
        self.hook(ctx, 1, COST_EDGE)

    def cost_edge(self, ctx, city):
        enough = bool(ctx.EFlags & SIGN) == bool(ctx.EFlags & OVERFLOW)
        if not enough or city['minerals'] < self.cost:
            raise RuntimeError('Original Spartan mineral condition differs from its captured operands')
        self.emit('gate-mineral-branch', **city, enough_minerals=enough, required_minerals=self.cost)
        self.hook(ctx, 1, ROLE_EDGE)

    def role(self, ctx, city):
        prototype = self.word(ctx.Ebp - 0x18)
        design = self.read(DESIGNS + prototype * DESIGN_STRIDE, DESIGN_STRIDE)
        name = design[:32].split(b'\x00', 1)[0].decode('cp1252')
        same = bool(ctx.EFlags & ZERO)
        if (prototype, ctx.Ebx, name) != (city['project_id'], prototype * DESIGN_STRIDE, 'Colony Pod') or not same or design[42] != 8:
            raise RuntimeError('Original Spartan role comparison lost the current original Colony Pod design')
        self.emit('gate-design-byte-test', **city, design_name=name, design_byte=design[42], equal_to_eight=same)
        self.hook(ctx, 1, SIZE_EDGE)

    def size(self, ctx, city):
        same = bool(ctx.EFlags & ZERO)
        if ctx.Ecx != self.word(production.CURRENT_BASE_POINTER) or not same or city['resources']['population'] != 1:
            raise RuntimeError('Original Spartan size test lost the current native population')
        self.emit('gate-population-test', **city, equal_to_one=same)
        self.hook(ctx, 1, FACTION_EDGE)

    def faction_word(self, ctx, city):
        if ctx.Edx != city['owner'] * FACTION_STRIDE:
            raise RuntimeError('Original Spartan threshold test lost its owner-relative operand')
        value = self.word(FACTION_WORD + ctx.Edx)
        greater = not (ctx.EFlags & ZERO) and bool(ctx.EFlags & SIGN) == bool(ctx.EFlags & OVERFLOW)
        if not greater or not value > 1:
            raise RuntimeError('Original Spartan threshold test differs from the live owner-relative word')
        self.emit('gate-faction-word-test', **city, faction_word=value, greater_than_one=greater)
        self.hook(ctx, 1, ACTOR_EDGE)

    def owner(self, ctx, city):
        mask = self.read(production.HUMAN_MASK, 1)[0]
        city_bit = 1 << city['owner']
        human = not bool(ctx.EFlags & ZERO)
        if (ctx.Eax & 255, ctx.Edx & 255) != (city_bit, mask) or human or city_bit & mask:
            raise RuntimeError('Original Spartan size-one path missed the exact human owner mask')
        self.emit('gate-human-owner-test', **city, human=human, human_mask=mask)
        self.hook(ctx, 1, DIFFICULTY_EDGE)

    def difficulty(self, ctx, city):
        difficulty = self.word(DIFFICULTY)
        greater = not (ctx.EFlags & ZERO) and bool(ctx.EFlags & SIGN) == bool(ctx.EFlags & OVERFLOW)
        if ctx.Eax != difficulty or greater != (difficulty > 3):
            raise RuntimeError('Original Spartan size-one path lost the original difficulty condition')
        self.emit('gate-difficulty-test', **city, difficulty_code=difficulty, greater_than_three=greater)
        self.hook(ctx, 1, AI_HANDLING)

    def size_one_path(self, ctx, city):
        self.route = 'size-one-ai'
        self.emit('gate-size-one-ai-path', **city)
        self.hook(ctx, 1, AI_EXIT)

    def early_exit(self, ctx, city):
        routes = {NUTRIENT_EXIT: 'negative-nutrients', AI_EXIT: 'size-one-ai'}
        if self.route != routes[ctx.Eip]:
            raise RuntimeError('Original Spartan production reached an unexpected early exit')
        self.emit('gate-early-exit', **city, route=self.route)
        self.hook(ctx, 1, EPILOGUE)

    def epilogue(self, ctx, city):
        self.emit('gate-shared-epilogue', **city, route=self.route)
        self.hook(ctx, 1, production.SELECTION_ENTRY)

    def observe_hit(self):
        ctx = self.context()
        if ctx.Dr6 & 15 == 4 and ctx.Eip == DEBIT:
            raise RuntimeError('Original Spartan production reached the independently watched mineral debit')
        if ctx.Dr6 & 15 != 2 or self.entries[1] == production.SELECTION_ENTRY or 1 in self.frames:
            return super().observe_hit()
        if ctx.Eip != self.entries[1]:
            raise RuntimeError('Original Spartan gate missed its selected native instruction boundary')
        self.gate(ctx)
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
        raise RuntimeError('Unsupported original Spartan gate executable')
    with args.events.open('x', buffering=1, encoding='utf-8') as output:
        GateObserver(output).run(exe, args.arm, args.stop)


if __name__ == '__main__':
    main()
