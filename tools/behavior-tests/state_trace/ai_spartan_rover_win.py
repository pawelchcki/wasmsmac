"""Read original Spartan Rover project choices, allocation and AI movement."""

import argparse
import ctypes as c
import hashlib
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ai_base_decisions_win as production
import ai_original_unit_design_win as designs
import ai_pirate_naval_win as allocation
import ai_rival_movement_win as movement


debug = production.debug
SPARTANS, BASE, DESIGN, ORIGINAL_SLOT = 5, 4, 320, 4
CAPITAL = (32, 20)
SELECTION_TURN = 2
RECON_DESIGN_TURN = 10
PRODUCTION_FROM = 12
PRODUCTION_WATCHES = 0x55
ACTION_WATCHES = 0x05
POSITION_WATCHES = 0xD0000045


class RoverObserver(designs.DesignObserver):
    def __init__(self, output):
        super().__init__(output)
        self.production_call = self.decision = self.birth_call = self.action = self.new_slot = None
        self.watch_production = False

    def actor(self, slot):
        count = self.word(movement.UNIT_COUNT)
        if not 0 <= slot < count <= 2048:
            raise RuntimeError('Original Spartan Rover is outside its allocated unit table')
        address = debug.UNIT_TABLE + debug.UNIT_STRIDE * slot
        raw = self.read(address, debug.UNIT_STRIDE)
        owner = raw[debug.UNIT_OWNER_OFFSET]
        design, = struct.unpack_from('<h', raw, 10)
        if (owner, design) != (SPARTANS, DESIGN):
            raise RuntimeError('Original Spartan Rover slot lost its matching original owner or design')
        return {'slot': slot, 'owner': owner, 'design': design, 'tile': list(struct.unpack_from('<hh', raw)),
                'order': raw[17], 'spent': raw[40], 'damage': raw[16],
                'home': struct.unpack_from('<h', raw, 46)[0]}

    def faction_phase(self):
        return self.word(debug.CURRENT_TURN), self.word(debug.ACTIVE_FACTION)

    def arm(self, request):
        if (request, self.word(debug.CURRENT_TURN), self.word(production.BASE_COUNT)) != (0, 0, 0):
            raise RuntimeError('Original Spartan Rover observer missed pre-world creation')
        calls = ((production.PRODUCTION_RETURN, production.PRODUCTION_ENTRY),
                 (production.SELECTION_RETURN, production.SELECTION_ENTRY),
                 (production.COMMIT_RETURN, production.COMMIT_ENTRY),
                 (allocation.CREATE_RETURN, allocation.CREATE),
                 (movement.ENEMY_VEHICLE_RETURN, movement.ENEMY_VEHICLE),
                 (designs.TECH_AWARD_DESIGN_RETURN, designs.CONSIDER))
        for returned, entry in calls:
            self.check_call(returned, entry)
        for after, (_, opcode, offset) in movement.WRITES.items():
            instruction = opcode + struct.pack('<I', debug.UNIT_TABLE + offset)
            if self.read(after - len(instruction), len(instruction)) != instruction:
                raise RuntimeError('Original Spartan Rover position guard missed its native table')
        hooks = (designs.CONSIDER, allocation.CREATE, production.SELECTION_ENTRY,
                 production.SELECTION_RETURN, 0, PRODUCTION_WATCHES)
        debug.ensure(self.api.SuspendThread(self.info.thread) != 0xFFFFFFFF)
        try:
            self.previous_registers = self.registers(self.context())
            self.replace_registers(hooks)
            actual = self.registers(self.context())
            if actual[:4] != hooks[:4] or actual[5] != hooks[5]:
                raise RuntimeError('Original Spartan Rover lost its debug register readback')
        finally:
            debug.ensure(self.api.ResumeThread(self.info.thread) != 0xFFFFFFFF)
        self.unit_position = True
        self.emit('ready')

    def design_edge(self, ctx, turn, active):
        if ctx.Eip == designs.CONSIDER:
            if self.word(ctx.Esp + 4) != SPARTANS or (turn, active) not in ((0, 0), (RECON_DESIGN_TURN, SPARTANS)):
                return
        self.design(ctx)
        if turn == RECON_DESIGN_TURN and self.consider_frame is None:
            # The verified award has returned, freeing the register for capital upkeep.
            self.watch_production = True
            ctx.Dr0 = production.PRODUCTION_ENTRY

    def production_edge(self, ctx, turn, active):
        if ctx.Eip == production.PRODUCTION_ENTRY:
            if (turn < PRODUCTION_FROM or active != SPARTANS
                    or self.word(production.CURRENT_BASE_ID) != BASE or self.new_slot is not None):
                return
            city = self.base_state(BASE, require_current=True)
            if city['project_id'] != DESIGN or (city['x'], city['y']) != CAPITAL:
                raise RuntimeError('Original Spartan production missed its Rover project or capital')
            self.production_entry(ctx)
            ctx.Dr0 = production.PRODUCTION_RETURN
        elif ctx.Eip == production.PRODUCTION_RETURN:
            self.production_return(ctx)
            ctx.Dr0 = production.PRODUCTION_ENTRY
        else:
            raise RuntimeError('Original Spartan production escaped a paired hardware edge')

    def allocation_edge(self, ctx, turn, active):
        count = self.word(movement.UNIT_COUNT)
        if ctx.Eip == allocation.CREATE:
            caller, design, owner, x, y = struct.unpack('<Iiiii', self.read(ctx.Esp, 20))
            if (design, owner, caller) != (DESIGN, SPARTANS, allocation.CREATE_RETURN):
                return
            if active != SPARTANS or turn < PRODUCTION_FROM or self.birth_call or not self.production_call:
                raise RuntimeError('Original Spartan Rover allocation missed its ordinary production frame')
            city = self.base_state(BASE, require_current=True)
            if (x, y, city['project_id']) != (*CAPITAL, DESIGN):
                raise RuntimeError('Original Spartan Rover allocation missed its city and design arguments')
            row = self.read(designs.PROTOTYPES + designs.SIZE * DESIGN, designs.SIZE)
            prototype = designs.prototype(DESIGN, row)
            if prototype is None:
                raise RuntimeError('Original Spartan Rover allocator passed an inactive design')
            self.birth_call = (ctx.Esp + 4, count)
            self.emit('rover-create-entry', units=count, prototype=prototype, **city)
            ctx.Dr1 = allocation.CREATE_RETURN
            return
        slot = c.c_int32(ctx.Eax).value
        if (ctx.Eip != allocation.CREATE_RETURN or self.birth_call != (ctx.Esp, slot) or count != slot + 1
                or active != SPARTANS or self.actor(slot)['tile'] != list(CAPITAL)):
            raise RuntimeError('Original Spartan Rover allocator missed its appended capital unit')
        self.birth_call = None
        self.new_slot = slot
        self.emit('rover-create-return', turn=turn, units=count, actor=self.actor(slot))
        ctx.Dr1, ctx.Dr2, ctx.Dr3, ctx.Dr7 = movement.ENEMY_VEHICLE, 0, 0, ACTION_WATCHES

    def enemy_action(self, ctx, turn, active):
        if ctx.Eip == movement.ENEMY_VEHICLE:
            caller, slot = struct.unpack('<Ii', self.read(ctx.Esp, 8))
            if active != SPARTANS or slot not in (ORIGINAL_SLOT, self.new_slot):
                return
            if self.action is not None or self.production_call or caller != movement.ENEMY_VEHICLE_RETURN:
                raise RuntimeError('Original Spartan Rover movement escaped normal enemy dispatch')
            self.action = (ctx.Esp + 4, slot)
            self.emit('rover-action-entry', turn=turn, actor=self.actor(slot))
            ctx.Dr1, ctx.Dr3 = movement.ENEMY_VEHICLE_RETURN, debug.UNIT_TABLE + debug.UNIT_STRIDE * slot
            ctx.Dr7 = POSITION_WATCHES
        elif ctx.Eip == movement.ENEMY_VEHICLE_RETURN:
            stack, slot = self.action
            if ctx.Esp != stack or active != SPARTANS:
                raise RuntimeError('Original Spartan Rover movement lost its paired return')
            self.action = None
            result = c.c_int32(ctx.Eax).value
            self.emit('rover-action-return', turn=turn, result=result, actor=self.actor(slot))
            ctx.Dr1, ctx.Dr3, ctx.Dr7 = movement.ENEMY_VEHICLE, 0, ACTION_WATCHES
        else:
            raise RuntimeError('Original Spartan Rover movement escaped its hardware frame')

    def position(self, ctx, turn, active):
        _, slot = self.action
        writer = movement.WRITES.get(ctx.Eip)
        if active != SPARTANS or writer is None or ctx.Esi != debug.UNIT_STRIDE * slot:
            raise RuntimeError('Original Spartan Rover coordinate write missed its verified unit')
        self.emit('rover-position-write', turn=turn, write=writer[0], actor=self.actor(slot))

    def observe_hit(self):
        ctx = self.context()
        hit = ctx.Dr6 & 15
        turn, active = self.faction_phase()
        if hit == 1:
            if self.watch_production:
                self.production_edge(ctx, turn, active)
            else:
                self.design_edge(ctx, turn, active)
        elif hit == 2 and self.consider_frame is not None:
            self.proposal(ctx)
        elif hit == 2 and self.new_slot is None:
            self.allocation_edge(ctx, turn, active)
        elif hit == 2:
            self.enemy_action(ctx, turn, active)
        elif hit == 4 and ctx.Eip == production.SELECTION_ENTRY:
            if (turn, active, self.word(ctx.Esp + 4)) == (SELECTION_TURN, SPARTANS, BASE):
                self.selection_entry(ctx)
        elif hit == 8 and ctx.Eip == production.SELECTION_RETURN:
            if self.decision is not None:
                self.selection_return(ctx)
        elif (hit, ctx.Eip) in ((4, production.COMMIT_ENTRY), (8, production.COMMIT_RETURN)):
            if self.decision is not None:
                (self.commit_entry if hit == 4 else self.commit_return)(ctx)
        elif hit == 8 and self.action is not None:
            self.position(ctx, turn, active)
        else:
            raise RuntimeError('Original Spartan Rover observer received an unexpected native hook')
        ctx.EFlags |= debug.RESUME_FLAG
        ctx.Dr6 = 0
        ctx.flags = debug.CONTEXT_CONTROL_DEBUG
        debug.ensure(self.api.Wow64SetThreadContext(self.info.thread, c.byref(ctx)))

    def restore(self):
        if any((self.action, self.birth_call, self.production_call, self.decision)):
            raise RuntimeError('Original Spartan Rover capture ended inside a watched native call')
        super().restore()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('executable', 'events', 'arm', 'stop'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    executable = args.executable
    if (executable.stat().st_size != debug.EXECUTABLE_SIZE
            or hashlib.sha256(executable.read_bytes()).hexdigest() != debug.EXECUTABLE_SHA256):
        raise RuntimeError('Unsupported original Spartan Rover executable fingerprint')
    with args.events.open('x', buffering=1, encoding='utf-8') as output:
        RoverObserver(output).run(executable, args.arm, args.stop)


if __name__ == '__main__':
    main()
