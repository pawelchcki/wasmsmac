"""Observe the natural original University Recreation Commons installation."""

import argparse
import hashlib
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ai_facility_completion_win as completion

facility, production, debug = completion.facility, completion.production, completion.debug
TURN, SLOT, OWNER = 35, 2, 3
PROJECT, BIT = -6, 1 << 6


class CommonsObserver(completion.CompletionObserver):
    def city(self, *, require_current=False):
        state = self.base_state(SLOT, require_current=require_current)
        if (state['turn'], state['owner'], state['x'], state['y']) != (TURN, OWNER, 12, 8):
            raise RuntimeError('Original Commons escaped its observed University production')
        raw = self.read(self.address, 224)
        population = raw[6]
        worked, specialists = struct.unpack_from('<Ii', raw, 120)
        orders, = struct.unpack_from('<I', raw, 132)
        if not (0 <= specialists <= population <= 8 and worked & 1 and worked < 1 << 21):
            raise RuntimeError('Original Commons jobs do not match the witnessed city layout')
        state.update(facility_bits_0_7=raw[facility.FACILITY_BYTE_OFFSET],
                     mineral_surplus=struct.unpack_from('<i', raw, 212)[0],
                     energy_credits=self.word(facility.FACTION_ENERGY + OWNER * facility.FACTION_STRIDE),
                     population=population, workers=population - specialists,
                     specialist_codes=[orders >> (4 * i) & 15 for i in range(specialists)], worked_mask=worked)
        state.update(zip(('nutrient_intake', 'mineral_intake', 'energy_intake'),
                         struct.unpack_from('<iii', raw, 176), strict=True))
        return state

    def arm(self, slot):
        self.address = production.BASE_TABLE + SLOT * production.BASE_STRIDE
        if (slot != SLOT or self.word(debug.CURRENT_TURN) != TURN
                or self.read(0x00400000, 2) != b'MZ' or self.read(production.HUMAN_MASK, 1) != b'\x02'
                or self.word(production.BASE_COUNT) != 7
                or struct.unpack('<hhB', self.read(self.address, 5)) != (12, 8, OWNER)
                or self.word(self.address + 80) != PROJECT or self.word(self.address + 64) != 35
                or self.read(self.address + facility.FACILITY_BYTE_OFFSET, 1) != b'\x02'):
            raise RuntimeError('Original Commons armed outside the naturally queued University project')
        for _, entry, returned in facility.CALLS.values():
            self.check_call(returned, entry)
        signatures = ((production.SELECTION_RETURN, b'\x50\x57'), (completion.COST_CHECK, b'\x39\x7a\x40'),
                      (completion.MINERAL_STORE, b'\x89\x72\x40'), (completion.FACILITY_STORE, b'\x08\x10'))
        if any(self.read(address, len(code)) != code for address, code in signatures):
            raise RuntimeError('Original Commons cost, debit or facility store instruction changed')
        self.frames = {}
        self.pending = self.cost = None
        self.debited = self.installed = False
        hooks = (production.PRODUCTION_ENTRY, production.SELECTION_ENTRY, production.COMMIT_ENTRY,
                 self.address + facility.FACILITY_BYTE_OFFSET, 0, facility.WATCHES)
        debug.ensure(self.api.SuspendThread(self.info.thread) != 0xffffffff)
        try:
            self.previous_registers = self.registers(self.context())
            self.replace_registers(hooks)
            now = self.registers(self.context())
            if (now[:4], now[5]) != (hooks[:4], hooks[5]):
                raise RuntimeError('Original Commons watches failed readback')
        finally:
            debug.ensure(self.api.ResumeThread(self.info.thread) != 0xffffffff)
        self.unit_position = True
        self.emit('ready')

    def start_call(self, hit, ctx, name, return_address):
        facility.FacilityObserver.start_call(self, hit, ctx, name, return_address)

    def finish_call(self, hit, ctx, name, entry, return_address):
        super().finish_call(hit, ctx, name, entry, return_address)
        if name == 'queue-change' and 1 in self.frames and self.cost is None:
            ctx.Dr1 = completion.COST_CHECK

    def observe_hit(self):
        if self.word(debug.CURRENT_TURN) <= TURN:
            return super().observe_hit()
        if self.frames or self.pending is not None:
            raise RuntimeError('Original Commons crossed the observed turn inside a paired call')
        ctx = self.context()
        ctx.Dr6 = ctx.Dr7 = 0
        ctx.EFlags |= debug.RESUME_FLAG
        ctx.flags = debug.CONTEXT_CONTROL_DEBUG
        debug.ensure(self.api.Wow64SetThreadContext(self.info.thread, debug.c.byref(ctx)))

    def facility_progress(self, ctx):
        state = self.city(require_current=True)
        if 1 not in self.frames or state['project_id'] != PROJECT or ctx.Edx != self.address:
            raise RuntimeError('Original Commons mineral check escaped the tracked production call')
        if ctx.Eip == completion.COST_CHECK:
            cost = debug.c.c_int32(ctx.Edi).value
            if self.cost is not None or not 0 < cost <= state['minerals'] or state['facility_bits_0_7'] & BIT:
                raise RuntimeError('Original Commons reached an unexpected mineral comparison')
            self.cost = cost, state['minerals'], state['facility_bits_0_7']
            self.emit('facility-cost-check', required_minerals=cost, **state)
            ctx.Dr1 = completion.MINERAL_STORED
        elif ctx.Eip == completion.MINERAL_STORED:
            if (self.cost is None or self.debited or self.cost[1] - self.cost[0] != state['minerals']
                    or state['minerals'] != ctx.Esi or state['facility_bits_0_7'] != self.cost[2]):
                raise RuntimeError('Original Commons debit did not apply the measured cost')
            self.debited = True
            self.emit('facility-mineral-debit', **state)
            ctx.Dr1 = production.SELECTION_ENTRY
        else:
            raise RuntimeError('Unexpected original Commons progress edge')

    def facility_write(self, ctx):
        state = self.city(require_current=True)
        if (ctx.Eip != completion.FACILITY_STORED or ctx.Eax != self.address + facility.FACILITY_BYTE_OFFSET
                or ctx.Edx & 255 != BIT or 1 not in self.frames or not self.debited or self.installed
                or state['project_id'] != PROJECT or state['minerals'] != self.cost[1] - self.cost[0]
                or state['facility_bits_0_7'] != self.cost[2] | BIT):
            raise RuntimeError('Original Commons did not write the observed University facility bit')
        self.installed = True
        self.emit('facility-install', mask=BIT, **state)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('executable', 'events', 'arm', 'stop'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    exe = args.executable
    if exe.stat().st_size != debug.EXECUTABLE_SIZE or hashlib.sha256(exe.read_bytes()).hexdigest() != debug.EXECUTABLE_SHA256:
        raise RuntimeError('Unsupported original executable fingerprint')
    with args.events.open('x', buffering=1, encoding='utf-8') as output:
        CommonsObserver(output).run(exe, args.arm, args.stop)


if __name__ == '__main__':
    main()
