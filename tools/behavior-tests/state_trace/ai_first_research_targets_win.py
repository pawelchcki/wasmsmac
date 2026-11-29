"""Observe the original first ordinary AI research calls and target writes."""

import argparse
import hashlib
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ai_research_completion_win as research

tech, debug = research.technology, research.debug
LABS, TARGET, FACTION_STRIDE = 0x0096CDA8, 0x0096CDAC, 0x20CC
CHOOSE, CHOOSE_RETURN, TARGET_WRITTEN = 0x005BEB70, 0x005BE4B1, 0x005BE4D4
WATCHES = 0x55
CAPITALS = {2: (1, 3), 3: (12, 8), 4: (37, 53), 5: (32, 20), 6: (9, 13), 7: (14, 60)}


class FirstTargetObserver(debug.Observer):
    def __init__(self, output):
        super().__init__(output)
        self.research = None
        self.selection = None
        self.chooser = None
        self.chosen = None
        self.writes = set()

    def call(self, returned, target):
        instruction = self.read(returned - 5, 5)
        if instruction[0] != 0xe8 or returned + struct.unpack_from('<i', instruction, 1)[0] != target:
            raise RuntimeError('Original target observer found an unexpected native call')

    def arm(self, request):
        if ((request, self.word(debug.CURRENT_TURN), self.word(research.BASE_COUNT)) != (0, 2, 7)
                or self.read(0x00400000, 2) != b'MZ' or self.read(tech.HUMAN_PLAYERS, 1) != b'\x02'):
            raise RuntimeError('Original first ordinary research observer armed outside the known opening')
        for returned, target in ((research.RESEARCH_RETURN, research.RESEARCH), (research.SELECT_RETURN, tech.SELECT),
                                 (CHOOSE_RETURN, CHOOSE)):
            self.call(returned, target)
        if (self.read(research.COMPARE, 8) != b'\x39\x87\xa8\xcd\x96\x00\x7c\x5c'
                or self.read(TARGET_WRITTEN - 7, 7) != b'\x89\x1c\xb5' + struct.pack('<I', TARGET)):
            raise RuntimeError('Original research target or threshold lost the verified native store or operand')
        hooks = (research.RESEARCH, tech.SELECT, research.COMPARE, debug.ENEMY_TURN, 0, WATCHES)
        debug.ensure(self.api.SuspendThread(self.info.thread) != 0xffffffff)
        try:
            self.previous_registers = self.registers(self.context())
            self.replace_registers(hooks)
            actual = self.registers(self.context())
            if actual[:4] != hooks[:4] or actual[5] != WATCHES:
                raise RuntimeError('Original first research watch registers failed their readback')
        finally:
            debug.ensure(self.api.ResumeThread(self.info.thread) != 0xffffffff)
        self.unit_position = True
        self.emit('ready')

    def state(self, owner):
        labs, target = struct.unpack('<ii', self.read(LABS + owner * FACTION_STRIDE, 8))
        ownership = self.read(tech.TECH_OWNERS, tech.TECH_COUNT)
        return dict(labs=labs, target=target, owned=[i for i, mask in enumerate(ownership) if mask & (1 << owner)])

    def research_edge(self, ctx, turn, owner):
        if ctx.Eip == research.RESEARCH:
            caller, argument, contribution = struct.unpack('<Iii', self.read(ctx.Esp, 12))
            if argument not in CAPITALS:
                return
            slot = self.word(research.CURRENT_BASE)
            base = research.BASE_TABLE + slot * research.BASE_STRIDE
            if (self.research is not None or (caller, argument, slot) != (research.RESEARCH_RETURN, owner, owner - 1)
                    or self.word(research.CURRENT_BASE_POINTER) != base or not 0 <= contribution <= 100):
                raise RuntimeError('Original first research call changed the faction, base or calling frame')
            x, y, native_owner = struct.unpack('<hhB', self.read(base, 5))
            if (x, y, native_owner) != (*CAPITALS[owner], owner):
                raise RuntimeError('Original first research came from a different capital')
            self.research = (ctx.Esp + 4, turn, owner, self.read(tech.TECH_OWNERS, tech.TECH_COUNT))
            self.emit('research-entry', turn=turn, owner=owner, city_slot=slot, tile=[x, y],
                      contribution=contribution, **self.state(owner))
            ctx.Dr0 = research.RESEARCH_RETURN
        else:
            stack, watched_turn, watched_owner, ownership = self.research
            if ((ctx.Eip, ctx.Esp, turn, owner) != (research.RESEARCH_RETURN, stack, watched_turn, watched_owner)
                    or self.selection is not None or self.chooser is not None or self.chosen is not None
                    or self.read(tech.TECH_OWNERS, tech.TECH_COUNT) != ownership):
                raise RuntimeError('Original first research missed its return, selection or stable ownership')
            self.emit('research-return', turn=turn, owner=owner, **self.state(owner))
            self.research = None
            ctx.Dr0 = research.RESEARCH

    def selection_edge(self, ctx, turn, owner):
        state = self.state(owner)
        if ctx.Eip == tech.SELECT:
            caller, argument = struct.unpack('<Ii', self.read(ctx.Esp, 8))
            if self.research is None:
                return
            if ((caller, argument) != (research.SELECT_RETURN, owner) or self.selection is not None or state['target'] != -1):
                raise RuntimeError('Original first research selector was outside the unset-target research frame')
            self.selection = ctx.Esp + 4
            self.emit('selection-entry', turn=turn, owner=owner, **state)
            ctx.Dr1, ctx.Dr2 = research.SELECT_RETURN, CHOOSE
        else:
            value = debug.c.c_int32(ctx.Eax).value
            if ((ctx.Eip, ctx.Esp) != (research.SELECT_RETURN, self.selection) or self.chooser is not None
                    or self.chosen is not None or value != state['target'] or (turn, owner) not in self.writes):
                raise RuntimeError('Original first research selector returned a target different from its original store')
            self.emit('selection-return', turn=turn, owner=owner, result=value, **state)
            self.selection = None
            ctx.Dr1, ctx.Dr2 = tech.SELECT, research.COMPARE

    def within(self, ctx, turn, owner):
        if self.research is None:
            return
        state = self.state(owner)
        if ctx.Eip == research.COMPARE:
            if (ctx.Esi, ctx.Edi) != (owner, owner * FACTION_STRIDE) or state['target'] < 0:
                raise RuntimeError('Original research threshold lost its active faction owner or target')
            self.emit('threshold-test', turn=turn, owner=owner, required=debug.c.c_int32(ctx.Eax).value, **state)
        elif ctx.Eip == CHOOSE:
            caller, candidate_owner, a, b, d = struct.unpack('<I4i', self.read(ctx.Esp, 20))
            args = [candidate_owner, a, b, d]
            if self.selection is None or self.chooser is not None or (caller, args) != (CHOOSE_RETURN, [owner, 0, -1, 0]):
                raise RuntimeError('Original first research chooser changed its observed original operands')
            self.chooser = ctx.Esp + 4
            self.emit('chooser-entry', turn=turn, owner=owner, arguments=args, **state)
            ctx.Dr2 = CHOOSE_RETURN
        elif ctx.Eip == CHOOSE_RETURN:
            picked = debug.c.c_int32(ctx.Eax).value
            if ctx.Esp != self.chooser or not 0 <= picked < tech.TECH_COUNT or picked in state['owned']:
                raise RuntimeError('Original first research chooser missed its saved stack or selected an owned entry')
            self.chosen = picked
            self.chooser = None
            self.emit('chooser-return', turn=turn, owner=owner, result=picked, **state)
            ctx.Dr2 = TARGET_WRITTEN
        elif ctx.Eip == TARGET_WRITTEN:
            if ((ctx.Esi * 4, ctx.Ebx, state['target']) != (owner * FACTION_STRIDE, self.chosen, self.chosen)
                    or (turn, owner) in self.writes or self.selection is None):
                raise RuntimeError('Original target write lost its actual offset or chooser result')
            self.writes.add((turn, owner))
            self.emit('target-write', turn=turn, owner=owner, **state)
            self.chosen = None
            ctx.Dr2 = research.COMPARE
        else:
            raise RuntimeError('Original first research observed an unverified nested edge')

    def observe_hit(self):
        ctx = self.context()
        hit = ctx.Dr6 & 15
        turn, owner = self.word(debug.CURRENT_TURN), self.word(debug.ACTIVE_FACTION)
        if turn in (2, 3):
            if hit == 1:
                self.research_edge(ctx, turn, owner)
            elif hit == 2:
                self.selection_edge(ctx, turn, owner)
            elif hit == 4:
                self.within(ctx, turn, owner)
            elif hit == 8 and ctx.Eip == debug.ENEMY_TURN:
                self.emit('faction-dispatch', turn=turn, owner=owner, faction=self.word(ctx.Esp + 4))
            else:
                raise RuntimeError('Original first research received an unexpected debug event')
        elif (hit, ctx.Eip, turn, owner) == (8, debug.ENEMY_TURN, 4, 0):
            self.emit('faction-dispatch', turn=turn, owner=owner, faction=self.word(ctx.Esp + 4))
            ctx.Dr7 = 0
        ctx.EFlags |= debug.RESUME_FLAG
        ctx.Dr6 = 0
        ctx.flags = debug.CONTEXT_CONTROL_DEBUG
        debug.ensure(self.api.Wow64SetThreadContext(self.info.thread, debug.c.byref(ctx)))

    def restore(self):
        if any(frame is not None for frame in (self.research, self.selection, self.chooser, self.chosen)):
            raise RuntimeError('Original first research stopped inside a native frame')
        super().restore()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('executable', 'events', 'arm', 'stop'):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    exe = args.executable
    if exe.stat().st_size != debug.EXECUTABLE_SIZE or hashlib.sha256(exe.read_bytes()).hexdigest() != debug.EXECUTABLE_SHA256:
        raise RuntimeError('Unsupported original first-research executable')
    with args.events.open('x', buffering=1, encoding='utf-8') as output:
        FirstTargetObserver(output).run(exe, args.arm, args.stop)


if __name__ == '__main__':
    main()
