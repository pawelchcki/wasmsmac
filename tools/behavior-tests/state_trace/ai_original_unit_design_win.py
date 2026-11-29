"""Observe original design consideration and placement using x86 debug registers."""

import argparse
import ctypes as c
import hashlib
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ai_base_decisions_win as production
import ai_pirate_naval_win as allocation
import ai_technology_win as technology

debug = production.debug
CONSIDER = 0x00581260
PROPOSE = 0x00580860
TECH_AWARD_DESIGN_RETURN = 0x005BB6D2
PROTOTYPES, PER_FACTION, SIZE = 0x009AB868, 64, 52
ACTIVE, PROTOTYPED = 1, 4
MORGAN = 4
MORGAN_DESIGN = 256
UNIT_COUNT = 0x009A64C8


def prototype(slot, raw):
    flags, = struct.unpack_from('<H', raw, 48)
    if not flags & ACTIVE:
        return None
    chassis, weapon, armor, reactor, capacity, cost = raw[36:42]
    name, terminator, _ = raw[:32].partition(b'\0')
    if not name or not terminator or any(value < 32 or value == 127 for value in name):
        raise ValueError('Original active design has an invalid native name')
    name = name.decode('cp1252')
    return dict(slot=slot, name=name, chassis=chassis, weapon=weapon, armor=armor, reactor=reactor,
                capacity=capacity, cost=cost, abilities=struct.unpack_from('<I', raw, 32)[0],
                obsolete=raw[44], flags=flags, prototyped=bool(flags & PROTOTYPED))


class DesignObserver(production.ProductionObserver):
    def __init__(self, output):
        super().__init__(output)
        self.consider_frame = None
        self.propose_frame = None
        self.birth_frame = None
        self.selection_frame = None

    def arm(self, slot):
        if (slot, self.word(production.BASE_COUNT), self.word(debug.CURRENT_TURN)) != (0, 0, 0):
            raise RuntimeError('Original design observer not armed before the starting world')
        self.check_call(TECH_AWARD_DESIGN_RETURN, CONSIDER)
        self.check_call(allocation.CREATE_RETURN, allocation.CREATE)
        self.check_call(production.SELECTION_RETURN, production.SELECTION_ENTRY)
        self.check_call(production.COMMIT_RETURN, production.COMMIT_ENTRY)
        hooks = (CONSIDER, allocation.CREATE, production.SELECTION_ENTRY, 0, 0, 0x15)
        debug.ensure(self.api.SuspendThread(self.info.thread) != 0xFFFFFFFF)
        try:
            self.previous_registers = self.registers(self.context())
            self.replace_registers(hooks)
            actual = self.registers(self.context())
            if actual[:4] != hooks[:4] or actual[5] != hooks[5]:
                raise RuntimeError('Original design observer lost watchpoints')
        finally:
            debug.ensure(self.api.ResumeThread(self.info.thread) != 0xFFFFFFFF)
        self.unit_position = True
        self.emit('ready')

    def bank(self, owner):
        start = PER_FACTION * owner
        rows = self.read(PROTOTYPES + SIZE * start, SIZE * PER_FACTION)
        return {i: prototype(i, rows[SIZE*k:SIZE*(k+1)]) for k, i in enumerate(range(start, start + PER_FACTION))}

    def scope(self):
        return dict(turn=self.word(debug.CURRENT_TURN), active=self.word(debug.ACTIVE_FACTION))

    def design(self, ctx):
        scope = self.scope()
        if ctx.Eip == CONSIDER:
            caller, owner = struct.unpack('<Ii', self.read(ctx.Esp, 8))
            if not 1 <= owner <= 7 or self.consider_frame or self.birth_frame or self.selection_frame:
                raise RuntimeError('Original design observer saw unexpected consideration nesting or owner')
            self.check_call(caller, CONSIDER)
            owned = self.read(technology.TECH_OWNERS, technology.TECH_COUNT)
            technologies = [i for i, mask in enumerate(owned) if mask & (1 << owner)]
            self.consider_frame = (ctx.Esp + 4, caller, owner, scope, self.bank(owner))
            self.emit('consider-entry', owner=owner, from_award=caller == TECH_AWARD_DESIGN_RETURN,
                      technologies=technologies, **scope)
            ctx.Dr0, ctx.Dr1 = caller, PROPOSE
            return
        stack, caller, owner, saved, before = self.consider_frame
        if (ctx.Eip, ctx.Esp, scope) != (caller, stack, saved) or self.propose_frame:
            raise RuntimeError('Original design observer consideration lost original stack or state')
        after = self.bank(owner)
        self.emit('consider-return', owner=owner, from_award=caller == TECH_AWARD_DESIGN_RETURN,
                  changed=[i for i in after if after[i] != before[i]], **scope)
        self.consider_frame = None
        ctx.Dr0, ctx.Dr1 = CONSIDER, allocation.CREATE

    def proposal(self, ctx):
        _, _, owner, scope, _ = self.consider_frame
        if ctx.Eip == PROPOSE:
            caller, faction, chassis, weapon, armor, flags, reactor = struct.unpack('<IiiiiIi', self.read(ctx.Esp, 28))
            self.check_call(caller, PROPOSE)
            if faction != owner or self.propose_frame:
                raise RuntimeError('Original design observer proposal missed faction consideration')
            args = dict(chassis=chassis, weapon=weapon, armor=armor, abilities=flags, reactor=reactor)
            self.propose_frame = (ctx.Esp + 4, caller, self.bank(owner) | self.bank(0))
            self.emit('proposal-entry', owner=owner, components=args, **scope)
            ctx.Dr1 = caller
            return
        stack, caller, before = self.propose_frame
        if (ctx.Eip, ctx.Esp, self.scope()) != (caller, stack, scope):
            raise RuntimeError('Original design observer proposal lost saved stack or state')
        after = self.bank(owner) | self.bank(0)
        result = c.c_int32(ctx.Eax).value
        if result != -1 and (result not in after or after[result] is None):
            raise RuntimeError('Original design observer proposal did not return an active stock or faction slot')
        self.emit('proposal-return', owner=owner, result=result, before=before.get(result), after=after.get(result),
                  changed=[i for i in after if after[i] != before[i]], **scope)
        self.propose_frame = None
        ctx.Dr1 = PROPOSE

    def select(self, ctx):
        if ctx.Eip == production.SELECTION_ENTRY:
            caller, slot = struct.unpack('<Ii', self.read(ctx.Esp, 8))
            if (self.word(debug.CURRENT_TURN), self.word(debug.ACTIVE_FACTION), caller, slot) != (
                    2, MORGAN, production.SELECTION_RETURN, 3):
                return
            if self.selection_frame or self.consider_frame or self.birth_frame:
                raise RuntimeError('Original design choice overlaps another tracked call')
            state = self.base_state(slot)
            if (state['x'], state['y']) != (37, 53) or state['project_id'] not in (0, MORGAN_DESIGN):
                raise RuntimeError('Original design choice missed its settled Morgan capital project')
            self.selection_frame = ctx.Esp + 4, state, None
            self.emit('project-select-entry', **self.scope(), city=state)
            ctx.Dr2 = production.SELECTION_RETURN
            return
        stack, before, selected = self.selection_frame
        state = self.base_state(3)
        if ctx.Eip == production.SELECTION_RETURN:
            if ctx.Esp != stack or state != before:
                raise RuntimeError('Original design choice lost its matching pre-commit return')
            selected = c.c_int32(ctx.Eax).value
            if selected != MORGAN_DESIGN or self.bank(MORGAN)[selected] is None:
                raise RuntimeError('Original design choice did not return the active Morgan design')
            self.selection_frame = ctx.Esp - 8, state, selected
            self.emit('project-select-return', **self.scope(), city=state, selected=selected)
            ctx.Dr2 = production.COMMIT_ENTRY
        elif ctx.Eip == production.COMMIT_ENTRY:
            caller, slot, project = struct.unpack('<Iii', self.read(ctx.Esp, 12))
            if (caller, slot, project, ctx.Esp + 4, state) != (production.COMMIT_RETURN, 3, selected, stack, before):
                raise RuntimeError('Original design commit differs from the paired project selection')
            self.emit('project-commit-entry', **self.scope(), city=state, selected=selected)
            ctx.Dr2 = production.COMMIT_RETURN
        elif ctx.Eip == production.COMMIT_RETURN:
            if (ctx.Esp, state['owner'], state['project_id']) != (stack, MORGAN, selected):
                raise RuntimeError('Original design commit missed its native city project readback')
            self.emit('project-commit-return', **self.scope(), city=state)
            self.selection_frame = None
            ctx.Dr2 = production.SELECTION_ENTRY
        else:
            raise RuntimeError('Original design choice saw an unexpected project edge')

    def birth(self, ctx):
        count = self.word(UNIT_COUNT)
        scope = self.scope()
        if ctx.Eip == allocation.CREATE:
            caller, design, owner, x, y = struct.unpack('<Iiiii', self.read(ctx.Esp, 20))
            if (scope['turn'], design, owner, caller) != (8, MORGAN_DESIGN, MORGAN, allocation.CREATE_RETURN):
                return
            state = self.base_state(3, require_current=True)
            if (state['owner'], state['project_id'], state['x'], state['y']) != (owner, design, x, y) or self.birth_frame or self.selection_frame:
                raise RuntimeError('Original design observer production escaped Morgan capital')
            self.birth_frame = (ctx.Esp + 4, scope, count, (x, y))
            self.emit('unit-create-entry', owner=owner, design=design, count=count, city=state,
                      prototype=self.bank(owner)[design], **scope)
            ctx.Dr1 = allocation.CREATE_RETURN
            return
        stack, saved, slot, xy = self.birth_frame
        if (ctx.Eip, ctx.Esp, scope, ctx.Eax, count) != (allocation.CREATE_RETURN, stack, saved, slot, slot + 1):
            raise RuntimeError('Original design observer allocation did not return the appended slot')
        raw = self.read(debug.UNIT_TABLE + debug.UNIT_STRIDE * slot, debug.UNIT_STRIDE)
        identity = struct.unpack_from('<h', raw, 10)[0]
        position = struct.unpack_from('<hh', raw)
        if (raw[14], identity, position) != (MORGAN, MORGAN_DESIGN, xy):
            raise RuntimeError('Original design observer allocation row escaped its verified owner and position')
        self.emit('unit-create-return', owner=MORGAN, design=identity, count=count, slot=slot,
                  tile=list(position), prototype=self.bank(MORGAN)[identity], **scope)
        self.birth_frame = None
        ctx.Dr1 = allocation.CREATE

    def observe_hit(self):
        ctx = self.context()
        hit = ctx.Dr6 & 15
        if hit == 1:
            self.design(ctx)
        elif hit == 2 and self.consider_frame:
            self.proposal(ctx)
        elif hit == 2:
            self.birth(ctx)
        elif hit == 4:
            self.select(ctx)
        else:
            raise RuntimeError('Original design observer saw unintended trap')
        ctx.EFlags |= debug.RESUME_FLAG
        ctx.Dr6 = 0
        ctx.flags = debug.CONTEXT_CONTROL_DEBUG
        debug.ensure(self.api.Wow64SetThreadContext(self.info.thread, c.byref(ctx)))

    def restore(self):
        if any((self.consider_frame, self.propose_frame, self.birth_frame, self.selection_frame)):
            raise RuntimeError('Original design observer stopped in a native frame')
        debug.Observer.restore(self)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('executable', 'events', 'arm', 'stop'):
        parser.add_argument(name,type=Path)
    args = parser.parse_args()
    exe = args.executable
    if (exe.stat().st_size != debug.EXECUTABLE_SIZE
            or hashlib.sha256(exe.read_bytes()).hexdigest() != debug.EXECUTABLE_SHA256):
        raise RuntimeError('Unsupported original design executable')
    with args.events.open('x', buffering=1, encoding='utf-8') as output:
        DesignObserver(output).run(exe, args.arm, args.stop)

if __name__ == '__main__':
    main()
