"""Read the stock Peacekeeper Formers action and work edges after its first Sensor Array."""

import argparse
import hashlib
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ai_rival_former_win as former

debug = former.debug
OWNER, DESIGN, FIRST, LAST = 7, 1, 22, 27
START_TILE = [14, 56]
WORK_TILE = [16, 60]
ROAD, FOREST = 5, 4


class RelocationObserver(former.FormerObserver):
    def arm(self, slot):
        if ((slot, self.word(debug.CURRENT_TURN), self.word(former.TILE_HALF_WIDTH), self.word(former.TILE_COUNT))
                != (9, FIRST, 20, 1600) or self.read(0x00400000, 2) != b'MZ'
                or self.read(former.HUMAN_MASK, 1) != b'\x02'):
            raise RuntimeError('Original relocation watcher armed outside its declared stock fixture')
        self.tile_base = self.word(former.TILE_POINTER)
        self.slot = self.owned_slot()
        actor = self.unit()
        if (self.slot, actor['tile'], actor['order'], actor['work'], actor['spent']) != (9, START_TILE, 0, 0, 3):
            raise RuntimeError('Original Formers lost its previously completed Sensor Array boundary')
        edges = ((former.ENEMY_VEH_RETURN, former.ENEMY_VEH), (former.ENEMY_MOVE_RETURN, former.ENEMY_MOVE),
                 (former.TERRAFORM_RETURN, former.TERRAFORM))
        for returned, target in edges:
            call = self.read(returned - 5, 5)
            if call[0] != 0xe8 or returned + struct.unpack_from('<i', call, 1)[0] != target:
                raise RuntimeError('Original Formers relocation changed a verified call edge')
        hooks = (former.ENEMY_VEH, former.ENEMY_MOVE_RETURN, former.TERRAFORM, 0, 0, former.EXECUTION_WATCHES)
        debug.ensure(self.api.SuspendThread(self.info.thread) != 0xffffffff)
        try:
            self.previous_registers = self.registers(self.context())
            self.replace_registers(hooks)
            now = self.registers(self.context())
            if (now[:4], now[5]) != (hooks[:4], hooks[5]):
                raise RuntimeError('Original relocation watch failed hardware readback')
        finally:
            debug.ensure(self.api.ResumeThread(self.info.thread) != 0xffffffff)
        self.vehicle_stack = self.work_stack = None
        self.move_returned = False
        self.unit_position = True
        self.emit('ready')

    def owned_slot(self):
        count = self.word(former.UNIT_COUNT)
        if not 7 <= count <= 12:
            raise RuntimeError('Original relocation actor inventory moved outside its bounded range')
        raw = self.read(debug.UNIT_TABLE, count * debug.UNIT_STRIDE)
        matches = []
        for slot in range(count):
            offset = slot * debug.UNIT_STRIDE
            design, = struct.unpack_from('<h', raw, offset + 10)
            if (raw[offset + debug.UNIT_OWNER_OFFSET], design) == (OWNER, DESIGN):
                matches.append(slot)
        if len(matches) != 1:
            raise RuntimeError('Original relocation does not have one unique Peacekeeper Formers')
        return matches[0]

    def unit(self):
        if not 0 <= self.slot < self.word(former.UNIT_COUNT) or self.word(former.TILE_POINTER) != self.tile_base:
            raise RuntimeError('Original relocation lost the live actor or tile mapping')
        raw = self.read(debug.UNIT_TABLE + self.slot * debug.UNIT_STRIDE, debug.UNIT_STRIDE)
        x, y, design = struct.unpack_from('<hh6xh', raw)
        owner = raw[debug.UNIT_OWNER_OFFSET]
        if (owner, design) != (OWNER, DESIGN) or not (0 <= x < 40 and 0 <= y < 80 and x % 2 == y % 2):
            raise RuntimeError('Original relocation actor changed owner, design or native tile geometry')
        items, = struct.unpack('<I', self.read(self.tile_base + 44 * (y * 20 + x // 2) + 8, 4))
        return dict(slot=self.slot, owner=owner, design=design, tile=[x, y], items=items, order=raw[17],
                    work=raw[37], spent=raw[40], damage=raw[16], home=struct.unpack_from('<h', raw, 46)[0])

    def sample(self):
        turn, active = self.word(debug.CURRENT_TURN), self.word(debug.ACTIVE_FACTION)
        if not FIRST <= turn <= LAST or active != OWNER:
            raise RuntimeError('Original Formers event escaped the observed Peacekeeper turns')
        return dict(turn=turn, active=active, actor=self.unit())

    def vehicle_edge(self, ctx):
        if ctx.Eip == former.ENEMY_VEH:
            returned, slot = struct.unpack('<Ii', self.read(ctx.Esp, 8))
            turn, active = self.word(debug.CURRENT_TURN), self.word(debug.ACTIVE_FACTION)
            if not FIRST <= turn <= LAST or active != OWNER or slot != self.owned_slot():
                return
            if self.vehicle_stack is not None or returned != former.ENEMY_VEH_RETURN:
                raise RuntimeError('Original relocation action did not belong to the verified dispatch')
            self.slot = slot
            self.vehicle_stack = ctx.Esp + 4
            self.move_returned = False
            ctx.Dr0 = former.ENEMY_VEH_RETURN
            self.emit('unit-action-entry', **self.sample())
        elif (ctx.Eip, ctx.Esp) == (former.ENEMY_VEH_RETURN, self.vehicle_stack) and self.work_stack is None:
            self.emit('unit-action-return', result=debug.c.c_int32(ctx.Eax).value, **self.sample())
            self.vehicle_stack = None
            ctx.Dr0 = former.ENEMY_VEH
        else:
            raise RuntimeError('Original relocation missed its verified actor action return')

    def terraform_edge(self, ctx):
        if self.vehicle_stack is None:
            return
        work = ROAD if self.word(debug.CURRENT_TURN) == 23 else FOREST
        if ctx.Eip == former.TERRAFORM:
            returned, slot, action, mode = struct.unpack('<Iiii', self.read(ctx.Esp, 16))
            state = self.sample()
            if (not self.move_returned or self.work_stack is not None
                    or (returned, slot, action, mode) != (former.TERRAFORM_RETURN, self.slot, work, 1)
                    or (state['actor']['tile'], state['actor']['order']) != (WORK_TILE, work + 4)):
                raise RuntimeError('Original relocation work used an unobserved tile, actor or action')
            self.work_stack = ctx.Esp + 4
            ctx.Dr2 = former.TERRAFORM_RETURN
            self.emit('terraform-entry', action=action, mode=mode, **state)
        elif (ctx.Eip, ctx.Esp) == (former.TERRAFORM_RETURN, self.work_stack):
            self.emit('terraform-return', action=work, result=debug.c.c_int32(ctx.Eax).value, **self.sample())
            self.work_stack = None
            ctx.Dr2 = former.TERRAFORM
        else:
            raise RuntimeError('Original relocation missed its verified terraforming return')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for operand in ('executable', 'events', 'arm', 'stop'):
        parser.add_argument(operand, type=Path)
    args = parser.parse_args()
    exe = args.executable
    if exe.stat().st_size != debug.EXECUTABLE_SIZE or hashlib.sha256(exe.read_bytes()).hexdigest() != debug.EXECUTABLE_SHA256:
        raise RuntimeError('Unsupported original executable fingerprint')
    with args.events.open('x', buffering=1, encoding='utf-8') as output:
        RelocationObserver(output).run(exe, args.arm, args.stop)


if __name__ == '__main__':
    main()
