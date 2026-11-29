"""Observe the simultaneous original coastal recruitment and first dispatches."""
import argparse
import hashlib
from pathlib import Path
import struct
import sys

SOURCE = Path(__file__).resolve()
sys.path[:0] = [str(SOURCE.parent), str(SOURCE.parents[1])]
import ai_pirate_seaport_rover_win as earlier

production, allocation, movement, debug = earlier.production, earlier.allocator, earlier.movement, earlier.debug
TILES = {2: (4, 68), 3: (11, 29), 4: (8, 10), 5: (13, 41), 6: (10, 20)}
PROJECTS = {2: 2, 3: 2, 4: 256, 5: 2, 6: 2}
BASE_WATCHES = 0x55
POSITION_WATCHES = BASE_WATCHES | 0xD0000000


class RecruitmentObserver(earlier.RoverObserver):
    def __init__(self, output):
        super().__init__(output)
        self.recruitment = False
        self.production_frame = None
        self.allocation_frame = None
        self.queue_frame = None
        self.vehicle_frame = None
        self.new_units = {}
        self.actions_seen = set()

    def recruit_city(self, owner, *, current=False):
        slot = owner - 1
        address = production.BASE_TABLE + production.BASE_STRIDE * slot
        if current and (self.word(production.CURRENT_BASE_ID), self.word(production.CURRENT_BASE_POINTER)) != (slot, address):
            raise RuntimeError('Original coastal recruitment lost its current city pointer')
        raw = self.read(address, 84)
        if struct.unpack_from('<hhB', raw) != (*TILES[owner], owner) or self.word(debug.ACTIVE_FACTION) != owner:
            raise RuntimeError('Original coastal recruitment changed its verified owner or city tile')
        return dict(city_slot=slot, tile=list(TILES[owner]), population=raw[6],
                    minerals=struct.unpack_from('<i', raw, 64)[0], project=struct.unpack_from('<i', raw, 80)[0])

    def deployed(self, slot, owner):
        actor = self.unit(slot)
        raw = self.read(self.address(slot), debug.UNIT_STRIDE)
        home, = struct.unpack_from('<h', raw, 46)
        if (actor.get('owner'), actor.get('prototype_id'), home) != (owner, PROJECTS[owner], owner - 1):
            raise RuntimeError('Original coastal recruitment lost the allocated owner, design or home')
        return dict(actor, home=home, spent=raw[40])

    def queue(self, ctx, common, register):
        owner = common['active']
        if ctx.Eip == production.SELECTION_ENTRY:
            caller, slot = struct.unpack('<Ii', self.read(ctx.Esp, 8))
            if owner not in TILES or (caller, slot) != (production.SELECTION_RETURN, owner - 1):
                return
            if self.queue_frame is not None:
                raise RuntimeError('Original coastal queue selector overlapped a pending call')
            city = self.recruit_city(owner)
            self.queue_frame = (owner, ctx.Esp + 4, city['project'], None)
            self.emit('recruit-selection-entry', **common, **city)
            setattr(ctx, register, production.SELECTION_RETURN)
            return
        scoped, stack, project, value = self.queue_frame
        city = self.recruit_city(owner)
        if scoped != owner:
            raise RuntimeError('Original coastal selector changed owners before committing')
        if ctx.Eip == production.SELECTION_RETURN and (ctx.Esp, city['project']) == (stack, project):
            value = debug.c.c_int32(ctx.Eax).value
            self.emit('recruit-selection-return', **common, **city, selected=value)
            self.queue_frame = (owner, ctx.Esp - 8, project, value)
            setattr(ctx, register, production.COMMIT_ENTRY)
        elif ctx.Eip == production.COMMIT_ENTRY:
            caller, slot, chosen = struct.unpack('<Iii', self.read(ctx.Esp, 12))
            if (caller, slot, chosen, ctx.Esp + 4, city['project']) != (production.COMMIT_RETURN, owner - 1, value, stack, project):
                raise RuntimeError('Original coastal queue commit lost its selector result')
            self.emit('recruit-queue-entry', **common, **city, selected=chosen)
            setattr(ctx, register, production.COMMIT_RETURN)
        elif ctx.Eip == production.COMMIT_RETURN and (ctx.Esp, city['project']) == (stack, value):
            self.emit('recruit-queue-return', **common, **city)
            self.queue_frame = None
            setattr(ctx, register, production.SELECTION_ENTRY)
        else:
            raise RuntimeError('Original coastal selection or queue missed its paired return')

    def see_opening(self, ctx, hit, common):
        if (hit, common['turn'], common['active']) == (2, 2, 4):
            self.queue(ctx, common, 'Dr1')
        else:
            super().see_opening(ctx, hit, common)

    def start_city(self, ctx, common):
        owner = common['active']
        if owner not in TILES or self.word(production.CURRENT_BASE_ID) != owner - 1:
            return
        if self.word(ctx.Esp) != production.PRODUCTION_RETURN or self.queue_frame is not None:
            raise RuntimeError('Original coastal recruiting production missed its matching call site')
        city = self.recruit_city(owner, current=True)
        if city['project'] != PROJECTS[owner]:
            raise RuntimeError('Original coastal recruiting entered with a different project')
        self.production_frame = (owner, ctx.Esp + 4)
        self.emit('recruit-production-entry', **common, **city)
        self.hooks(ctx, (production.PRODUCTION_RETURN, earlier.MINERAL_COMPARE, allocation.CREATE,
                         production.SELECTION_ENTRY))

    def inside_city(self, ctx, hit, common):
        owner, stack = self.production_frame
        city = self.recruit_city(owner, current=True)
        if hit == 1:
            if ((ctx.Eip, ctx.Esp) != (production.PRODUCTION_RETURN, stack) or self.allocation_frame is not None
                    or self.queue_frame is not None):
                raise RuntimeError('Original coastal recruiting lost its production return')
            self.emit('recruit-production-return', **common, **city, result=debug.c.c_int32(ctx.Eax).value)
            self.production_frame = None
            self.hooks(ctx, self.open_watches())
        elif hit == 2:
            if ctx.Ecx != self.word(production.CURRENT_BASE_POINTER) or not 0 < ctx.Edi < 1000:
                raise RuntimeError('Original coastal recruiting minerals lost the actual comparison operands')
            if ctx.Eip == earlier.MINERAL_COMPARE:
                self.emit('recruit-mineral-compare', **common, **city, required=ctx.Edi)
                ctx.Dr1 = earlier.DEBIT
            elif ctx.Eip == earlier.DEBIT:
                self.emit('recruit-mineral-debit', **common, **city, required=ctx.Edi)
                ctx.Dr1 = earlier.MINERAL_COMPARE
            else:
                raise RuntimeError('Original coastal recruiting received an unknown mineral hook')
        elif hit == 4:
            self.birth(ctx, common, city, owner)
        elif hit == 8:
            self.queue(ctx, common, 'Dr3')
        else:
            raise RuntimeError('Original coastal recruiting received an unknown production hook')

    def birth(self, ctx, common, city, owner):
        count = common['unit_count']
        if ctx.Eip == allocation.CREATE:
            caller, design, actor_owner, x, y = struct.unpack('<Iiiii', self.read(ctx.Esp, 20))
            if (caller, design, actor_owner, x, y) != (allocation.CREATE_RETURN, PROJECTS[owner], owner, *TILES[owner]):
                return
            if self.allocation_frame is not None or owner in self.new_units.values():
                raise RuntimeError('Original coastal recruiting duplicated the scoped birth')
            self.allocation_frame = (ctx.Esp + 4, count)
            self.emit('recruit-allocation-entry', **common, **city, requested_design=design, requested_tile=[x, y])
            ctx.Dr2 = allocation.CREATE_RETURN
            return
        slot = debug.c.c_int32(ctx.Eax).value
        if (ctx.Eip != allocation.CREATE_RETURN or self.allocation_frame != (ctx.Esp, slot) or count != slot + 1):
            raise RuntimeError('Original coastal recruiting allocator missed its appended native slot')
        actor = self.deployed(slot, owner)
        if (actor['x'], actor['y']) != TILES[owner]:
            raise RuntimeError('Original coastal recruiting allocator did not place the actor at its production base')
        self.new_units[slot] = owner
        self.allocation_frame = None
        self.emit('recruit-allocation-return', **common, **city, actor=actor)
        ctx.Dr2 = allocation.CREATE

    def open_watches(self):
        return (debug.ENEMY_TURN, production.PRODUCTION_ENTRY, movement.ENEMY_VEHICLE, production.SELECTION_ENTRY)

    def recruit_action(self, ctx, common):
        owner = common['active']
        if ctx.Eip == movement.ENEMY_VEHICLE:
            caller, slot = struct.unpack('<Ii', self.read(ctx.Esp, 8))
            if slot not in self.new_units:
                return
            if caller != movement.ENEMY_VEHICLE_RETURN or self.new_units[slot] != owner or self.vehicle_frame or self.queue_frame:
                raise RuntimeError('Original coastal recruiting action missed the born actor, owner or caller')
            self.vehicle_frame = (ctx.Esp + 4, slot, owner)
            self.emit('recruit-action-entry', **common, actor=self.deployed(slot, owner))
            self.hooks(ctx, (debug.ENEMY_TURN, production.PRODUCTION_ENTRY, movement.ENEMY_VEHICLE_RETURN,
                             self.address(slot)), POSITION_WATCHES)
        else:
            stack, slot, scoped = self.vehicle_frame
            if (ctx.Eip, ctx.Esp, owner) != (movement.ENEMY_VEHICLE_RETURN, stack, scoped):
                raise RuntimeError('Original coastal recruiting action missed its matching return')
            self.emit('recruit-action-return', **common, actor=self.deployed(slot, owner), result=debug.c.c_int32(ctx.Eax).value)
            self.vehicle_frame = None
            self.actions_seen.add(owner)
            self.hooks(ctx, self.open_watches())

    def observe_hit(self):
        ctx = self.context()
        hit = ctx.Dr6 & 15
        common = self.common()
        if not self.recruitment:
            super().observe_hit()
            if (hit, ctx.Eip, common['turn'], common['active']) == (1, debug.ENEMY_TURN, 7, 0):
                self.recruitment = True
                ctx = self.context()
                self.hooks(ctx, self.open_watches())
                self.update(ctx)
            return
        if self.production_frame is not None:
            self.inside_city(ctx, hit, common)
        elif common['turn'] == 8:
            if hit == 1:
                self.emit('recruit-enemy-turn', faction=self.word(ctx.Esp + 4), **common)
            elif hit == 2:
                self.start_city(ctx, common)
            elif hit == 4:
                self.recruit_action(ctx, common)
            elif hit == 8 and self.vehicle_frame is not None:
                _, slot, owner = self.vehicle_frame
                self.emit('recruit-position-write', **common, actor=self.deployed(slot, owner))
            elif hit == 8:
                self.queue(ctx, common, 'Dr3')
            else:
                raise RuntimeError('Unexpected original coastal recruiting watch event')
        elif (hit, ctx.Eip, common['turn'], common['active']) == (1, debug.ENEMY_TURN, 9, 0):
            self.emit('recruit-enemy-turn', faction=0, **common)
            self.hooks(ctx, (0, 0, 0, 0), 0)
        self.update(ctx)

    def restore(self):
        if (self.actions_seen != set(TILES) or set(self.new_units.values()) != set(TILES)
                or any(frame is not None for frame in (self.production_frame, self.allocation_frame, self.queue_frame, self.vehicle_frame))):
            raise RuntimeError('Original coastal recruiting missed a birth, first action or scoped return')
        super().restore()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('executable', 'events', 'arm', 'stop'):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    exe = args.executable
    if exe.stat().st_size != debug.EXECUTABLE_SIZE or hashlib.sha256(exe.read_bytes()).hexdigest() != debug.EXECUTABLE_SHA256:
        raise RuntimeError('Unsupported original coastal recruitment executable')
    with args.events.open('x', buffering=1, encoding='utf-8') as output:
        RecruitmentObserver(output).run(exe, args.arm, args.stop)


if __name__ == '__main__':
    main()
