"""Observe the naturally produced Peacekeeper Formers working on its stock-map tile."""

import argparse
import hashlib
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ai_rival_former_win as former

debug = former.debug
OWNER, SLOT = 7, 9
WATCH_START, WATCH_END = 18, 21
WORK_TILE = (14, 56)
ACTION, ORDER = 9, 13
SENSOR_ORDER_STORED = 0x005739A5
SENSOR_ORDER_WRITE = b'\xc6\x86' + struct.pack('<IB', former.ORDER_FIELD, ORDER)


class SensorObserver(former.FormerObserver):
    def arm(self, slot):
        if ((slot, self.word(debug.CURRENT_TURN), self.word(former.TILE_HALF_WIDTH), self.word(former.TILE_COUNT))
                != (SLOT, WATCH_START, 20, 1600) or self.read(0x00400000, 2) != b'MZ'
                or self.read(former.HUMAN_MASK, 1) != b'\x02'):
            raise RuntimeError('Original Peacekeeper sensor observer armed outside the stock round and actor slot')
        self.slot = slot
        self.offset = slot * debug.UNIT_STRIDE
        self.tile_base = self.word(former.TILE_POINTER)
        initial = self.unit()
        if (initial['order'], initial['work'], initial['home']) != (0, 0, 5):
            raise RuntimeError('Original Peacekeeper Formers did not begin idle on its observed tile')
        edges = ((former.ENEMY_VEH_RETURN, former.ENEMY_VEH), (former.ENEMY_MOVE_RETURN, former.ENEMY_MOVE),
                 (former.TERRAFORM_RETURN, former.TERRAFORM))
        for returned, target in edges:
            instruction = self.read(returned - 5, 5)
            if instruction[0] != 0xe8 or returned + struct.unpack_from('<i', instruction, 1)[0] != target:
                raise RuntimeError('Original Peacekeeper work changed an observed call site')
        stores = [(address, instruction) for address, (_, _, instruction) in former.WRITERS.items()]
        stores.append((SENSOR_ORDER_STORED, SENSOR_ORDER_WRITE))
        for address, instruction in stores:
            if self.read(address - len(instruction), len(instruction)) != instruction:
                raise RuntimeError('Original Peacekeeper work changed an observed order store')
        hooks = (former.ENEMY_VEH, former.ENEMY_MOVE_RETURN, former.TERRAFORM, 0, 0, former.EXECUTION_WATCHES)
        debug.ensure(self.api.SuspendThread(self.info.thread) != 0xffffffff)
        try:
            self.previous_registers = self.registers(self.context())
            self.replace_registers(hooks)
            actual = self.registers(self.context())
            if (actual[:4], actual[5]) != (hooks[:4], hooks[5]):
                raise RuntimeError('Original Peacekeeper work watch failed hardware readback')
        finally:
            debug.ensure(self.api.ResumeThread(self.info.thread) != 0xffffffff)
        self.vehicle_stack = self.work_stack = None
        self.move_returned = False
        self.unit_position = True
        self.emit('ready')

    def unit(self):
        if (not 0 <= self.slot < self.word(former.UNIT_COUNT) <= 2048 or not self.tile_base
                or self.word(former.TILE_POINTER) != self.tile_base):
            raise RuntimeError('Original Peacekeeper Formers slot or map storage changed')
        raw = self.read(debug.UNIT_TABLE + self.offset, debug.UNIT_STRIDE)
        x, y = struct.unpack_from('<hh', raw)
        design = struct.unpack_from('<h', raw, 10)[0]
        owner = raw[debug.UNIT_OWNER_OFFSET]
        if (owner, design, (x, y)) != (OWNER, former.FORMERS, WORK_TILE):
            raise RuntimeError('Original Peacekeeper Formers moved from the verified work tile, owner, or design')
        items, = struct.unpack('<I', self.read(self.tile_base + 44 * (y * 20 + x // 2) + 8, 4))
        return dict(slot=self.slot, owner=owner, design=design, x=x, y=y, order=raw[17],
                    work=raw[37], spent=raw[40], items=items, home=struct.unpack_from('<h', raw, 46)[0])

    def sample(self):
        turn, active = self.word(debug.CURRENT_TURN), self.word(debug.ACTIVE_FACTION)
        if not WATCH_START <= turn <= WATCH_END or active != OWNER:
            raise RuntimeError('Original work escaped the bounded Peacekeeper owner turns')
        return dict(turn=turn, active=active, **self.unit())

    def order_write(self, ctx):
        if ctx.Eip != SENSOR_ORDER_STORED:
            super().order_write(ctx)
            return
        state = self.sample()
        if (self.vehicle_stack is None or self.work_stack is not None or self.move_returned
                or ctx.Esi != self.offset or self.word(debug.CURRENT_TURN) != WATCH_START or state['order'] != ORDER):
            raise RuntimeError('Original Peacekeeper sensor assignment escaped the verified unit action or record field')
        self.emit('ai-assignment', **state)

    def terraform_edge(self, ctx):
        if ctx.Eip == former.TERRAFORM:
            returned, slot, action, mode = struct.unpack('<Iiii', self.read(ctx.Esp, 16))
            if slot != self.slot:
                return
            state = self.sample()
            if (self.vehicle_stack is None or not self.move_returned or self.work_stack is not None
                    or (returned, action, mode, state['order']) != (former.TERRAFORM_RETURN, ACTION, 1, ORDER)):
                raise RuntimeError('Original Peacekeeper work did not match the verified original action and caller')
            self.work_stack = ctx.Esp + 4
            ctx.Dr2 = former.TERRAFORM_RETURN
            self.emit('terraform-entry', action=action, mode=mode, **state)
        elif ctx.Eip == former.TERRAFORM_RETURN and self.work_stack == ctx.Esp:
            self.emit('terraform-return', action=ACTION, result=debug.c.c_int32(ctx.Eax).value, **self.sample())
            self.work_stack = None
            ctx.Dr2 = former.TERRAFORM
        else:
            raise RuntimeError('Original Peacekeeper work missed its verified original return')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for operand in ('executable', 'events', 'arm', 'stop'):
        parser.add_argument(operand, type=Path)
    args = parser.parse_args()
    exe = args.executable
    if exe.stat().st_size != debug.EXECUTABLE_SIZE or hashlib.sha256(exe.read_bytes()).hexdigest() != debug.EXECUTABLE_SHA256:
        raise RuntimeError('Unsupported original executable fingerprint')
    with args.events.open('x', buffering=1, encoding='utf-8') as output:
        SensorObserver(output).run(exe, args.arm, args.stop)


if __name__ == '__main__':
    main()
