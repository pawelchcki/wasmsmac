"""Observe the original Hive capital and its newly founded city's first defender builds."""

import argparse
import hashlib
from pathlib import Path
import struct
import sys

SOURCE = Path(__file__).resolve()
sys.path[:0] = [str(SOURCE.parent), str(SOURCE.parents[1])]
import ai_peacekeeper_formers_win as existing
import ai_pirate_seaport_rover_win as production_costs

production, allocator, movement, debug = existing.production, existing.allocator, existing.movement, existing.debug
OWNER, CAPITAL, NEW_CITY = 2, 1, 7
CITIES = {CAPITAL: (4, 68), NEW_CITY: (8, 68)}
START, END, SCOUT = 4, 5, 2


class TwoCitiesObserver(existing.FormersObserver):
    def __init__(self, output):
        super().__init__(output)
        self.births = {}
        self.actions_seen = set()

    def arm(self, request):
        capital = production.BASE_TABLE + CAPITAL * production.BASE_STRIDE
        city = production.BASE_TABLE + NEW_CITY * production.BASE_STRIDE
        if ((request, self.word(debug.CURRENT_TURN), self.word(production.BASE_COUNT), self.word(movement.UNIT_COUNT))
                != (NEW_CITY, START, 8, 7) or self.read(0x00400000, 2) != b'MZ'
                or self.read(production.HUMAN_MASK, 1) != b'\x02'
                or struct.unpack('<hhB', self.read(capital, 5)) != (*CITIES[CAPITAL], OWNER)
                or struct.unpack('<hhB', self.read(city, 5)) != (*CITIES[NEW_CITY], OWNER)
                or (self.word(city + 64), self.word(city + 80)) != (10, SCOUT)):
            raise RuntimeError('Original Hive production armed outside the accepted two-city founding result')
        for target, returned in ((production.PRODUCTION_ENTRY, production.PRODUCTION_RETURN),
                                 (production.SELECTION_ENTRY, production.SELECTION_RETURN),
                                 (production.COMMIT_ENTRY, production.COMMIT_RETURN),
                                 (allocator.CREATE, allocator.CREATE_RETURN),
                                 (movement.ENEMY_VEHICLE, movement.ENEMY_VEHICLE_RETURN)):
            self.check_call(returned, target)
        compare = production_costs.COMPARE_BYTES
        debit = bytes.fromhex(production_costs.GUARD_BYTES[production_costs.DEBIT])
        if (self.read(production_costs.MINERAL_COMPARE, len(compare)) != compare
                or self.read(production_costs.DEBIT, len(debit)) != debit
                or self.read(production.SELECTION_RETURN, 2) != b'\x50\x57'):
            raise RuntimeError('Original Hive production changed its verified mineral or queue sites')
        for address, (_, prefixes, displacement) in movement.WRITES.items():
            code = prefixes + struct.pack('<I', debug.UNIT_TABLE + displacement)
            if self.read(address - len(code), len(code)) != code:
                raise RuntimeError('Original Hive Scout coordinate writer no longer targets the original actor table')
        hooks = (*existing.ARM_WATCHES, 0, 0x55)
        debug.ensure(self.api.SuspendThread(self.info.thread) != 0xffffffff)
        try:
            self.previous_registers = self.registers(self.context())
            self.replace_registers(hooks)
            actual = self.registers(self.context())
            if (actual[:4], actual[5]) != (hooks[:4], hooks[5]):
                raise RuntimeError('Original Hive production failed hardware watch readback')
        finally:
            debug.ensure(self.api.ResumeThread(self.info.thread) != 0xffffffff)
        self.unit_position = True
        self.emit('ready')

    def state(self, slot=None, *, current=False):
        if current:
            live = self.word(production.CURRENT_BASE_ID)
            slot = live if slot is None else slot
        base = self.base_state(slot, require_current=current)
        if slot not in CITIES or (base['owner'], (base['x'], base['y'])) != (OWNER, CITIES[slot]):
            raise RuntimeError('Original Hive production escaped a verified owner or base location')
        address = production.BASE_TABLE + slot * production.BASE_STRIDE
        return dict(base, city_slot=slot, population=self.read(address+6, 1)[0],
                    nutrients=self.word(address+60), unit_count=self.word(movement.UNIT_COUNT),
                    base_count=self.word(production.BASE_COUNT))

    def actor(self, slot):
        if not 0 <= slot < self.word(movement.UNIT_COUNT) <= 32:
            raise RuntimeError('Original Hive Scout slot outside the bounded inventory')
        raw = self.read(debug.UNIT_TABLE + slot * debug.UNIT_STRIDE, debug.UNIT_STRIDE)
        x, y, design = struct.unpack_from('<hh6xh', raw)
        home, = struct.unpack_from('<h', raw, 46)
        if (raw[debug.UNIT_OWNER_OFFSET], design, home) != (OWNER, SCOUT, self.births[slot]):
            raise RuntimeError('Original Hive Scout changed its owner, design or original home')
        return dict(slot=slot, x=x, y=y, design=design, owner=OWNER, order=raw[17], spent=raw[40], damage=raw[16], home=home)

    def production_edge(self, ctx):
        if ctx.Eip == production.PRODUCTION_ENTRY:
            city = self.word(production.CURRENT_BASE_ID)
            if city not in CITIES or self.word(ctx.Esp) != production.PRODUCTION_RETURN or self.production_stack is not None:
                raise RuntimeError('Original Hive production missed a paired city entry')
            self.production_stack = (city, ctx.Esp + 4)
            self.emit('production-entry', **self.state(city, current=True))
            ctx.Dr0, ctx.Dr2, ctx.Dr3 = production.PRODUCTION_RETURN, production_costs.MINERAL_COMPARE, allocator.CREATE
        elif (ctx.Eip == production.PRODUCTION_RETURN and self.production_stack is not None and self.birth is None):
            city, stack = self.production_stack
            if ctx.Esp != stack:
                raise RuntimeError('Original Hive production missed its captured return stack')
            self.emit('production-return', result=debug.c.c_int32(ctx.Eax).value, **self.state(city, current=True))
            self.production_stack = None
            ctx.Dr0, ctx.Dr2, ctx.Dr3 = production.PRODUCTION_ENTRY, debug.ENEMY_TURN, movement.ENEMY_VEHICLE
        else:
            raise RuntimeError('Original Hive production missed a paired return')

    def select(self, ctx):
        if ctx.Eip == production.SELECTION_ENTRY:
            caller, slot = struct.unpack('<Ii', self.read(ctx.Esp, 8))
            if caller != production.SELECTION_RETURN:
                return
            state = self.state(slot)
            if self.queue is not None:
                raise RuntimeError('Original Hive selector overlapped a verified queue call')
            self.queue = (slot, ctx.Esp + 4, state['project_id'])
            self.emit('selection-entry', **state)
            ctx.Dr1 = production.SELECTION_RETURN
            return
        slot, stack, project = self.queue
        state = self.state(slot)
        if ctx.Eip == production.SELECTION_RETURN and (ctx.Esp, state['project_id']) == (stack, project):
            chosen = debug.c.c_int32(ctx.Eax).value
            self.queue = (slot, ctx.Esp - 8, chosen)
            self.emit('selection-return', selected=chosen, **state)
            ctx.Dr1 = production.COMMIT_ENTRY
        elif ctx.Eip == production.COMMIT_ENTRY:
            caller, argument, chosen = struct.unpack('<Iii', self.read(ctx.Esp, 12))
            if (caller, argument, ctx.Esp + 4, chosen) != (production.COMMIT_RETURN, slot, stack, project):
                raise RuntimeError('Original Hive queue changed its actual city or forwarded decision')
            self.emit('queue-entry', selected=chosen, **state)
            ctx.Dr1 = production.COMMIT_RETURN
        elif ctx.Eip == production.COMMIT_RETURN and (ctx.Esp, state['project_id']) == (stack, project):
            self.queue = None
            self.emit('queue-return', **state)
            ctx.Dr1 = production.SELECTION_ENTRY
        else:
            raise RuntimeError('Original Hive decision missed its paired selector or queue return')

    def allocation(self, ctx):
        city = self.production_stack[0]
        state = self.state(city, current=True)
        if ctx.Eip == allocator.CREATE:
            caller, design, owner, x, y = struct.unpack('<Iiiii', self.read(ctx.Esp, 20))
            if caller != allocator.CREATE_RETURN:
                return
            if (design, owner, (x, y), state['project_id']) != (SCOUT, OWNER, CITIES[city], SCOUT) or city in self.births.values():
                raise RuntimeError('Original Hive Scout allocation lost its producing city or design')
            self.birth = (ctx.Esp + 4, state['unit_count'], city)
            self.emit('allocation-entry', requested_tile=[x, y], requested_design=design, **state)
            ctx.Dr3 = allocator.CREATE_RETURN
        elif ctx.Eip == allocator.CREATE_RETURN:
            slot = debug.c.c_int32(ctx.Eax).value
            if self.birth != (ctx.Esp, slot, city) or state['unit_count'] != slot + 1:
                raise RuntimeError('Original Hive Scout allocation failed to append its actual native unit')
            self.birth, self.births[slot] = None, city
            actor = self.actor(slot)
            if (actor['x'], actor['y']) != CITIES[city]:
                raise RuntimeError('Original Hive Scout allocation changed its birth tile')
            self.emit('allocation-return', actor=actor, **state)
            ctx.Dr3 = allocator.CREATE
        else:
            raise RuntimeError('Original Hive Scout allocation returned without a paired original call')

    def unit_action(self, ctx):
        if ctx.Eip == movement.ENEMY_VEHICLE:
            caller, slot = struct.unpack('<Ii', self.read(ctx.Esp, 8))
            if slot not in self.births:
                return
            if caller != movement.ENEMY_VEHICLE_RETURN or self.action is not None:
                raise RuntimeError('Original Hive Scout did not enter its verified owner dispatch')
            self.action = (slot, ctx.Esp + 4)
            self.emit('unit-action-entry', actor=self.actor(slot), **self.state(self.births[slot]))
            ctx.Dr3 = movement.ENEMY_VEHICLE_RETURN
            ctx.Dr2 = debug.UNIT_TABLE + slot * debug.UNIT_STRIDE
            ctx.Dr7 = 0x0D000055
        else:
            slot, stack = self.action
            if (ctx.Eip, ctx.Esp) != (movement.ENEMY_VEHICLE_RETURN, stack):
                raise RuntimeError('Original Hive Scout did not return to its saved action frame')
            self.emit('unit-action-return', actor=self.actor(slot), result=debug.c.c_int32(ctx.Eax).value,
                      **self.state(self.births[slot]))
            self.action = None
            self.actions_seen.add(slot)
            ctx.Dr2, ctx.Dr3, ctx.Dr7 = debug.ENEMY_TURN, movement.ENEMY_VEHICLE, 0x55

    def observe_hit(self):
        ctx = self.context()
        hit = ctx.Dr6 & 15
        turn, owner = self.word(debug.CURRENT_TURN), self.word(debug.ACTIVE_FACTION)
        if START <= turn <= END and owner == OWNER:
            if hit == 1:
                self.production_edge(ctx)
            elif hit == 2:
                self.select(ctx)
            elif hit == 4 and self.production_stack is not None:
                self.minerals(ctx)
            elif hit == 4 and self.action is not None:
                slot, _ = self.action
                writer = movement.WRITES.get(ctx.Eip)
                if writer is None or ctx.Esi != slot * debug.UNIT_STRIDE:
                    raise RuntimeError('Original Hive Scout received an unverified coordinate write')
                self.emit('unit-coordinate-write', coordinate_phase=writer[0], actor=self.actor(slot),
                          **self.state(self.births[slot]))
            elif hit == 4 and ctx.Eip == debug.ENEMY_TURN and self.word(ctx.Esp+4) == OWNER:
                self.emit('owner-dispatch', turn=turn, owner=owner, cities=[self.state(slot) for slot in CITIES])
            elif hit == 8 and self.production_stack is not None:
                self.allocation(ctx)
            elif hit == 8:
                self.unit_action(ctx)
            else:
                raise RuntimeError('Unexpected original Hive production event')
        elif (turn, owner, hit, ctx.Eip) == (END+1, 0, 4, debug.ENEMY_TURN):
            ctx.Dr7 = 0
        ctx.Dr6 = 0
        ctx.EFlags |= debug.RESUME_FLAG
        ctx.flags = debug.CONTEXT_CONTROL_DEBUG
        debug.ensure(self.api.Wow64SetThreadContext(self.info.thread, debug.c.byref(ctx)))

    def restore(self):
        if ({*self.births.values()} != {*CITIES} or self.actions_seen != set(self.births)
                or any(frame is not None for frame in (self.production_stack, self.queue, self.birth, self.action))):
            raise RuntimeError('Original Hive production capture missed one city birth, first action or call return')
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
        TwoCitiesObserver(output).run(exe, args.arm, args.stop)


if __name__ == '__main__':
    main()
