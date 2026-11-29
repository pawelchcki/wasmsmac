"""Observe the original stock Scout removals and paired survivor inventories."""

import argparse
import hashlib
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ai_rival_attack_win as combat

debug = combat.turn
FIRST_TURN = 26
DESTROY = 0x005C0B00
REMOVE_RETURN = 0x005C0C24
DESTROY_RETURN = 0x00561D3F
REMOVAL_GATE = 0x00561D36
PRIOR_CHECK_RETURN, PRIOR_CHECK = 0x00561D26, 0x005C8BA0
UNIT_GATE_BYTE = 43
UNIT_GATE_EXCLUDED = 49
MAP_POINTER, MAP_HALF_WIDTH = 0x0094A30C, 0x0068FAF0
EXECUTION_WATCHES = 0x55
HUMAN_MASK = 0x009A64E8


class LossObserver(combat.AttackObserver):
    def __init__(self, output):
        super().__init__(output)
        self.removal = self.destruction = self.gate = None

    def check_call(self, returned, target):
        instruction = self.read(returned - 5, 5)
        if instruction[0] != 0xe8 or returned + struct.unpack_from('<i', instruction, 1)[0] != target:
            raise RuntimeError('Original stock Scout observer lost a verified native call')

    def arm(self, request):
        if ((request, self.word(debug.CURRENT_TURN), self.word(combat.UNIT_COUNT), self.word(combat.BASE_COUNT))
                != (0, FIRST_TURN, 12, 7) or self.read(0x00400000, 2) != b'MZ'
                or self.read(HUMAN_MASK, 1) != b'\x02'):
            raise RuntimeError('Original stock Scout observer armed outside its verified stock boundary')
        self.check_call(REMOVE_RETURN, combat.VEH_KILL)
        self.check_call(DESTROY_RETURN, DESTROY)
        self.check_call(PRIOR_CHECK_RETURN, PRIOR_CHECK)
        condition = b'\x85\xc0\x75\x1a\x80\xbb' + struct.pack('<IB', debug.UNIT_TABLE + UNIT_GATE_BYTE, UNIT_GATE_EXCLUDED)
        condition += b'\x74\x11'
        if self.read(REMOVAL_GATE - len(condition), len(condition)) != condition:
            raise RuntimeError('Original stock Scout removal gate changed its verified operands')
        hooks = (combat.VEH_KILL, debug.ENEMY_TURN, combat.BATTLE_FIGHT_2, REMOVAL_GATE, 0, EXECUTION_WATCHES)
        debug.ensure(self.api.SuspendThread(self.info.thread) != 0xffffffff)
        try:
            self.previous_registers = self.registers(self.context())
            self.replace_registers(hooks)
            actual = self.registers(self.context())
            if (actual[:4], actual[5]) != (hooks[:4], hooks[5]):
                raise RuntimeError('Original stock Scout execution watches failed readback')
        finally:
            debug.ensure(self.api.ResumeThread(self.info.thread) != 0xffffffff)
        self.unit_position = True
        self.emit('ready')

    def actor(self, slot):
        row = self.unit(slot)
        if 'owner' not in row:
            raise RuntimeError('Original stock Scout observer referenced an absent unit slot')
        block = self.read(debug.UNIT_TABLE + slot * debug.UNIT_STRIDE, debug.UNIT_STRIDE)
        row['home'] = struct.unpack_from('<h', block, 46)[0]
        row['spent'] = block[40]
        return row

    def inventory(self, count):
        if not 0 <= count <= 12:
            raise RuntimeError('Original stock Scout inventory changed outside the bounded stock scope')
        return [self.actor(slot) for slot in range(count)]

    def removal_gate(self, ctx, common):
        slot = self.word(ctx.Ebp - 8)
        actor = self.actor(slot)
        offset = slot * debug.UNIT_STRIDE
        unit_byte = self.read(debug.UNIT_TABLE + offset + UNIT_GATE_BYTE, 1)[0]
        if (self.gate is not None or ctx.Ebx != offset or ctx.Eax != 0 or unit_byte == UNIT_GATE_EXCLUDED
                or (actor['owner'], actor['prototype_id']) != (common['active'], 2)):
            raise RuntimeError('Original stock Scout removal missed its actual gated unit record')
        half_width = self.word(MAP_HALF_WIDTH)
        x, y = actor['x'], actor['y']
        if half_width != 20 or not 0 <= x < 40 or not 0 <= y < 80 or (x + y) % 2:
            raise RuntimeError('Original stock Scout removal gate lost its native tile coordinates')
        tile = self.read(self.word(MAP_POINTER) + 44 * (y * half_width + x // 2), 8)
        self.gate = actor
        self.emit('removal-gate', actor=actor, preceding_check_result=ctx.Eax, unit_byte=unit_byte,
                  altitude=tile[0] >> 5, visibility_mask=tile[4], territory_owner=tile[7], **common)
        ctx.Dr3 = DESTROY

    def destroy(self, ctx, common):
        if ctx.Eip == DESTROY:
            returned, slot = struct.unpack('<Ii', self.read(ctx.Esp, 8))
            actor = self.actor(slot)
            if (returned, actor['owner'], actor['prototype_id']) != (DESTROY_RETURN, common['active'], 2):
                raise RuntimeError('Original stock Scout destruction escaped its verified caller, owner or design')
            if self.gate != actor or self.destruction is not None or self.removal is not None:
                raise RuntimeError('Original stock Scout observer received overlapping native action frames')
            self.gate = None
            self.destruction = (ctx.Esp + 4, common, actor)
            self.emit('destroy-entry', actor=actor, **common)
            ctx.Dr3 = DESTROY_RETURN
        elif self.destruction is not None:
            stack, before, actor = self.destruction
            if ((ctx.Eip, ctx.Esp, common['turn'], common['active'], common['unit_count'])
                    != (DESTROY_RETURN, stack, before['turn'], before['active'], before['unit_count'] - 1)
                    or self.removal is not None):
                raise RuntimeError('Original stock Scout destruction missed its verified return or removal')
            self.emit('destroy-return', removed_slot=actor['slot'], **common)
            self.destruction = None
            ctx.Dr3 = REMOVAL_GATE
        else:
            raise RuntimeError('Original stock Scout destruction returned outside its original native frame')

    def remove(self, ctx, common):
        if ctx.Eip == combat.VEH_KILL and self.destruction is not None:
            caller, slot = struct.unpack('<Ii', self.read(ctx.Esp, 8))
            stack, before, original_actor = self.destruction
            if (self.removal is not None or caller != REMOVE_RETURN or self.word(ctx.Ebp + 4) != DESTROY_RETURN
                    or slot != original_actor['slot'] or before != common or self.actor(slot) != original_actor):
                raise RuntimeError('Original stock Scout removal disagreed with the parent destruction call')
            inventory = self.inventory(common['unit_count'])
            self.removal = (ctx.Esp + 4, before, slot, inventory)
            self.emit('remove-entry', actor=original_actor, inventory=inventory, **common)
            ctx.Dr0 = REMOVE_RETURN
        elif self.removal is not None:
            stack, before, slot, inventory = self.removal
            if ((ctx.Eip, ctx.Esp, common['turn'], common['active'], common['unit_count'])
                    != (REMOVE_RETURN, stack, before['turn'], before['active'], before['unit_count'] - 1)):
                raise RuntimeError('Original stock Scout removal missed its verified stack or count')
            observed = self.inventory(common['unit_count'])
            remaining = inventory[:slot] + inventory[slot + 1:]
            if observed != [dict(actor, slot=index) for index, actor in enumerate(remaining)]:
                raise RuntimeError('Original stock Scout removal changed an additional survivor record')
            self.emit('remove-return', removed_slot=slot, inventory=observed, **common)
            self.removal = None
            ctx.Dr0 = combat.VEH_KILL
        else:
            raise RuntimeError('Original stock Scout removal escaped its verified destruction frame')

    def observe_hit(self):
        ctx = self.context()
        hit = ctx.Dr6 & 15
        common = dict(turn=self.word(debug.CURRENT_TURN), active=self.word(debug.ACTIVE_FACTION),
                      unit_count=self.word(combat.UNIT_COUNT), base_count=self.word(combat.BASE_COUNT))
        if common['turn'] in (FIRST_TURN, FIRST_TURN + 1):
            if hit == 1:
                self.remove(ctx, common)
            elif hit == 2 and ctx.Eip == debug.ENEMY_TURN:
                self.emit('faction-dispatch', faction=self.word(ctx.Esp + 4), **common)
            elif hit == 4 and ctx.Eip == combat.BATTLE_FIGHT_2:
                slot, _, x, y, _, option = struct.unpack('<6i', self.read(ctx.Esp + 4, 24))
                self.emit('battle-entry', actor=self.unit(slot), target=[x, y], option=option, **common)
            elif hit == 8 and ctx.Eip == REMOVAL_GATE:
                self.removal_gate(ctx, common)
            elif hit == 8:
                self.destroy(ctx, common)
            else:
                raise RuntimeError('Unexpected original stock Scout observer event')
        elif (common['turn'], common['active'], hit, ctx.Eip) == (FIRST_TURN + 2, 0, 2, debug.ENEMY_TURN):
            ctx.Dr7 = 0
        ctx.EFlags |= debug.RESUME_FLAG
        ctx.Dr6 = 0
        ctx.flags = debug.CONTEXT_CONTROL_DEBUG
        debug.ensure(self.api.Wow64SetThreadContext(self.info.thread, debug.c.byref(ctx)))

    def restore(self):
        if self.gate is not None or self.destruction is not None or self.removal is not None:
            raise RuntimeError('Original stock Scout observer stopped before a tracked return')
        super().restore()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ('executable', 'events', 'arm', 'stop'):
        parser.add_argument(field, type=Path)
    args = parser.parse_args()
    exe = args.executable
    if exe.stat().st_size != debug.EXECUTABLE_SIZE or hashlib.sha256(exe.read_bytes()).hexdigest() != debug.EXECUTABLE_SHA256:
        raise RuntimeError('Unsupported original executable fingerprint')
    with args.events.open('x', buffering=1, encoding='utf-8') as output:
        LossObserver(output).run(exe, args.arm, args.stop)


if __name__ == '__main__':
    main()
