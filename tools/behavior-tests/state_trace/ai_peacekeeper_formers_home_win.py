"""Observe original Peacekeeper Formers home and city-word stores during stock upkeep."""

import argparse
import hashlib
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ai_base_decisions_win as city
import ai_rival_former_win as former
import ai_rival_movement_win as movement

debug = movement.debug
FIRST, LAST, SLOT, OWNER = 15, 17, 9, 7
ADDRESS = debug.UNIT_TABLE + debug.UNIT_STRIDE * SLOT
HOME = ADDRESS + 46
WATCHES = 0x00050055
CALLEE, CALLEE_RETURN = 0x00561080, 0x005272F4
FLAG_BEFORE, HOME_WRITTEN = 0x0056215A, 0x0056216D
FLAG_OFFSET, OBSERVED_MASK = 48, 32


class HomeObserver(debug.Observer):
    def __init__(self, output):
        super().__init__(output)
        self.action_stack = None
        self.home = None
        self.callee_stack = self.flag = None

    def actor(self):
        if self.word(former.UNIT_COUNT) != 10:
            raise RuntimeError('Original stock actor inventory changed')
        raw = self.read(ADDRESS, debug.UNIT_STRIDE)
        x, y, design = struct.unpack_from('<hh6xh', raw)
        owner = raw[debug.UNIT_OWNER_OFFSET]
        if (design, owner) != (1, OWNER):
            raise RuntimeError('Original watched slot changed Formers identity')
        return {'slot': SLOT, 'owner': owner, 'design': design, 'x': x, 'y': y,
                'home': struct.unpack_from('<h', raw, 46)[0], 'order': raw[17], 'damage': raw[16],
                'spent': raw[40], 'work': raw[37]}

    def arm(self, request):
        actor = self.actor()
        if (request, self.word(debug.CURRENT_TURN), actor['home'], actor['x'], actor['y']) != (SLOT, FIRST, 6, 14, 58):
            raise RuntimeError('Original Formers watcher armed outside its frozen stock start')
        for returned, target in ((movement.ENEMY_VEHICLE_RETURN, movement.ENEMY_VEHICLE), (CALLEE_RETURN, CALLEE)):
            call = self.read(returned - 5, 5)
            if call[0] != 0xe8 or returned + struct.unpack_from('<i', call, 1)[0] != target:
                raise RuntimeError('Original Formers trace changed a verified caller')
        flags = b'\x0b\xf2\x89\x34\x85' + struct.pack('<I', city.BASE_TABLE + FLAG_OFFSET)
        home = b'\x66\x89\x88' + struct.pack('<I', debug.UNIT_TABLE + 46)
        if (self.read(FLAG_BEFORE, len(flags)) != flags or self.read(HOME_WRITTEN - len(home), len(home)) != home
                or self.read(0x00400000, 2) != b'MZ' or self.read(former.HUMAN_MASK, 1) != b'\x02'):
            raise RuntimeError('Original Formers trace changed a verified city-word or home store')
        hooks = (HOME, debug.ENEMY_TURN, movement.ENEMY_VEHICLE, debug.FACTION_UPKEEP, 0, WATCHES)
        debug.ensure(self.api.SuspendThread(self.info.thread) != 0xffffffff)
        try:
            self.previous_registers = self.registers(self.context())
            self.replace_registers(hooks)
            now = self.registers(self.context())
            if (now[:4], now[5]) != (hooks[:4], hooks[5]):
                raise RuntimeError('Original Formers home watch failed readback')
        finally:
            debug.ensure(self.api.ResumeThread(self.info.thread) != 0xffffffff)
        self.home = actor['home']
        self.unit_position = True
        self.emit('ready')

    def base_record(self, slot):
        if not 0 <= slot < self.word(city.BASE_COUNT) == 7:
            raise RuntimeError('Original Formers upkeep referenced an invalid city slot')
        address = city.BASE_TABLE + slot * city.BASE_STRIDE
        x, y, owner = struct.unpack('<hhB', self.read(address, 5))
        return {'slot': slot, 'owner': owner, 'tile': [x, y], 'flags': self.word(address + FLAG_OFFSET)}

    def sample_write(self, ctx, common):
        actor = self.actor()
        selected = self.base_record(actor['home'])
        if (ctx.Eip != HOME_WRITTEN or ctx.Eax != SLOT * debug.UNIT_STRIDE or ctx.Ecx & 0xffff != actor['home']
                or self.word(ctx.Ebp + 4) != CALLEE_RETURN or self.callee_stack is None or self.flag is None
                or common['active'] != OWNER or selected != dict(self.flag, flags=self.flag['flags'] | OBSERVED_MASK)
                or (ctx.Edx, ctx.Esi) != (OBSERVED_MASK, selected['flags'])):
            raise RuntimeError('Original Formers home store missed its exact city-word readback or caller')
        self.emit('home-write', previous_home=self.home, referenced_city=selected, actor=actor, **common)
        self.home = actor['home']
        self.flag = None

    def upkeep(self, ctx, common):
        if ctx.Eip == debug.FACTION_UPKEEP:
            if self.callee_stack is not None or common['active'] != self.word(ctx.Esp + 4):
                raise RuntimeError('Original Formers upkeep changed owner or overlapped a watched call')
            self.emit('owner-upkeep', actor=self.actor(), faction=common['active'], **common)
            ctx.Dr3 = CALLEE
        elif ctx.Eip == CALLEE:
            if struct.unpack('<Ii', self.read(ctx.Esp, 8)) != (CALLEE_RETURN, OWNER):
                raise RuntimeError('Original Formers upkeep callee changed its verified owner or caller')
            self.callee_stack = ctx.Esp + 4
            self.emit('upkeep-callee-entry', actor=self.actor(), **common)
            ctx.Dr3 = FLAG_BEFORE
        elif ctx.Eip == FLAG_BEFORE:
            if self.word(ctx.Ebp - 4) != SLOT * debug.UNIT_STRIDE:
                return
            selected = self.base_record(ctx.Ecx)
            if (self.callee_stack is None or self.flag is not None or ctx.Eax * 4 != ctx.Ecx * city.BASE_STRIDE
                    or (ctx.Esi, ctx.Edx) != (selected['flags'], OBSERVED_MASK)):
                raise RuntimeError('Original Formers selected city word disagrees with live OR operands')
            self.flag = selected
            self.emit('city-word-before-write', referenced_city=selected, mask=ctx.Edx, actor=self.actor(), **common)
            ctx.Dr3 = CALLEE_RETURN
        elif (ctx.Eip, ctx.Esp) == (CALLEE_RETURN, self.callee_stack) and self.flag is None:
            self.emit('upkeep-callee-return', actor=self.actor(), **common)
            self.callee_stack = None
            ctx.Dr3 = debug.FACTION_UPKEEP
        else:
            raise RuntimeError('Original Formers upkeep missed its verified callee return')

    def observe_hit(self):
        ctx = self.context()
        hit = ctx.Dr6 & 15
        common = dict(turn=self.word(debug.CURRENT_TURN), active=self.word(debug.ACTIVE_FACTION))
        if FIRST <= common['turn'] <= LAST:
            if hit == 1:
                self.sample_write(ctx, common)
            elif hit == 2 and ctx.Eip == debug.ENEMY_TURN:
                if common['active'] == OWNER:
                    self.emit('owner-dispatch', faction=self.word(ctx.Esp + 4), actor=self.actor(), **common)
            elif hit == 4 and ctx.Eip == movement.ENEMY_VEHICLE and self.word(ctx.Esp + 4) == SLOT:
                if self.word(ctx.Esp) != movement.ENEMY_VEHICLE_RETURN or common['active'] != OWNER:
                    raise RuntimeError('Original Formers action changed its dispatch scope')
                self.action_stack = ctx.Esp + 4
                self.emit('action-entry', actor=self.actor(), **common)
                ctx.Dr2 = movement.ENEMY_VEHICLE_RETURN
            elif hit == 4 and ctx.Eip == movement.ENEMY_VEHICLE_RETURN:
                if self.action_stack != ctx.Esp or common['active'] != OWNER:
                    raise RuntimeError('Original Formers action missed its paired return')
                self.emit('action-return', actor=self.actor(), result=debug.c.c_int32(ctx.Eax).value, **common)
                self.action_stack = None
                ctx.Dr2 = movement.ENEMY_VEHICLE
            elif hit == 8 and common['active'] == OWNER:
                self.upkeep(ctx, common)
        elif common['turn'] > LAST:
            ctx.Dr7 = 0
        ctx.Dr6 = 0
        ctx.EFlags |= debug.RESUME_FLAG
        ctx.flags = debug.CONTEXT_CONTROL_DEBUG
        debug.ensure(self.api.Wow64SetThreadContext(self.info.thread, debug.c.byref(ctx)))

    def restore(self):
        if any(frame is not None for frame in (self.action_stack, self.callee_stack, self.flag)):
            raise RuntimeError('Original Formers trace stopped inside a paired operation')
        super().restore()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ('executable', 'events', 'arm', 'stop'):
        parser.add_argument(field, type=Path)
    args = parser.parse_args()
    if (args.executable.stat().st_size != debug.EXECUTABLE_SIZE
            or hashlib.sha256(args.executable.read_bytes()).hexdigest() != debug.EXECUTABLE_SHA256):
        raise RuntimeError('Unsupported original Formers executable')
    with args.events.open('x', buffering=1, encoding='utf-8') as output:
        HomeObserver(output).run(args.executable, args.arm, args.stop)


if __name__ == '__main__':
    main()
