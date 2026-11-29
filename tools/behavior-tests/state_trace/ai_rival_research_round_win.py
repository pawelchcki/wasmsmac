"""Observe six original rival research calls in the same ordinary farm-map turn."""

import argparse
import hashlib
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ai_morgan_research_award_win as award

completion, technology, debug, early = award.completion, award.technology, award.debug, award.early
TURN, OWNERS = 10, (2, 3, 4, 5, 6, 7)
AWARDED = {4: 0, 5: 3, 7: 6}
NEXT_TARGET = 4
ENTRY, COMPARE, RETURN = award.COURSE[0], award.COURSE[1], award.COURSE[-1]
PLAN = {
    2: (ENTRY, COMPARE, RETURN),
    3: (ENTRY, COMPARE, RETURN),
    4: award.COURSE,
    5: award.COURSE,
    6: (ENTRY, RETURN),
    7: award.COURSE,
}


class RivalResearchObserver(debug.Observer):
    def __init__(self, output):
        super().__init__(output)
        self.index = self.step = 0
        self.frames = []
        self.ownership = None

    def verify_sites(self):
        calls = dict(completion.CALLS)
        calls[early.CHOOSE_RETURN] = early.CHOOSE
        for returned, target in calls.items():
            instruction = self.read(returned - 5, 5)
            if instruction[0] != 0xe8 or returned + struct.unpack_from('<i', instruction, 1)[0] != target:
                raise RuntimeError('Original rival research changed a verified caller')
        stores = (
            (technology.OWNERSHIP_STORED, b'\x88\x99' + struct.pack('<I', technology.TECH_OWNERS)),
            (award.TARGET_CLEARED, b'\xc7\x87' + struct.pack('<Ii', early.TARGET, -1)),
            (completion.LABS_ZEROED, b'\xc7\x87' + struct.pack('<Ii', early.LABS, 0)),
            (early.TARGET_WRITTEN, b'\x89\x1c\xb5' + struct.pack('<I', early.TARGET)),
        )
        if (any(self.read(site - len(code), len(code)) != code for site, code in stores)
                or self.read(completion.COMPARE, 8) != b'\x39\x87\xa8\xcd\x96\x00\x7c\x5c'):
            raise RuntimeError('Original rival research changed a verified labs, target or ownership instruction')

    def arm(self, request):
        if ((request, self.word(debug.CURRENT_TURN), self.word(completion.BASE_COUNT)) != (0, TURN, 7)
                or self.read(0x00400000, 2) != b'MZ' or self.read(technology.HUMAN_PLAYERS, 1) != b'\x02'):
            raise RuntimeError('Original rival research observer armed outside its declared farm-map round')
        self.verify_sites()
        hooks = (completion.RESEARCH, 0, 0, 0, 0, 1)
        debug.ensure(self.api.SuspendThread(self.info.thread) != 0xffffffff)
        try:
            self.previous_registers = self.registers(self.context())
            self.replace_registers(hooks)
            actual = self.registers(self.context())
            if (actual[:4], actual[5]) != (hooks[:4], hooks[5]):
                raise RuntimeError('Original rival research failed execution-watch readback')
        finally:
            debug.ensure(self.api.ResumeThread(self.info.thread) != 0xffffffff)
        self.unit_position = True
        self.emit('ready')

    def state(self, owner, ordering):
        labs, target = struct.unpack('<ii', self.read(early.LABS + owner * early.FACTION_STRIDE, 8))
        return dict(turn=TURN, owner=owner, labs=labs, target=target,
                    owned=[tech for tech, mask in enumerate(ordering) if mask & (1 << owner)])

    def enter(self, ctx, owner, returned):
        if struct.unpack('<Ii', self.read(ctx.Esp, 8)) != (returned, owner):
            raise RuntimeError('Original rival research changed its verified caller or owner')
        self.frames.append((returned, ctx.Esp + 4))

    def leave(self, ctx):
        if not self.frames or self.frames.pop() != (ctx.Eip, ctx.Esp):
            raise RuntimeError('Original rival research missed a recorded return address or stack')

    def contribution(self, ctx, owner):
        self.enter(ctx, owner, completion.RESEARCH_RETURN)
        slot = self.word(completion.CURRENT_BASE)
        address = completion.BASE_TABLE + completion.BASE_STRIDE * slot
        if slot != owner - 1 or self.word(completion.CURRENT_BASE_POINTER) != address:
            raise RuntimeError('Original rival research came from an unexpected city slot')
        x, y, native_owner = struct.unpack('<hhB', self.read(address, 5))
        if ((x, y), native_owner) != (early.CAPITALS[owner], owner):
            raise RuntimeError('Original rival research came from another city tile')
        return dict(city_slot=slot, tile=[x, y], contribution=debug.c.c_int32(self.word(ctx.Esp + 8)).value)

    def handle(self, ctx, owner, kind, state, ownership):
        offset = owner * early.FACTION_STRIDE
        tech = AWARDED.get(owner)
        if kind == 'research-entry':
            return self.contribution(ctx, owner)
        if kind == 'threshold-test':
            if (ctx.Esi, ctx.Edi) != (owner, offset):
                raise RuntimeError('Original rival labs comparison accessed a different faction')
            return {'required': debug.c.c_int32(ctx.Eax).value}
        if kind == 'advance-entry':
            self.enter(ctx, owner, completion.ADVANCE_RETURN)
        elif kind == 'target-cleared':
            if (ctx.Esi, ctx.Edi, state['target']) != (owner, offset, -1):
                raise RuntimeError('Original rival research did not clear its completed target')
        elif kind == 'acquisition-entry':
            self.enter(ctx, owner, completion.ACQUIRE_RETURN)
            arguments = list(struct.unpack('<4i', self.read(ctx.Esp + 4, 16)))
            if arguments != [owner, tech, 0, 0]:
                raise RuntimeError('Original rival award received different native operands')
            return {'arguments': arguments}
        elif kind == 'ownership-write':
            if (ctx.Ebp, ctx.Ecx, ctx.Edi, ctx.Ebx & 255) != (self.frames[-1][1] - 8, tech, owner, ownership[tech]):
                raise RuntimeError('Original rival award changed its aligned technology row or faction bit')
            return {'technology': tech}
        elif kind in ('advance-return', 'chooser-return', 'selection-return'):
            self.leave(ctx)
            result = debug.c.c_int32(ctx.Eax).value
            if result != (tech if kind == 'advance-return' else NEXT_TARGET):
                raise RuntimeError('Original rival advance or chooser returned a different technology')
            return {'result': result}
        elif kind == 'labs-reset':
            if (ctx.Esi, ctx.Edi, state['labs']) != (owner, offset, 0):
                raise RuntimeError('Original rival research reset a different city contribution stock')
        elif kind == 'selection-entry':
            self.enter(ctx, owner, completion.SELECT_RETURN)
        elif kind == 'chooser-entry':
            self.enter(ctx, owner, early.CHOOSE_RETURN)
            arguments = list(struct.unpack('<4i', self.read(ctx.Esp + 4, 16)))
            if arguments != [owner, 0, -1, 0]:
                raise RuntimeError('Original rival chooser received different native operands')
            return {'arguments': arguments}
        elif kind == 'target-write':
            if (ctx.Esi * 4, ctx.Ebx, state['target']) != (offset, NEXT_TARGET, NEXT_TARGET):
                raise RuntimeError('Original rival next-target store disagreed with its owner or result')
        elif kind in ('acquisition-return', 'research-return'):
            self.leave(ctx)
        return {}

    def verify_bitmap(self, ownership, owner, kind):
        if self.ownership is None:
            self.ownership = ownership
        if kind == 'ownership-write':
            tech = AWARDED[owner]
            changed = bytearray(self.ownership)
            if changed[tech] & (1 << owner):
                raise RuntimeError('Original rival technology ownership bit was already set before acquisition')
            changed[tech] |= 1 << owner
            self.ownership = bytes(changed)
        if ownership != self.ownership:
            raise RuntimeError('Original rival research changed an unrelated faction bit or technology row')

    def observe_hit(self):
        ctx = self.context()
        owner = OWNERS[self.index]
        course = PLAN[owner]
        ip, kind = course[self.step]
        if ctx.Dr6 & 15 != 1 or ctx.Eip != ip:
            raise RuntimeError('Original rival research received an unexpected execution watch')
        argument = self.word(ctx.Esp + 4) if self.step == 0 else owner
        if argument != 1:
            if (self.word(debug.CURRENT_TURN), self.word(debug.ACTIVE_FACTION), argument) != (TURN, owner, owner):
                raise RuntimeError('Original rival research changed its owner sequence or native round')
            ownership = self.read(technology.TECH_OWNERS, technology.TECH_COUNT)
            self.verify_bitmap(ownership, owner, kind)
            state = self.state(owner, ownership)
            self.emit(kind, **state, **self.handle(ctx, owner, kind, state, ownership))
            self.step += 1
            if self.step == len(course):
                if self.frames:
                    raise RuntimeError('Original rival research left an unfinished nested call')
                self.index += 1
                self.step = 0
                if self.index == len(OWNERS):
                    ctx.Dr0 = ctx.Dr7 = 0
                else:
                    ctx.Dr0 = ENTRY[0]
            else:
                ctx.Dr0 = course[self.step][0]
        ctx.Dr6 = 0
        ctx.EFlags |= debug.RESUME_FLAG
        ctx.flags = debug.CONTEXT_CONTROL_DEBUG
        debug.ensure(self.api.Wow64SetThreadContext(self.info.thread, debug.c.byref(ctx)))

    def restore(self):
        if self.frames or self.index != len(OWNERS):
            raise RuntimeError('Original research did not observe every rival capital call')
        super().restore()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for operand in ('executable', 'events', 'arm', 'stop'):
        parser.add_argument(operand, type=Path)
    args = parser.parse_args()
    exe = args.executable
    if exe.stat().st_size != debug.EXECUTABLE_SIZE or hashlib.sha256(exe.read_bytes()).hexdigest() != debug.EXECUTABLE_SHA256:
        raise RuntimeError('Unsupported original executable for the six-rival research round')
    with args.events.open('x', buffering=1, encoding='utf-8') as output:
        RivalResearchObserver(output).run(exe, args.arm, args.stop)


if __name__ == '__main__':
    main()
