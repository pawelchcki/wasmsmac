"""Observe original Drone Mound project writes and the matching vehicle paths."""

import argparse
import hashlib
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

import ai_base_decisions_win as production
import ai_pirate_naval_win as allocation
import ai_rival_attack_win as combat

debug = production.debug
CITY, DESIGN, OWNER, START = 26, 140, 2, 526
TILE = [23, 5]
BASE = production.BASE_TABLE + production.BASE_STRIDE * CITY
PROJECT = BASE + 80
EXEC_AND_PROJECT = 0x000D0055
PROJECT_STORE_END = 0x004E5A95


class SwitchObserver(production.ProductionObserver):
    def __init__(self, output):
        super().__init__(output)
        self.production_call = None
        self.decision = None
        self.allocate_call = None
        self.remove_call = None

    def city(self):
        row = self.read(BASE, 84)
        x, y, owner = struct.unpack_from('<hhB', row)
        if CITY >= self.word(production.BASE_COUNT) or (owner, [x, y]) != (OWNER, TILE):
            raise RuntimeError('Original late Hive city lost its native identity')
        return {'slot': CITY, 'owner': owner, 'tile': [x, y], 'minerals': struct.unpack_from('<i', row, 64)[0],
                'project': struct.unpack_from('<i', row, 80)[0]}

    def unit(self, slot):
        if not 0 <= slot < self.word(combat.UNIT_COUNT):
            return None
        raw = self.read(debug.UNIT_TABLE + slot * debug.UNIT_STRIDE, debug.UNIT_STRIDE)
        return {'slot': slot, 'owner': raw[debug.UNIT_OWNER_OFFSET], 'tile': list(struct.unpack_from('<hh', raw)),
                'design': struct.unpack_from('<h', raw, 10)[0], 'damage': raw[16],
                'home': struct.unpack_from('<h', raw, 46)[0]}

    def arm(self, slot):
        if (slot != CITY or self.word(debug.CURRENT_TURN) != START or self.read(0x00400000, 2) != b'MZ' or
                self.read(production.HUMAN_MASK, 1) != b'\x02'):
            raise RuntimeError('Original Hive redirection observer is outside the declared year or city')
        state = self.city()
        self.previous_project = state['project']
        writer = b'\x89\x82' + struct.pack('<I', production.BASE_TABLE + 80)
        if self.read(PROJECT_STORE_END - len(writer), len(writer)) != writer:
            raise RuntimeError('Original city project writer does not match the watched dword')
        self.check_call(production.PRODUCTION_RETURN, production.PRODUCTION_ENTRY)
        self.check_call(allocation.CREATE_RETURN, allocation.CREATE)
        hooks = (PROJECT, production.PRODUCTION_ENTRY, allocation.CREATE, combat.VEH_KILL, 0, EXEC_AND_PROJECT)
        debug.ensure(self.api.SuspendThread(self.info.thread) != 0xffffffff)
        try:
            self.previous_registers = self.registers(self.context())
            self.replace_registers(hooks)
            actual = self.registers(self.context())
            if (actual[:4], actual[5]) != (hooks[:4], EXEC_AND_PROJECT):
                raise RuntimeError('Original Hive redirection watches failed their readback')
        finally:
            debug.ensure(self.api.ResumeThread(self.info.thread) != 0xffffffff)
        self.unit_position = True
        self.emit('ready')

    def creation(self, ctx, common):
        if self.allocate_call is None:
            caller, design, owner, x, y = struct.unpack('<I4i', self.read(ctx.Esp, 20))
            if (owner, design) != (OWNER, DESIGN):
                return
            self.check_call(caller, allocation.CREATE)
            self.allocate_call = (caller, ctx.Esp + 4)
            self.emit('design-allocation-entry', owner=owner, design=design, tile=[x, y], **common)
            ctx.Dr2 = caller
        else:
            if (ctx.Eip, ctx.Esp) != self.allocate_call:
                raise RuntimeError('Original Hive d140 allocation did not return on its watched stack')
            slot = debug.c.c_int32(ctx.Eax).value
            unit = self.unit(slot)
            if unit is not None and (unit['owner'], unit['design']) != (OWNER, DESIGN):
                raise RuntimeError('Original Hive d140 allocation returned a different actor')
            self.emit('design-allocation-return', result=slot, actor=unit, **common)
            self.allocate_call = None
            ctx.Dr2 = allocation.CREATE

    def removal(self, ctx, common):
        if self.remove_call is None:
            caller, slot = struct.unpack('<Ii', self.read(ctx.Esp, 8))
            actor = self.unit(slot)
            if actor is None or (actor['owner'], actor['design']) != (OWNER, DESIGN):
                return
            self.check_call(caller, combat.VEH_KILL)
            self.emit('design-removal-entry', actor=actor, **common)
            self.remove_call = (caller, ctx.Esp + 4, common['unit_count'])
            ctx.Dr3 = caller
        else:
            if (ctx.Eip, ctx.Esp, common['unit_count'] + 1) != self.remove_call:
                raise RuntimeError('Original Hive d140 removal did not return with a native count change')
            self.emit('design-removal-return', **common)
            self.remove_call = None
            ctx.Dr3 = combat.VEH_KILL

    def production_edge(self, ctx, common):
        if self.production_call is None:
            if self.word(production.CURRENT_BASE_ID) != CITY:
                return
            if (self.word(ctx.Esp), self.word(production.CURRENT_BASE_POINTER), common['active']) != (
                    production.PRODUCTION_RETURN, BASE, OWNER):
                raise RuntimeError('Original Drone Mound production does not match the verified caller')
            self.production_call = ctx.Esp + 4
            self.emit('city-production-entry', city=self.city(), **common)
            ctx.Dr1 = production.PRODUCTION_RETURN
        else:
            if (ctx.Eip, ctx.Esp, self.word(production.CURRENT_BASE_ID), common['active']) != (
                    production.PRODUCTION_RETURN, self.production_call, CITY, OWNER):
                raise RuntimeError('Original Drone Mound production did not return on the watched stack')
            self.emit('city-production-return', city=self.city(), result=debug.c.c_int32(ctx.Eax).value, **common)
            self.production_call = None
            ctx.Dr1 = production.PRODUCTION_ENTRY

    def observe_hit(self):
        ctx = self.context()
        hit = ctx.Dr6 & 15
        common = {'turn': self.word(debug.CURRENT_TURN), 'active': self.word(debug.ACTIVE_FACTION),
                  'unit_count': self.word(combat.UNIT_COUNT), 'inside_city_production': self.production_call is not None}
        if hit == 1 and ctx.Dr0 == PROJECT:
            state = self.city()
            if (ctx.Eip, ctx.Edx, debug.c.c_int32(ctx.Eax).value, debug.c.c_int32(ctx.Ebx).value) != (
                    PROJECT_STORE_END, CITY * production.BASE_STRIDE, state['project'], self.previous_project):
                raise RuntimeError('Original city write source operands differ from the watched project')
            self.emit('city-project-write', city=state, previous_project=self.previous_project, instruction=ctx.Eip,
                      source='indexed-city-project-store', **common)
            self.previous_project = state['project']
        elif hit == 2:
            self.production_edge(ctx, common)
        elif hit == 4:
            self.creation(ctx, common)
        elif hit == 8:
            self.removal(ctx, common)
        else:
            raise RuntimeError('Original Hive redirection has an unrecognized watchpoint event')
        ctx.EFlags |= debug.RESUME_FLAG
        ctx.Dr6 = 0
        ctx.flags = debug.CONTEXT_CONTROL_DEBUG
        debug.ensure(self.api.Wow64SetThreadContext(self.info.thread, debug.c.byref(ctx)))

    def restore(self):
        if self.allocate_call is not None or self.remove_call is not None:
            raise RuntimeError('Original Hive d140 ended inside an unpaired vehicle event')
        super().restore()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('executable', 'events', 'arm', 'stop'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    exe = args.executable
    if exe.stat().st_size != debug.EXECUTABLE_SIZE or hashlib.sha256(exe.read_bytes()).hexdigest() != debug.EXECUTABLE_SHA256:
        raise RuntimeError('Unsupported original Hive redirection executable fingerprint')
    with args.events.open('x', buffering=1, encoding='utf-8') as output:
        SwitchObserver(output).run(exe, args.arm, args.stop)


if __name__ == '__main__':
    main()
