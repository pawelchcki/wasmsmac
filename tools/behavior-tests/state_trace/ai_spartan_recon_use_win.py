"""Read original Spartan production, project choices, upgrade calls and allocation."""

import argparse
import ctypes as c
import hashlib
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ai_base_decisions_win as production
import ai_pirate_naval_win as allocation
import ai_rival_movement_win as movement


debug = production.debug
UPGRADE = 0x004EFE80
SPARTANS = 5
FIRST_TURN = 19
SELECTION_RETURNS = (0x004E60A6, 0x004E60D0, 0x004E6115, 0x004E6166,
                     0x004E61AF, production.SELECTION_RETURN, 0x004E62B9)
UPGRADE_RETURNS = (0x00438DF4, 0x004F0620, 0x005843FA)
ENERGY, STRIDE = 0x0096CC00, 0x20CC


class ReconUseObserver(production.ProductionObserver):
    def __init__(self, output):
        super().__init__(output)
        self.frames = {}
        self.entries = (production.PRODUCTION_ENTRY, production.SELECTION_ENTRY, UPGRADE, allocation.CREATE)

    def arm(self, request):
        if (request, self.word(debug.CURRENT_TURN), self.word(production.BASE_COUNT)) != (0, 0, 0):
            raise RuntimeError('Original Spartan Recon observer missed pre-world arming')
        calls = ((production.PRODUCTION_RETURN, production.PRODUCTION_ENTRY), (allocation.CREATE_RETURN, allocation.CREATE),
                 *((address, production.SELECTION_ENTRY) for address in SELECTION_RETURNS),
                 *((address, UPGRADE) for address in UPGRADE_RETURNS))
        for original_return, entry in calls:
            self.check_call(original_return, entry)
        hooks = (*self.entries, 0, 0x55)
        debug.ensure(self.api.SuspendThread(self.info.thread) != 0xFFFFFFFF)
        try:
            self.previous_registers = self.registers(self.context())
            self.replace_registers(hooks)
            actual = self.registers(self.context())
            if actual[:4] != hooks[:4] or actual[5] != hooks[5]:
                raise RuntimeError('Original Spartan Recon observer lost its hardware watches')
        finally:
            debug.ensure(self.api.ResumeThread(self.info.thread) != 0xFFFFFFFF)
        self.unit_position = True
        self.emit('ready')

    def spartan_units(self):
        count = self.word(movement.UNIT_COUNT)
        if not 0 <= count <= 2048:
            raise RuntimeError('Original Spartan Recon observer has an unbounded unit roster')
        records = []
        for slot in range(count):
            address = debug.UNIT_TABLE + debug.UNIT_STRIDE * slot
            unit = self.read(address, debug.UNIT_STRIDE)
            if unit[debug.UNIT_OWNER_OFFSET] == SPARTANS:
                records.append({'slot': slot, 'tile': list(struct.unpack_from('<hh', unit)),
                                'prototype': struct.unpack_from('<h', unit, 10)[0]})
        return records

    @staticmethod
    def register(ctx, index, address):
        setattr(ctx, f'Dr{index}', address)

    def store(self, ctx, index, kinds, fields, state_for_return):
        target, return_address = self.entries[index], self.word(ctx.Esp)
        self.check_call(return_address, target)
        self.frames[index] = (return_address, ctx.Esp + 4, kinds[1], fields, state_for_return)
        self.emit(kinds[0], **fields)
        self.register(ctx, index, return_address)

    def city(self, slot, current=False):
        return dict(self.base_state(slot, require_current=current), base_slot=slot)

    def begin(self, ctx, index, turn, active):
        if active != SPARTANS or turn < FIRST_TURN:
            return
        return_address = self.word(ctx.Esp)
        if index == 0:
            if return_address != production.PRODUCTION_RETURN:
                return
            slot = self.word(production.CURRENT_BASE_ID)
            self.store(ctx, index, ('production-entry', 'production-return'), self.city(slot, current=True), slot)
        elif index == 1:
            if return_address not in SELECTION_RETURNS:
                return
            slot = self.word(ctx.Esp + 4)
            self.store(ctx, index, ('selection-entry', 'selection-return'), self.city(slot), slot)
        elif index == 2:
            owner, design, previous, mode = struct.unpack('<4i', self.read(ctx.Esp + 4, 16))
            if owner != SPARTANS or return_address not in UPGRADE_RETURNS:
                return
            fields = {'turn': turn, 'owner': owner, 'design_argument': design,
                      'previous_argument': previous, 'mode_argument': mode,
                      'credits': self.word(ENERGY + STRIDE * owner), 'units': self.spartan_units()}
            self.store(ctx, index, ('upgrade-entry', 'upgrade-return'), fields, owner)
        else:
            design, owner, x, y = struct.unpack('<4i', self.read(ctx.Esp + 4, 16))
            if owner != SPARTANS or return_address != allocation.CREATE_RETURN:
                return
            slot = self.word(production.CURRENT_BASE_ID)
            city = self.city(slot, current=True)
            if (city['x'], city['y'], city['project_id']) != (x, y, design):
                raise RuntimeError('Original Spartan unit creation missed the active production project')
            fields = dict(city, prototype=design, unit_count=self.word(movement.UNIT_COUNT))
            self.store(ctx, index, ('allocation-entry', 'allocation-return'), fields, slot)

    def end(self, ctx, index, turn, active):
        returned, stack, kind, before, context = self.frames.pop(index)
        if (ctx.Eip, ctx.Esp, turn, active) != (returned, stack, before['turn'], SPARTANS):
            raise RuntimeError('Original Spartan Recon native return missed its stored frame')
        result = c.c_int32(ctx.Eax).value
        if index == 0:
            fields = dict(self.city(context, current=True), result=result)
        elif index == 1:
            fields = dict(self.city(context), selected=result)
        elif index == 2:
            fields = dict(before, result=result, credits=self.word(ENERGY + STRIDE * context), units=self.spartan_units())
        else:
            count = self.word(movement.UNIT_COUNT)
            unit = next((row for row in self.spartan_units() if row['slot'] == result), None)
            if (unit is None or unit['prototype'] != before['prototype'] or unit['tile'] != [before['x'], before['y']]
                    or count != before['unit_count'] + 1):
                raise RuntimeError('Original Spartan allocator missed its paired unit identity and city')
            fields = dict(self.city(context, current=True), actor=unit, unit_count=count)
        self.emit(kind, **fields)
        self.register(ctx, index, self.entries[index])

    def observe_hit(self):
        ctx = self.context()
        hit = ctx.Dr6 & 15
        turn, active = self.word(debug.CURRENT_TURN), self.word(debug.ACTIVE_FACTION)
        if hit not in (1, 2, 4, 8):
            raise RuntimeError('Original Spartan Recon observer received an unexpected hardware event')
        index = hit.bit_length() - 1
        if index in self.frames:
            self.end(ctx, index, turn, active)
        elif ctx.Eip == self.entries[index]:
            self.begin(ctx, index, turn, active)
        else:
            raise RuntimeError('Original Spartan Recon observer lost its verified native edge')
        ctx.EFlags |= debug.RESUME_FLAG
        ctx.Dr6 = 0
        ctx.flags = debug.CONTEXT_CONTROL_DEBUG
        debug.ensure(self.api.Wow64SetThreadContext(self.info.thread, c.byref(ctx)))

    def restore(self):
        if self.frames:
            raise RuntimeError('Original Spartan Recon observer stopped inside a watched native frame')
        debug.Observer.restore(self)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('executable', 'events', 'arm', 'stop'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    executable = args.executable
    if (executable.stat().st_size != debug.EXECUTABLE_SIZE
            or hashlib.sha256(executable.read_bytes()).hexdigest() != debug.EXECUTABLE_SHA256):
        raise RuntimeError('Unsupported original Spartan Recon executable fingerprint')
    with args.events.open('x', buffering=1, encoding='utf-8') as output:
        ReconUseObserver(output).run(executable, args.arm, args.stop)


if __name__ == '__main__':
    main()
