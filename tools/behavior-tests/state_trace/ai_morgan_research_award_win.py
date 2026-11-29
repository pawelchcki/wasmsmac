"""Observe the original Morgan labs threshold, ownership store and next research target."""

import argparse
import hashlib
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ai_first_research_targets_win as early
import ai_morgan_free_market_win as policy

completion, technology, debug = early.research, early.tech, early.debug
OWNER, TURN, CAPITAL_SLOT, CAPITAL = 4, 7, 3, [37, 53]
AWARD, NEXT_TARGET = 45, 0
TARGET_CLEARED = 0x005BE603
COURSE = (
    (completion.RESEARCH, 'research-entry'),
    (completion.COMPARE, 'threshold-test'),
    (technology.ADVANCE, 'advance-entry'),
    (TARGET_CLEARED, 'target-cleared'),
    (technology.ACQUIRE, 'acquisition-entry'),
    (technology.OWNERSHIP_STORED, 'ownership-write'),
    (completion.ACQUIRE_RETURN, 'acquisition-return'),
    (completion.ADVANCE_RETURN, 'advance-return'),
    (completion.LABS_ZEROED, 'labs-reset'),
    (technology.SELECT, 'selection-entry'),
    (early.CHOOSE, 'chooser-entry'),
    (early.CHOOSE_RETURN, 'chooser-return'),
    (early.TARGET_WRITTEN, 'target-write'),
    (completion.SELECT_RETURN, 'selection-return'),
    (completion.RESEARCH_RETURN, 'research-return'),
)


class AwardObserver(debug.Observer):
    def __init__(self, output):
        super().__init__(output)
        self.step = 0
        self.frames = []
        self.start_ownership = None
        self.awarded_ownership = None

    def state(self):
        accumulated, target = struct.unpack('<ii', self.read(early.LABS + OWNER * early.FACTION_STRIDE, 8))
        ownership = self.read(technology.TECH_OWNERS, technology.TECH_COUNT)
        energy, _, _, pending, _, _, _, current = struct.unpack('<8i', self.read(policy.FACTION_STATE, 32))
        return dict(turn=self.word(debug.CURRENT_TURN), owner=self.word(debug.ACTIVE_FACTION),
                    labs=accumulated, target=target, owned=[i for i, mask in enumerate(ownership) if mask & (1 << OWNER)],
                    credits=energy, pending_economics=pending, current_economics=current)

    def arm(self, owner):
        state = self.state()
        if ((owner, state['turn'], state['labs'], state['target'], state['owned']) != (OWNER, TURN, 9, AWARD, [1])
                or self.word(completion.BASE_COUNT) != 7 or self.read(0x00400000, 2) != b'MZ'
                or self.read(technology.HUMAN_PLAYERS, 1) != b'\x02'):
            raise RuntimeError('Original Morgan award armed outside its stock research checkpoint')
        calls = dict(completion.CALLS)
        calls[early.CHOOSE_RETURN] = early.CHOOSE
        for returned, target in calls.items():
            instruction = self.read(returned - 5, 5)
            if instruction[0] != 0xe8 or returned + struct.unpack_from('<i', instruction, 1)[0] != target:
                raise RuntimeError('Original Morgan award found an unexpected call edge')
        stores = (
            (technology.OWNERSHIP_STORED, b'\x88\x99' + struct.pack('<I', technology.TECH_OWNERS)),
            (TARGET_CLEARED, b'\xc7\x87' + struct.pack('<Ii', early.TARGET, -1)),
            (completion.LABS_ZEROED, b'\xc7\x87' + struct.pack('<Ii', early.LABS, 0)),
            (early.TARGET_WRITTEN, b'\x89\x1c\xb5' + struct.pack('<I', early.TARGET)),
        )
        if (any(self.read(address - len(opcodes), len(opcodes)) != opcodes for address, opcodes in stores)
                or self.read(completion.COMPARE, 8) != b'\x39\x87\xa8\xcd\x96\x00\x7c\x5c'):
            raise RuntimeError('Original Morgan award found an unexpected target, labs or ownership operand')
        hooks = (completion.RESEARCH, 0, 0, 0, 0, 1)
        debug.ensure(self.api.SuspendThread(self.info.thread) != 0xffffffff)
        try:
            self.previous_registers = self.registers(self.context())
            self.replace_registers(hooks)
            actual = self.registers(self.context())
            if (actual[:4], actual[5]) != (hooks[:4], hooks[5]):
                raise RuntimeError('Original Morgan award failed execution watch readback')
        finally:
            debug.ensure(self.api.ResumeThread(self.info.thread) != 0xffffffff)
        self.unit_position = True
        self.emit('ready')

    def enter(self, ctx, returned):
        if struct.unpack('<Ii', self.read(ctx.Esp, 8)) != (returned, OWNER):
            raise RuntimeError('Original Morgan award changed the verified caller or owner operand')
        self.frames.append((returned, ctx.Esp + 4))

    def leave(self, ctx):
        if not self.frames or self.frames.pop() != (ctx.Eip, ctx.Esp):
            raise RuntimeError('Original Morgan award missed its verified return address or stack')

    def research(self, ctx):
        self.enter(ctx, completion.RESEARCH_RETURN)
        slot = self.word(completion.CURRENT_BASE)
        address = completion.BASE_TABLE + slot * completion.BASE_STRIDE
        if slot != CAPITAL_SLOT or self.word(completion.CURRENT_BASE_POINTER) != address:
            raise RuntimeError('Original Morgan research contribution came from another base slot')
        x, y, owner = struct.unpack('<hhB', self.read(address, 5))
        if ([x, y], owner) != (CAPITAL, OWNER):
            raise RuntimeError('Original Morgan research contribution came from another base tile')
        self.start_ownership = self.read(technology.TECH_OWNERS, technology.TECH_COUNT)
        row = bytearray(self.start_ownership)
        row[AWARD] |= 1 << OWNER
        self.awarded_ownership = bytes(row)
        return dict(city_slot=slot, tile=[x, y], contribution=debug.c.c_int32(self.word(ctx.Esp + 8)).value)

    def handle(self, ctx, state):
        ip = ctx.Eip
        owner_offset = OWNER * early.FACTION_STRIDE
        if ip == completion.RESEARCH:
            return self.research(ctx)
        ownership = self.read(technology.TECH_OWNERS, technology.TECH_COUNT)
        expected = self.start_ownership if self.step < 5 else self.awarded_ownership
        if ownership != expected:
            raise RuntimeError('Original Morgan research changed unrelated ownership or missed its store')
        if ip == completion.COMPARE:
            if (ctx.Esi, ctx.Edi) != (OWNER, owner_offset):
                raise RuntimeError('Original Morgan labs comparison addressed a different faction')
            return {'required': debug.c.c_int32(ctx.Eax).value}
        if ip == technology.ADVANCE:
            self.enter(ctx, completion.ADVANCE_RETURN)
        elif ip == TARGET_CLEARED:
            if (ctx.Esi, ctx.Edi, state['target']) != (OWNER, owner_offset, -1):
                raise RuntimeError('Original Morgan award did not clear its completed target')
        elif ip == technology.ACQUIRE:
            self.enter(ctx, completion.ACQUIRE_RETURN)
            operands = list(struct.unpack('<4i', self.read(ctx.Esp + 4, 16)))
            if operands != [OWNER, AWARD, 0, 0]:
                raise RuntimeError('Original Morgan technology award received different native operands')
            return {'arguments': operands}
        elif ip == technology.OWNERSHIP_STORED:
            if (ctx.Ebp, ctx.Ecx, ctx.Edi, ctx.Ebx & 255) != (self.frames[-1][1] - 8, AWARD, OWNER, ownership[AWARD]):
                raise RuntimeError('Original Morgan technology store addressed the wrong row or owner')
            return {'technology': AWARD}
        elif ip == completion.ACQUIRE_RETURN:
            self.leave(ctx)
        elif ip in (completion.ADVANCE_RETURN, early.CHOOSE_RETURN, completion.SELECT_RETURN):
            self.leave(ctx)
            result = debug.c.c_int32(ctx.Eax).value
            expected_result = AWARD if ip == completion.ADVANCE_RETURN else NEXT_TARGET
            if result != expected_result:
                raise RuntimeError('Original Morgan award or next choice returned an unexpected technology')
            return {'result': result}
        elif ip == completion.LABS_ZEROED:
            if (ctx.Esi, ctx.Edi, state['labs']) != (OWNER, owner_offset, 0):
                raise RuntimeError('Original Morgan research did not reset its own labs stock')
        elif ip == technology.SELECT:
            self.enter(ctx, completion.SELECT_RETURN)
        elif ip == early.CHOOSE:
            self.enter(ctx, early.CHOOSE_RETURN)
            operands = list(struct.unpack('<4i', self.read(ctx.Esp + 4, 16)))
            if operands != [OWNER, 0, -1, 0]:
                raise RuntimeError('Original Morgan next research chooser received different native operands')
            return {'arguments': operands}
        elif ip == early.TARGET_WRITTEN:
            if (ctx.Esi * 4, ctx.Ebx, state['target']) != (owner_offset, NEXT_TARGET, NEXT_TARGET):
                raise RuntimeError('Original Morgan next target write addressed the wrong faction or result')
        elif ip == completion.RESEARCH_RETURN:
            self.leave(ctx)
        return {}

    def observe_hit(self):
        ctx = self.context()
        if self.step >= len(COURSE) or ctx.Dr6 & 15 != 1 or ctx.Eip != COURSE[self.step][0]:
            raise RuntimeError('Original Morgan award received an unexpected execution watch')
        if self.step != 0 or self.word(ctx.Esp + 4) == OWNER:
            state = self.state()
            if (state['turn'], state['owner']) != (TURN, OWNER):
                raise RuntimeError('Original Morgan award escaped its verified owner turn')
            self.emit(COURSE[self.step][1], **state, **self.handle(ctx, state))
            self.step += 1
            if self.step == len(COURSE):
                ctx.Dr0 = ctx.Dr7 = 0
            else:
                ctx.Dr0 = COURSE[self.step][0]
        ctx.Dr6 = 0
        ctx.EFlags |= debug.RESUME_FLAG
        ctx.flags = debug.CONTEXT_CONTROL_DEBUG
        debug.ensure(self.api.Wow64SetThreadContext(self.info.thread, debug.c.byref(ctx)))

    def restore(self):
        if self.frames or self.step != len(COURSE):
            raise RuntimeError('Original Morgan award did not reach every verified call phase')
        super().restore()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for operand in ('executable', 'events', 'arm', 'stop'):
        parser.add_argument(operand, type=Path)
    args = parser.parse_args()
    exe = args.executable
    if exe.stat().st_size != debug.EXECUTABLE_SIZE or hashlib.sha256(exe.read_bytes()).hexdigest() != debug.EXECUTABLE_SHA256:
        raise RuntimeError('Unsupported original executable fingerprint')
    with args.events.open('x', buffering=1, encoding='utf-8') as output:
        AwardObserver(output).run(exe, args.arm, args.stop)


if __name__ == '__main__':
    main()
