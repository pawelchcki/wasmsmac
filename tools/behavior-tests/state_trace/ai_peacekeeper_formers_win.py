"""Observe the original Peacekeeper's Formers choice, build, and first action."""

import argparse
import hashlib
from pathlib import Path
import struct
import sys

SOURCE = Path(__file__).resolve()
sys.path[:0] = [str(SOURCE.parent), str(SOURCE.parents[1])]
import ai_pirate_seaport_rover_win as existing

production, allocator, movement, debug = existing.production, existing.allocator, existing.movement, existing.debug
OWNER, CITY, TILE = 7, 6, (14, 60)
START, BUILD, DESIGN = 10, 14, 1
ARM_WATCHES = (production.PRODUCTION_ENTRY, production.SELECTION_ENTRY, debug.ENEMY_TURN, movement.ENEMY_VEHICLE)
KNOWN_TECH, TECH_OWNERS = 6, 0x009A6670


class FormersObserver(production.ProductionObserver):
    def __init__(self, output):
        super().__init__(output)
        self.production_stack = self.queue = self.birth = self.action = None
        self.born = None
        self.actions = 0

    def arm(self, request):
        raw = self.read(production.BASE_TABLE + CITY * production.BASE_STRIDE, 84)
        if ((request, self.word(debug.CURRENT_TURN), self.word(production.BASE_COUNT), self.word(movement.UNIT_COUNT))
                != (CITY, START, 7, 9) or self.read(production.HUMAN_MASK, 1) != b'\x02'
                or self.read(0x00400000, 2) != b'MZ' or struct.unpack_from('<hhB', raw) != (*TILE, OWNER)
                or (struct.unpack_from('<i', raw, 64)[0], struct.unpack_from('<i', raw, 80)[0]) != (14, 0)
                or self.owns_ecology()):
            raise RuntimeError('Original Peacekeeper production armed outside the frozen opening city and project')
        for target, returned in ((production.PRODUCTION_ENTRY, production.PRODUCTION_RETURN),
                                 (production.SELECTION_ENTRY, production.SELECTION_RETURN),
                                 (production.COMMIT_ENTRY, production.COMMIT_RETURN),
                                 (allocator.CREATE, allocator.CREATE_RETURN),
                                 (movement.ENEMY_VEHICLE, movement.ENEMY_VEHICLE_RETURN)):
            self.check_call(returned, target)
        compare = existing.COMPARE_BYTES
        debit = bytes.fromhex(existing.GUARD_BYTES[existing.DEBIT])
        if (self.read(existing.MINERAL_COMPARE, len(compare)) != compare or self.read(existing.DEBIT, len(debit)) != debit
                or self.read(production.SELECTION_RETURN, 2) != b'\x50\x57'):
            raise RuntimeError('Original Peacekeeper production changed its mineral or queue operands')
        for address, (_, prefixes, displacement) in movement.WRITES.items():
            code = prefixes + struct.pack('<I', debug.UNIT_TABLE + displacement)
            if self.read(address - len(code), len(code)) != code:
                raise RuntimeError('Original Peacekeeper unit coordinate writer lost its native table identity')
        hooks = (*ARM_WATCHES, 0, 0x55)
        debug.ensure(self.api.SuspendThread(self.info.thread) != 0xffffffff)
        try:
            self.previous_registers = self.registers(self.context())
            self.replace_registers(hooks)
            actual = self.registers(self.context())
            if (actual[:4], actual[5]) != (hooks[:4], hooks[5]):
                raise RuntimeError('Original Peacekeeper production failed hardware watch readback')
        finally:
            debug.ensure(self.api.ResumeThread(self.info.thread) != 0xffffffff)
        self.unit_position = True
        self.emit('ready')

    def owns_ecology(self):
        return bool(self.read(TECH_OWNERS + KNOWN_TECH, 1)[0] & (1 << OWNER))

    def state(self, *, current=False):
        base = self.base_state(CITY, require_current=current)
        if (base['owner'], (base['x'], base['y'])) != (OWNER, TILE):
            raise RuntimeError('Original Peacekeeper production lost U.N. Headquarters and its actual owner')
        return dict(base, city_slot=CITY, owns_centauri_ecology=self.owns_ecology(),
                    unit_count=self.word(movement.UNIT_COUNT), base_count=self.word(production.BASE_COUNT))

    def actor(self, slot):
        if not 0 <= slot < self.word(movement.UNIT_COUNT) <= 32:
            raise RuntimeError('Original Peacekeeper Formers slot outside the bounded inventory')
        raw = self.read(debug.UNIT_TABLE + slot * debug.UNIT_STRIDE, debug.UNIT_STRIDE)
        x, y, design = struct.unpack_from('<hh6xh', raw)
        if (raw[debug.UNIT_OWNER_OFFSET], design) != (OWNER, DESIGN):
            raise RuntimeError('Original Peacekeeper Formers owner or original design changed')
        return dict(slot=slot, x=x, y=y, design=design, owner=OWNER, order=raw[17], spent=raw[40], work=raw[37],
                    damage=raw[16], home=struct.unpack_from('<h', raw, 46)[0])

    def production_edge(self, ctx):
        if ctx.Eip == production.PRODUCTION_ENTRY:
            if self.word(production.CURRENT_BASE_ID) != CITY:
                return
            if self.word(ctx.Esp) != production.PRODUCTION_RETURN or self.production_stack is not None:
                raise RuntimeError('Original Peacekeeper production missed its paired entry')
            self.production_stack = ctx.Esp + 4
            self.emit('production-entry', **self.state(current=True))
            ctx.Dr0, ctx.Dr2, ctx.Dr3 = production.PRODUCTION_RETURN, existing.MINERAL_COMPARE, allocator.CREATE
        elif (ctx.Eip, ctx.Esp) == (production.PRODUCTION_RETURN, self.production_stack) and self.birth is None:
            self.emit('production-return', result=debug.c.c_int32(ctx.Eax).value, **self.state(current=True))
            self.production_stack = None
            ctx.Dr0, ctx.Dr2, ctx.Dr3 = production.PRODUCTION_ENTRY, debug.ENEMY_TURN, movement.ENEMY_VEHICLE
        else:
            raise RuntimeError('Original Peacekeeper production missed its paired return')

    def select(self, ctx):
        state = self.state()
        if ctx.Eip == production.SELECTION_ENTRY:
            caller, slot = struct.unpack('<Ii', self.read(ctx.Esp, 8))
            if (caller, slot) != (production.SELECTION_RETURN, CITY):
                return
            if self.queue is not None:
                raise RuntimeError('Original Peacekeeper selector overlapped a native queue change')
            self.queue = (ctx.Esp + 4, state['project_id'])
            self.emit('selection-entry', **state)
            ctx.Dr1 = production.SELECTION_RETURN
        elif ctx.Eip == production.SELECTION_RETURN and self.queue == (ctx.Esp, state['project_id']):
            chosen = debug.c.c_int32(ctx.Eax).value
            self.queue = (ctx.Esp - 8, chosen)
            self.emit('selection-return', selected=chosen, **state)
            ctx.Dr1 = production.COMMIT_ENTRY
        elif ctx.Eip == production.COMMIT_ENTRY:
            caller, slot, chosen = struct.unpack('<Iii', self.read(ctx.Esp, 12))
            if (caller, slot) != (production.COMMIT_RETURN, CITY) or self.queue != (ctx.Esp + 4, chosen):
                raise RuntimeError('Original Peacekeeper queue input did not use the actual selector result')
            self.emit('queue-entry', selected=chosen, **state)
            ctx.Dr1 = production.COMMIT_RETURN
        elif ctx.Eip == production.COMMIT_RETURN and self.queue == (ctx.Esp, state['project_id']):
            self.queue = None
            self.emit('queue-return', **state)
            ctx.Dr1 = production.SELECTION_ENTRY
        else:
            raise RuntimeError('Original Peacekeeper production missed its decision or native queue return')

    def minerals(self, ctx):
        if ctx.Ecx != self.word(production.CURRENT_BASE_POINTER) or not 0 < ctx.Edi < 2000:
            raise RuntimeError('Original Peacekeeper mineral comparison lost its actual owner or requirement')
        if ctx.Eip == existing.MINERAL_COMPARE:
            self.emit('mineral-compare', required=ctx.Edi, **self.state(current=True))
            ctx.Dr2 = existing.DEBIT
        elif ctx.Eip == existing.DEBIT:
            self.emit('mineral-debit', required=ctx.Edi, **self.state(current=True))
            ctx.Dr2 = existing.MINERAL_COMPARE
        else:
            raise RuntimeError('Original Peacekeeper production received an unknown mineral edge')

    def allocation(self, ctx):
        state = self.state(current=True)
        if ctx.Eip == allocator.CREATE:
            caller, design, owner, x, y = struct.unpack('<Iiiii', self.read(ctx.Esp, 20))
            if (caller, design, owner, (x, y)) != (allocator.CREATE_RETURN, state['project_id'], OWNER, TILE):
                return
            if self.born is not None or self.birth is not None or design != DESIGN:
                raise RuntimeError('Original Peacekeeper production allocated a different unit')
            self.birth = (ctx.Esp + 4, state['unit_count'])
            self.emit('allocation-entry', requested_design=design, requested_tile=[x, y], **state)
            ctx.Dr3 = allocator.CREATE_RETURN
        elif ctx.Eip == allocator.CREATE_RETURN:
            slot = debug.c.c_int32(ctx.Eax).value
            if self.birth != (ctx.Esp, slot) or state['unit_count'] != slot + 1:
                raise RuntimeError('Original Peacekeeper production did not append its original unit')
            actor = self.actor(slot)
            if (actor['x'], actor['y'], actor['home']) != (*TILE, CITY):
                raise RuntimeError('Original Peacekeeper Formers did not originate at the producing city')
            self.born, self.birth = slot, None
            self.emit('allocation-return', actor=actor, **state)
            ctx.Dr3 = allocator.CREATE
        else:
            raise RuntimeError('Original Peacekeeper production had an unpaired allocation')

    def unit_action(self, ctx):
        if ctx.Eip == movement.ENEMY_VEHICLE:
            caller, slot = struct.unpack('<Ii', self.read(ctx.Esp, 8))
            if self.born is None or slot != self.born:
                return
            if caller != movement.ENEMY_VEHICLE_RETURN or self.action is not None:
                raise RuntimeError('Original Peacekeeper Formers missed its own movement dispatch frame')
            self.action = ctx.Esp + 4
            self.emit('unit-action-entry', actor=self.actor(slot), **self.state())
            ctx.Dr3 = movement.ENEMY_VEHICLE_RETURN
            ctx.Dr2 = debug.UNIT_TABLE + slot * debug.UNIT_STRIDE
            ctx.Dr7 = 0x0D000055
        elif (ctx.Eip, ctx.Esp) == (movement.ENEMY_VEHICLE_RETURN, self.action):
            self.emit('unit-action-return', actor=self.actor(self.born), result=debug.c.c_int32(ctx.Eax).value, **self.state())
            self.action = None
            self.actions += 1
            ctx.Dr2, ctx.Dr3, ctx.Dr7 = debug.ENEMY_TURN, movement.ENEMY_VEHICLE, 0x55
        else:
            raise RuntimeError('Original Peacekeeper Formers had an unpaired action')

    def observe_hit(self):
        ctx = self.context()
        hit = ctx.Dr6 & 15
        turn, owner = self.word(debug.CURRENT_TURN), self.word(debug.ACTIVE_FACTION)
        if START <= turn <= BUILD and owner == OWNER:
            if hit == 1:
                self.production_edge(ctx)
            elif hit == 2:
                self.select(ctx)
            elif hit == 4 and self.production_stack is not None:
                self.minerals(ctx)
            elif hit == 4 and self.action is not None:
                writer = movement.WRITES.get(ctx.Eip)
                if writer is None or ctx.Esi != self.born * debug.UNIT_STRIDE:
                    raise RuntimeError('Original Peacekeeper Formers used an unknown coordinate store')
                self.emit('unit-coordinate-write', coordinate_phase=writer[0], actor=self.actor(self.born), **self.state())
            elif hit == 4 and ctx.Eip == debug.ENEMY_TURN and self.word(ctx.Esp + 4) == OWNER:
                self.emit('owner-dispatch', **self.state())
            elif hit == 8 and self.production_stack is not None:
                self.allocation(ctx)
            elif hit == 8:
                self.unit_action(ctx)
            else:
                raise RuntimeError('Unexpected original Peacekeeper production event')
        elif (turn, owner, hit, ctx.Eip) == (BUILD+1, 0, 4, debug.ENEMY_TURN):
            ctx.Dr7 = 0
        ctx.Dr6 = 0
        ctx.EFlags |= debug.RESUME_FLAG
        ctx.flags = debug.CONTEXT_CONTROL_DEBUG
        debug.ensure(self.api.Wow64SetThreadContext(self.info.thread, debug.c.byref(ctx)))

    def restore(self):
        if (self.born is None or not self.actions
                or any(frame is not None for frame in (self.production_stack, self.queue, self.birth, self.action))):
            raise RuntimeError('Original Peacekeeper Formers capture missed production or its first unit action')
        debug.Observer.restore(self)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ('executable', 'events', 'arm', 'stop'):
        parser.add_argument(field, type=Path)
    args = parser.parse_args()
    exe = args.executable
    if exe.stat().st_size != debug.EXECUTABLE_SIZE or hashlib.sha256(exe.read_bytes()).hexdigest() != debug.EXECUTABLE_SHA256:
        raise RuntimeError('Unsupported original executable fingerprint')
    with args.events.open('x', buffering=1, encoding='utf-8') as output:
        FormersObserver(output).run(exe, args.arm, args.stop)


if __name__ == '__main__':
    main()
