"""Read original Secrets research, chooser and ownership edges in the stock game."""

import argparse
import hashlib
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ai_first_research_targets_win as early

completion, technology, debug = early.research, early.tech, early.debug
TURN, OWNER, CITY_SLOT, CITY_TILE = 26, 3, 2, [12, 8]
START_TECHS = [0, 2, 3, 4, 32]
WATCH_RESEARCH = 0x15
WATCH_ACQUISITION = 0x55


class BonusObserver(debug.Observer):
    def __init__(self, output):
        super().__init__(output)
        self.research = None
        self.chooser = None
        self.acquire = []
        self.bitmap = None
        self.finished = False

    def state(self):
        labs, target = struct.unpack('<ii', self.read(early.LABS + OWNER * early.FACTION_STRIDE, 8))
        bitmap = self.read(technology.TECH_OWNERS, technology.TECH_COUNT)
        return dict(turn=self.word(debug.CURRENT_TURN), active=self.word(debug.ACTIVE_FACTION), labs=labs,
                    target=target, owned=[i for i, mask in enumerate(bitmap) if mask & (1 << OWNER)])

    def verify_call(self, target, returned):
        instruction = self.read(returned - 5, 5)
        if instruction[0] != 0xe8 or returned + struct.unpack_from('<i', instruction, 1)[0] != target:
            raise RuntimeError('Original University bonus reached an unverified direct call')

    def arm(self, request):
        state = self.state()
        if ((request, state['turn'], state['labs'], state['target'], state['owned']) != (OWNER, TURN, 21, 48, START_TECHS)
                or self.word(completion.BASE_COUNT) != 7 or self.read(0x00400000, 2) != b'MZ'
                or self.read(technology.HUMAN_PLAYERS, 1) != b'\x02'):
            raise RuntimeError('Original University bonus armed outside the frozen MY2126 boundary')
        self.verify_call(completion.RESEARCH, completion.RESEARCH_RETURN)
        opcodes = b'\x88\x99' + struct.pack('<I', technology.TECH_OWNERS)
        if (self.read(technology.OWNERSHIP_STORED - len(opcodes), len(opcodes)) != opcodes
                or self.read(completion.COMPARE, 8) != b'\x39\x87\xa8\xcd\x96\x00\x7c\x5c'):
            raise RuntimeError('Original ownership or lab comparison instruction changed')
        hooks = (completion.RESEARCH, completion.COMPARE, technology.ACQUIRE, 0, 0, WATCH_RESEARCH)
        debug.ensure(self.api.SuspendThread(self.info.thread) != 0xffffffff)
        try:
            self.previous_registers = self.registers(self.context())
            self.replace_registers(hooks)
            now = self.registers(self.context())
            if (now[:4], now[5]) != (hooks[:4], hooks[5]):
                raise RuntimeError('Original University bonus execution watch failed readback')
        finally:
            debug.ensure(self.api.ResumeThread(self.info.thread) != 0xffffffff)
        self.unit_position = True
        self.emit('ready')

    def capital(self):
        slot = self.word(completion.CURRENT_BASE)
        address = completion.BASE_TABLE + slot * completion.BASE_STRIDE
        x, y, owner = struct.unpack('<hhB', self.read(address, 5))
        if (slot, self.word(completion.CURRENT_BASE_POINTER), owner, [x, y]) != (CITY_SLOT, address, OWNER, CITY_TILE):
            raise RuntimeError('Original University bonus research missed its verified capital')
        return {'city_slot': slot, 'city_tile': [x, y]}

    def active_state(self):
        state = self.state()
        if self.research is None or (state['turn'], state['active']) != (TURN, OWNER):
            raise RuntimeError('Original research bonus escaped its guarded owner and time window')
        return state

    def research_edge(self, ctx):
        if ctx.Eip == completion.RESEARCH:
            returned, owner, contribution = struct.unpack('<Iii', self.read(ctx.Esp, 12))
            if owner != OWNER:
                return
            if returned != completion.RESEARCH_RETURN or self.research is not None:
                raise RuntimeError('Original University bonus research caller changed')
            self.research = ctx.Esp + 4
            self.bitmap = self.read(technology.TECH_OWNERS, technology.TECH_COUNT)
            self.emit('research-entry', contribution=contribution, **self.capital(), **self.active_state())
            ctx.Dr0 = returned
        elif (ctx.Eip, ctx.Esp) == (completion.RESEARCH_RETURN, self.research) and not self.acquire and self.chooser is None:
            if self.read(technology.TECH_OWNERS, technology.TECH_COUNT) != self.bitmap:
                raise RuntimeError('Original University bonus had an unwatched ownership change')
            self.emit('research-return', **self.capital(), **self.active_state())
            self.research = None
            self.finished = True
            ctx.Dr0 = ctx.Dr7 = 0
        else:
            raise RuntimeError('Original University research missed its paired return')

    def choice_edge(self, ctx):
        state = self.active_state()
        if ctx.Eip == completion.COMPARE:
            if (ctx.Esi, ctx.Edi) != (OWNER, OWNER * early.FACTION_STRIDE):
                raise RuntimeError('Original bonus threshold accessed another faction')
            self.emit('threshold-test', required=debug.c.c_int32(ctx.Eax).value, **state)
            ctx.Dr1 = early.CHOOSE
        elif ctx.Eip == early.CHOOSE:
            returned, *args = struct.unpack('<I4i', self.read(ctx.Esp, 20))
            self.verify_call(early.CHOOSE, returned)
            if args[0] != OWNER or self.chooser is not None:
                raise RuntimeError('Original University chooser used a different owner or nested unexpectedly')
            self.chooser = returned, ctx.Esp + 4
            ctx.Dr1 = returned
            self.emit('chooser-entry', arguments=args, **state)
        elif (ctx.Eip, ctx.Esp) == self.chooser:
            self.emit('chooser-return', result=debug.c.c_int32(ctx.Eax).value, **state)
            self.chooser = None
            ctx.Dr1 = early.CHOOSE
        else:
            raise RuntimeError('Original University chooser missed its paired return')

    def acquire_entry(self, ctx):
        returned, *arguments = struct.unpack('<I4i', self.read(ctx.Esp, 20))
        self.verify_call(technology.ACQUIRE, returned)
        owner, tech, _, _ = arguments
        if (owner != OWNER or not 0 <= tech < technology.TECH_COUNT or self.bitmap[tech] & (1 << OWNER)
                or self.read(technology.TECH_OWNERS, technology.TECH_COUNT) != self.bitmap):
            raise RuntimeError('Original University acquisition changed its owner or prior native ownership')
        self.acquire.append(dict(returned=returned, stack=ctx.Esp + 4, tech=tech, stored=False))
        self.emit('acquisition-entry', arguments=arguments, depth=len(self.acquire), **self.active_state())
        ctx.Dr3 = technology.OWNERSHIP_STORED
        ctx.Dr7 = WATCH_ACQUISITION

    def acquire_follow(self, ctx):
        frame = self.acquire[-1]
        tech, depth = frame['tech'], len(self.acquire)
        if ctx.Eip == technology.OWNERSHIP_STORED and not frame['stored']:
            changed = bytearray(self.bitmap)
            changed[tech] |= 1 << OWNER
            if (self.read(technology.TECH_OWNERS, technology.TECH_COUNT) != changed
                    or (ctx.Ebp, ctx.Ecx, ctx.Edi, ctx.Ebx & 255)
                    != (frame['stack'] - 8, tech, OWNER, changed[tech])):
                raise RuntimeError('Original University award wrote another ownership operand')
            self.bitmap = bytes(changed)
            frame['stored'] = True
            ctx.Dr3 = frame['returned']
            self.emit('ownership-write', technology=tech, depth=depth, **self.active_state())
        elif (ctx.Eip, ctx.Esp) == (frame['returned'], frame['stack']) and frame['stored']:
            if self.read(technology.TECH_OWNERS, technology.TECH_COUNT) != self.bitmap:
                raise RuntimeError('Original University acquisition had an unwatched ownership write')
            self.acquire.pop()
            self.emit('acquisition-return', technology=tech, depth=depth, **self.active_state())
            if self.acquire:
                outer = self.acquire[-1]
                ctx.Dr3 = outer['returned'] if outer['stored'] else technology.OWNERSHIP_STORED
            else:
                ctx.Dr3, ctx.Dr7 = 0, WATCH_RESEARCH
        else:
            raise RuntimeError('Original University acquisition lost its store or paired return')

    def observe_hit(self):
        ctx = self.context()
        hit = ctx.Dr6 & 15
        if hit == 1:
            self.research_edge(ctx)
        elif self.research is not None:
            if hit == 2:
                self.choice_edge(ctx)
            elif hit == 4:
                self.acquire_entry(ctx)
            elif hit == 8:
                self.acquire_follow(ctx)
            else:
                raise RuntimeError('Unexpected University execution watch during research')
        ctx.Dr6 = 0
        ctx.EFlags |= debug.RESUME_FLAG
        ctx.flags = debug.CONTEXT_CONTROL_DEBUG
        debug.ensure(self.api.Wow64SetThreadContext(self.info.thread, debug.c.byref(ctx)))

    def restore(self):
        if not self.finished or self.research is not None or self.chooser is not None or self.acquire:
            raise RuntimeError('Original University research did not reach its verified return')
        super().restore()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for operand in ('executable', 'events', 'arm', 'stop'):
        parser.add_argument(operand, type=Path)
    args = parser.parse_args()
    path = args.executable
    if path.stat().st_size != debug.EXECUTABLE_SIZE or hashlib.sha256(path.read_bytes()).hexdigest() != debug.EXECUTABLE_SHA256:
        raise RuntimeError('Unsupported original executable fingerprint')
    with args.events.open('x', buffering=1, encoding='utf-8') as output:
        BonusObserver(output).run(path, args.arm, args.stop)


if __name__ == '__main__':
    main()
