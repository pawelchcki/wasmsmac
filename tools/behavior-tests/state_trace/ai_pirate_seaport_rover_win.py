"""Observe original Port Svensgaard production and its Scout Rover's first actions."""

import argparse
import hashlib
from pathlib import Path
import struct
import sys

SOURCE = Path(__file__).resolve()
sys.path[:0] = [str(SOURCE.parent), str(SOURCE.parents[1])]
import ai_base_decisions_win as production
import ai_pirate_delivery_return_win as prefix
import ai_pirate_naval_win as allocator
from ai_spartan_colony_population_win import COMPARE_BYTES, MINERAL_COMPARE
from ai_spartan_completion_gate_win import DEBIT, GUARD_BYTES

transport, debug, movement = prefix.prior, prefix.turn, prefix.movement
OWNER, CITY, PORT, TURN, DESIGN = 7, 7, (37, 75), 6, 448
SPENT_WRITE_END = 0x005C1D40
SPENT_OFFSET = 40


class RoverObserver(prefix.ContinuationObserver):
    def __init__(self, output):
        super().__init__(output)
        self.stage = 'opening'
        self.frame = None
        self.allocation = None
        self.selection = None
        self.mineral_cost = None
        self.rover_slot = None
        self.rover_action = None
        self.actions = 0
        self.next_project = None
        self.initial_projects = []
        self.spent_watch = False

    def check_call(self, returned, target):
        instruction = self.read(returned - 5, 5)
        if instruction[0] != 0xe8 or returned + struct.unpack_from('<i', instruction, 1)[0] != target:
            raise RuntimeError('Original port Rover observed an unverified call target')

    def arm(self, request):
        for returned, target in ((production.PRODUCTION_RETURN, production.PRODUCTION_ENTRY),
                                 (allocator.CREATE_RETURN, allocator.CREATE),
                                 (production.SELECTION_RETURN, production.SELECTION_ENTRY),
                                 (production.COMMIT_RETURN, production.COMMIT_ENTRY)):
            self.check_call(returned, target)
        debit = bytes.fromhex(GUARD_BYTES[DEBIT])
        if (self.read(MINERAL_COMPARE, len(COMPARE_BYTES)) != COMPARE_BYTES
                or self.read(DEBIT, len(debit)) != debit or self.read(production.SELECTION_RETURN, 2) != b'\x50\x57'
                or self.read(SPENT_WRITE_END - 7, 7) != b'\x88\x04\x95' + struct.pack('<I', debug.UNIT_TABLE + SPENT_OFFSET)):
            raise RuntimeError('Original port Rover lost a pinned mineral, queue forwarding or movement store site')
        self.check_call(movement.ENEMY_VEHICLE_RETURN, movement.ENEMY_VEHICLE)
        base = self.read(production.BASE_TABLE + CITY * production.BASE_STRIDE, 84)
        ship = self.unit(6)
        if ((request, self.word(debug.CURRENT_TURN), self.word(production.BASE_COUNT), self.word(movement.UNIT_COUNT))
                != (8, 2, 8, 7) or self.read(production.HUMAN_MASK, 1) != b'\x02' or self.read(0x00400000, 2) != b'MZ'
                or struct.unpack_from('<hhB', base) != (*PORT, OWNER) or struct.unpack_from('<i', base, 80)[0] != 2
                or (ship.get('owner'), ship.get('prototype_id')) != (OWNER, 22)):
            raise RuntimeError('Original port Rover observer armed outside the newly founded Port Svensgaard')
        hooks = (debug.ENEMY_TURN, production.SELECTION_ENTRY, 0, 0, 0, 0x5)
        debug.ensure(self.api.SuspendThread(self.info.thread) != 0xFFFFFFFF)
        try:
            self.previous_registers = self.registers(self.context())
            self.replace_registers(hooks)
            current = self.registers(self.context())
            if current[:4] != hooks[:4] or current[5] != hooks[5]:
                raise RuntimeError('Original port Rover opening watches did not read back')
        finally:
            debug.ensure(self.api.ResumeThread(self.info.thread) != 0xFFFFFFFF)
        self.pending = None
        self.unit_position = True
        self.emit('ready')

    def common(self):
        return dict(turn=self.word(debug.CURRENT_TURN), active=self.word(debug.ACTIVE_FACTION),
                    unit_count=self.word(movement.UNIT_COUNT), base_count=self.word(production.BASE_COUNT))

    def city(self, *, current=False):
        address = production.BASE_TABLE + CITY * production.BASE_STRIDE
        if current and (self.word(production.CURRENT_BASE_ID), self.word(production.CURRENT_BASE_POINTER)) != (CITY, address):
            raise RuntimeError('Original port Rover production lost the active city identity')
        raw = self.read(address, 84)
        scoped_turn = 2 if self.stage == 'opening' else TURN
        identity = (self.word(debug.CURRENT_TURN), self.word(debug.ACTIVE_FACTION), *struct.unpack_from('<hhB', raw))
        if identity != (scoped_turn, OWNER, *PORT, OWNER):
            raise RuntimeError('Original port Rover production escaped the scoped original city or faction')
        return dict(city_slot=CITY, city_tile=list(PORT), population=raw[6],
                    minerals=struct.unpack_from('<i', raw, 64)[0], project_id=struct.unpack_from('<i', raw, 80)[0])

    def rover(self):
        actor = self.unit(self.rover_slot)
        if (actor.get('owner'), actor.get('prototype_id')) != (OWNER, DESIGN):
            raise RuntimeError('Original port Rover lost the observed native slot or design')
        raw = self.read(self.address(self.rover_slot), debug.UNIT_STRIDE)
        return dict(actor, spent=raw[40], home=struct.unpack_from('<h', raw, 46)[0],
                    order_words=[struct.unpack_from('<h', raw, i)[0] for i in (20, 28)])

    def hooks(self, ctx, values, flags=0x55):
        ctx.Dr0, ctx.Dr1, ctx.Dr2, ctx.Dr3 = values
        ctx.Dr7 = flags

    def production_start(self, ctx, common):
        if (common['active'], self.word(production.CURRENT_BASE_ID)) != (OWNER, CITY):
            return
        if self.word(ctx.Esp) != production.PRODUCTION_RETURN or self.frame is not None:
            raise RuntimeError('Original port Rover production missed its native caller')
        self.frame = ctx.Esp + 4
        self.emit('rover-production-entry', **common, **self.city(current=True))
        self.stage = 'production'
        self.hooks(ctx, (production.PRODUCTION_RETURN, MINERAL_COMPARE, allocator.CREATE, production.SELECTION_ENTRY))

    def minerals(self, ctx, common):
        city = self.city(current=True)
        if ctx.Ecx != self.word(production.CURRENT_BASE_POINTER) or not 0 < ctx.Edi < 2000:
            raise RuntimeError('Original port Rover mineral comparison lost its actual operands')
        if ctx.Eip == MINERAL_COMPARE:
            self.mineral_cost = ctx.Edi
            self.emit('rover-mineral-compare', **common, **city, required=ctx.Edi)
            ctx.Dr1 = DEBIT
        elif ctx.Eip == DEBIT and ctx.Edi == self.mineral_cost:
            self.emit('rover-mineral-debit', **common, **city, required=ctx.Edi)
            ctx.Dr1 = MINERAL_COMPARE
        else:
            raise RuntimeError('Original port Rover has an invalid mineral-debit edge')

    def allocate(self, ctx, common):
        city = self.city(current=True)
        count = common['unit_count']
        if ctx.Eip == allocator.CREATE:
            returned, design, owner, x, y = struct.unpack('<Iiiii', self.read(ctx.Esp, 20))
            if (returned, design, owner, x, y) != (allocator.CREATE_RETURN, city['project_id'], OWNER, *PORT):
                return
            if self.allocation is not None or self.rover_slot is not None:
                raise RuntimeError('Original port Rover duplicated the scoped allocation')
            self.allocation = (ctx.Esp + 4, count, design)
            self.emit('rover-allocation-entry', **common, **city, requested_design=design, requested_tile=[x, y])
            ctx.Dr2 = allocator.CREATE_RETURN
        elif self.allocation is not None:
            result = debug.c.c_int32(ctx.Eax).value
            if self.allocation != (ctx.Esp, result, DESIGN) or count != result + 1:
                raise RuntimeError('Original port Rover did not append the exact new unit')
            self.rover_slot = result
            self.allocation = None
            born = self.rover()
            if (born['x'], born['y'], born['home']) != (*PORT, CITY):
                raise RuntimeError('Original port Rover birth identity has invalid port or home')
            self.emit('rover-allocation-return', **common, **city, actor=born)
            ctx.Dr2 = allocator.CREATE
        else:
            raise RuntimeError('Original port Rover allocation returned without its paired entry')

    def project_edge(self, ctx, common, register):
        if ctx.Eip == production.SELECTION_ENTRY:
            caller, slot = struct.unpack('<Ii', self.read(ctx.Esp, 8))
            if (common['active'], slot, caller) != (OWNER, CITY, production.SELECTION_RETURN):
                return
            if self.selection is not None:
                raise RuntimeError('Original port Rover selector overlapped another queue call')
            city = self.city()
            self.selection = (ctx.Esp + 4, city['project_id'])
            self.emit('rover-selection-entry', **common, **city)
            setattr(ctx, register, production.SELECTION_RETURN)
        elif ctx.Eip == production.SELECTION_RETURN:
            city = self.city()
            if self.selection != (ctx.Esp, city['project_id']):
                raise RuntimeError('Original port Rover selector lost its queue or return stack')
            selected = debug.c.c_int32(ctx.Eax).value
            self.selection = (ctx.Esp - 8, selected)
            self.emit('rover-selection-return', **common, **city, selected=selected)
            setattr(ctx, register, production.COMMIT_ENTRY)
        elif ctx.Eip == production.COMMIT_ENTRY:
            caller, slot, selected = struct.unpack('<Iii', self.read(ctx.Esp, 12))
            if (caller, slot) != (production.COMMIT_RETURN, CITY) or self.selection != (ctx.Esp + 4, selected):
                raise RuntimeError('Original port Rover queue commit lost its forwarded selection')
            self.emit('rover-queue-entry', **common, **self.city(), selected=selected)
            setattr(ctx, register, production.COMMIT_RETURN)
        elif ctx.Eip == production.COMMIT_RETURN:
            city = self.city()
            if self.selection != (ctx.Esp, city['project_id']):
                raise RuntimeError('Original port Rover queue return lost its original selected project')
            if self.stage == 'opening':
                self.initial_projects.append(city['project_id'])
            else:
                self.next_project = city['project_id']
            self.selection = None
            self.emit('rover-queue-return', **common, **city)
            setattr(ctx, register, production.SELECTION_ENTRY)
        else:
            raise RuntimeError('Original port Rover selector hit an unexpected address')

    def action(self, ctx, common):
        if (common['turn'], common['active']) != (TURN, OWNER):
            raise RuntimeError('Original port Rover action escaped the scoped faction turn')
        if self.rover_action is None:
            if self.word(ctx.Esp) != movement.ENEMY_VEHICLE_RETURN or self.pending is not None:
                raise RuntimeError('Original port Rover action entered at an unexpected scope')
            self.rover_action = ctx.Esp + 4
            self.emit('rover-action-entry', **common, actor=self.rover())
            ctx.Dr1 = movement.ENEMY_VEHICLE_RETURN
            ctx.Dr2 = self.address(self.rover_slot)
        else:
            if (ctx.Eip, ctx.Esp) != (movement.ENEMY_VEHICLE_RETURN, self.rover_action):
                raise RuntimeError('Original port Rover action lost its native return')
            self.rover_action = None
            self.actions += 1
            self.emit('rover-action-return', **common, actor=self.rover(), result=debug.c.c_int32(ctx.Eax).value)
            ctx.Dr1 = movement.ENEMY_VEHICLE
            ctx.Dr2 = self.address(transport.SHIP)
            if self.actions == 17:
                self.spent_watch = True
                ctx.Dr2 = self.address(self.rover_slot) + SPENT_OFFSET
                ctx.Dr7 = (transport.WATCHES & ~(0xf << 24)) | (1 << 24)

    def update(self, ctx):
        ctx.EFlags |= debug.RESUME_FLAG
        ctx.Dr6 = 0
        ctx.flags = debug.CONTEXT_CONTROL_DEBUG
        debug.ensure(self.api.Wow64SetThreadContext(self.info.thread, debug.c.byref(ctx)))

    def see_production(self, ctx, hit, common):
        if hit == 1:
            if (ctx.Eip, ctx.Esp) != (production.PRODUCTION_RETURN, self.frame) or self.allocation or self.selection:
                raise RuntimeError('Original port Rover production lost its exact return or ended inside a paired call')
            self.emit('rover-production-return', **common, **self.city(current=True), result=debug.c.c_int32(ctx.Eax).value)
            self.frame = None
            self.stage = 'before-dispatch'
            self.hooks(ctx, (debug.ENEMY_TURN, 0, production.SELECTION_ENTRY, 0), 0x11)
        elif hit == 2:
            self.minerals(ctx, common)
        elif hit == 4:
            self.allocate(ctx, common)
        elif hit == 8:
            self.project_edge(ctx, common, 'Dr3')

    def see_opening(self, ctx, hit, common):
        if hit == 2 and common['turn'] == 2:
            self.project_edge(ctx, common, 'Dr1')
            return
        if (hit, ctx.Eip, common['turn'], common['active']) != (1, debug.ENEMY_TURN, 4, 2):
            return
        scout, ship = self.pair()
        if (self.selection is not None or (common['unit_count'], common['base_count']) != (9, 8)
                or (scout['tile'], scout['order'], scout['order_words']) != ([1, 75], 1, [8, 72])
                or (ship['tile'], ship['order'], ship['order_words']) != ([1, 75], 24, [2, 76])):
            raise RuntimeError('Original port Rover did not reach the verified offshore delivery handoff')
        self.stage = 'prefix'
        self.emit('enemy-turn', faction=2, **common)
        self.hooks(ctx, (debug.ENEMY_TURN, movement.ENEMY_VEHICLE, self.address(transport.SHIP),
                         self.address(transport.SCOUT) + transport.FIRST_ORDER_WORD), transport.WATCHES)

    def observe_hit(self):
        ctx = self.context()
        hit = ctx.Dr6 & 15
        common = self.common()
        if self.stage == 'opening':
            self.see_opening(ctx, hit, common)
        elif self.stage == 'prefix':
            super().observe_hit()
            if (hit, ctx.Eip, common['turn'], common['active']) != (1, debug.ENEMY_TURN, TURN, 6):
                return
            self.stage = 'await-port'
            ctx = self.context()
            self.hooks(ctx, (debug.ENEMY_TURN, production.PRODUCTION_ENTRY, 0, 0), 0x5)
        elif self.stage == 'await-port':
            if hit != 2:
                raise RuntimeError('Original port Rover failed to see its production before dispatch')
            self.production_start(ctx, common)
        elif self.stage == 'production':
            self.see_production(ctx, hit, common)
        elif self.stage == 'before-dispatch':
            if hit == 4:
                self.project_edge(ctx, common, 'Dr2')
            elif (hit, ctx.Eip, common['active'], self.word(ctx.Esp + 4)) == (1, debug.ENEMY_TURN, OWNER, OWNER):
                if self.selection is not None:
                    raise RuntimeError('Original port Rover dispatched inside a queue selection')
                self.emit('enemy-turn', faction=OWNER, **common)
                self.stage = 'dispatch'
                self.hooks(ctx, (debug.ENEMY_TURN, movement.ENEMY_VEHICLE, self.address(transport.SHIP),
                                 self.address(transport.SCOUT) + transport.FIRST_ORDER_WORD), transport.WATCHES)
            else:
                raise RuntimeError('Original port Rover missed the Pirates dispatch edge')
        elif hit == 2 and (self.rover_action is not None or (ctx.Eip == movement.ENEMY_VEHICLE
                                                            and self.word(ctx.Esp + 4) == self.rover_slot)):
            self.action(ctx, common)
        elif hit == 4 and self.spent_watch:
            actor = self.rover()
            if ((ctx.Eip, ctx.Edx * 4, ctx.Eax & 0xff) != (SPENT_WRITE_END, self.rover_slot * debug.UNIT_STRIDE, actor['spent'])
                    or (common['turn'], common['active']) != (TURN, OWNER) or self.rover_action is not None):
                raise RuntimeError('Original port Rover spent-byte write lost its identity or original writer')
            self.emit('rover-dispatch-spent-write', **common, actor=actor)
            self.spent_watch = False
            ctx.Dr2 = self.address(transport.SHIP)
            ctx.Dr7 = transport.WATCHES
        elif hit & 4 and self.rover_action is not None:
            self.emit('rover-position-write', **common, actor=self.rover())
            if hit & 8:
                self.emit('scout-order-word-write', active_vehicle=None, actors=self.pair(), **common)
        else:
            return super().observe_hit()
        self.update(ctx)

    def restore(self):
        if (self.initial_projects != [DESIGN] or self.rover_slot is None or self.actions != 17 or self.spent_watch
                or self.next_project is None
                or any(frame is not None for frame in (self.frame, self.allocation, self.selection, self.rover_action, self.pending))):
            raise RuntimeError('Original port Rover capture missed birth, subsequent queue selection or complete Rover action')
        super().restore()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('executable', 'events', 'arm', 'stop'):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    exe = args.executable
    if exe.stat().st_size != debug.EXECUTABLE_SIZE or hashlib.sha256(exe.read_bytes()).hexdigest() != debug.EXECUTABLE_SHA256:
        raise RuntimeError('Unsupported original port Rover executable')
    with args.events.open('x', buffering=1, encoding='utf-8') as output:
        RoverObserver(output).run(exe, args.arm, args.stop)


if __name__ == '__main__':
    main()
