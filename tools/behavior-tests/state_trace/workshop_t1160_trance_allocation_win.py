"""Observe the original Oak project, mineral boundary and allocator return."""
import argparse
import ctypes as c
from hashlib import sha256
from pathlib import Path
import struct
import sys


sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import ai_base_decisions_win as base
import ai_morgan_rollover_win as morgan
import ai_rival_movement_win as move
import ai_spartan_colony_population_win as population
import ai_spartan_completion_gate_win as gate
import ai_turn_order_win as debug

allocation = morgan.allocator
OWNER, CITY, TARGET, SITE, FIRST, LAST = 1, 36, 72, [4, 38], 1161, 1163
HIVE, HIVE_CITY, HIVE_DESIGN, HIVE_SITE = 2, 0, 162, [1, 3]


class Observer(base.ProductionObserver):
    def arm(self, slot):
        if slot != CITY or self.word(debug.CURRENT_TURN) != FIRST or self.read(0x00400000, 2) != b'MZ':
            raise RuntimeError('Original Oak observer armed outside the declared reload')
        raw = self.read(base.BASE_TABLE + slot * base.BASE_STRIDE, 84)
        city = (list(struct.unpack_from('<hh',raw)),raw[4],struct.unpack_from('<i',raw,80)[0])
        if city != (SITE,OWNER,TARGET):
            raise RuntimeError('Original Oak observer armed on a different city or project')
        for returned,target in ((base.PRODUCTION_RETURN,base.PRODUCTION_ENTRY),(allocation.CREATE_RETURN,allocation.CREATE)):
            self.check_call(returned,target)
        for address,guard in ((population.MINERAL_COMPARE,population.COMPARE_BYTES),
                              (gate.DEBIT,bytes.fromhex(gate.GUARD_BYTES[gate.DEBIT]))):
            if self.read(address,len(guard))!=guard:
                raise RuntimeError('Original Oak observer lost a verified mineral edge')
        hooks = (base.PRODUCTION_ENTRY, 0, 0, allocation.CREATE, 0, 0x41)
        debug.ensure(self.api.SuspendThread(self.info.thread)!=0xffffffff)
        try:
            self.previous_registers=self.registers(self.context())
            self.replace_registers(hooks)
            actual=self.registers(self.context())
            if actual[:4]!=hooks[:4] or actual[5]!=hooks[5]:
                raise RuntimeError('Original Oak hardware watchpoints failed their readback')
        finally:
            debug.ensure(self.api.ResumeThread(self.info.thread)!=0xffffffff)
        self.unit_position=True
        self.production_call=None
        self.allocator_frame=None
        self.hive_frame=None
        self.emit('ready')

    def restore(self):
        if any(frame is not None for frame in (self.production_call, self.allocator_frame, self.hive_frame)):
            raise RuntimeError('Original Oak observer ended inside an active call')
        debug.Observer.restore(self)

    def city(self):
        result=self.base_state(CITY,require_current=True)
        if (result['owner'],[result['x'],result['y']])!=(OWNER,SITE):
            raise RuntimeError('Original Oak production invocation lost its city identity')
        return {**result,'city_slot':CITY,'unit_count':self.word(move.UNIT_COUNT)}

    def hive_city(self):
        city = self.base_state(HIVE_CITY, require_current=True)
        if (city['owner'], city['x'], city['y'], city['project_id']) != (HIVE, *HIVE_SITE, HIVE_DESIGN):
            raise RuntimeError('Original Hive allocator lost its local city identity')
        return {**city, 'city_slot': HIVE_CITY, 'unit_count': self.word(move.UNIT_COUNT)}

    def actor(self, slot):
        native=self.read(debug.UNIT_TABLE+slot*debug.UNIT_STRIDE, debug.UNIT_STRIDE)
        return {'slot':slot,'tile':list(struct.unpack_from('<hh',native)),
                'design':struct.unpack_from('<h',native,10)[0], 'owner':native[14],
                'home':struct.unpack_from('<h',native,46)[0], 'movement_spent':native[40],
                'order':native[17], 'damage':native[16], 'work':native[37]}

    def observe_hit(self):
        ctx=self.context()
        hit=ctx.Dr6&15
        turn=self.word(debug.CURRENT_TURN)
        if hit==1 and ctx.Eip==base.PRODUCTION_ENTRY:
            if (self.word(base.CURRENT_BASE_ID)==CITY and self.word(debug.ACTIVE_FACTION)==OWNER
                    and FIRST<=turn<=LAST and self.word(ctx.Esp)==base.PRODUCTION_RETURN):
                info=self.city()
                if info['project_id']==TARGET:
                    self.production_call=ctx.Esp+4
                    self.emit('oak-production-entry',**info)
                    ctx.Dr0,ctx.Dr1,ctx.Dr2,ctx.Dr3,ctx.Dr7 = (
                        base.PRODUCTION_RETURN, population.MINERAL_COMPARE, allocation.CREATE, 0, 0x15)
        elif hit==1 and ctx.Eip==base.PRODUCTION_RETURN:
            if (self.production_call,self.allocator_frame)!=(ctx.Esp,None):
                raise RuntimeError('Original Oak production did not match its saved stack')
            self.emit('oak-production-return',result=c.c_int32(ctx.Eax).value,**self.city())
            self.production_call=None
            ctx.Dr0,ctx.Dr1,ctx.Dr2,ctx.Dr3,ctx.Dr7 = base.PRODUCTION_ENTRY, 0, 0, allocation.CREATE, 0x41
        elif hit==2 and ctx.Eip in (population.MINERAL_COMPARE,gate.DEBIT):
            if self.production_call is None or ctx.Ecx!=self.word(base.CURRENT_BASE_POINTER) or not 0<ctx.Edi<2000:
                raise RuntimeError('Original Oak mineral operands did not match their production frame')
            info=self.city()
            if ctx.Eip==population.MINERAL_COMPARE:
                self.emit('oak-mineral-compare',required=ctx.Edi,**info)
                if info['minerals']>=ctx.Edi:
                    ctx.Dr1=gate.DEBIT
            else:
                self.emit('oak-mineral-debit-entry',required=ctx.Edi,**info)
                ctx.Dr1=population.MINERAL_COMPARE
        elif hit==4 and ctx.Eip==allocation.CREATE:
            raw=struct.unpack('<Iiiii',self.read(ctx.Esp,20))
            if raw==(allocation.CREATE_RETURN,TARGET,OWNER,*SITE):
                if self.production_call is None or self.allocator_frame is not None:
                    raise RuntimeError('Original Oak allocator lacked its production caller')
                self.allocator_frame=ctx.Esp+4
                self.emit('oak-allocation-entry',requested_design=TARGET,requested_tile=SITE,**self.city())
                ctx.Dr2=allocation.CREATE_RETURN
        elif hit==4 and ctx.Eip==allocation.CREATE_RETURN:
            if self.allocator_frame!=ctx.Esp:
                raise RuntimeError('Original Oak allocator did not match its saved stack')
            result=c.c_int32(ctx.Eax).value
            info=self.city()
            actor=self.actor(result) if 0<=result<info['unit_count'] else None
            self.emit('oak-allocation-return',result=result,actor=actor,**info)
            self.allocator_frame=None
            ctx.Dr2=allocation.CREATE
        elif hit == 8 and ctx.Eip == allocation.CREATE:
            raw = struct.unpack('<Iiiii', self.read(ctx.Esp, 20))
            if (raw == (allocation.CREATE_RETURN, HIVE_DESIGN, HIVE, *HIVE_SITE) and
                    self.word(base.CURRENT_BASE_ID) == HIVE_CITY and self.word(debug.ACTIVE_FACTION) == HIVE and
                    FIRST <= turn <= LAST):
                self.hive_frame = ctx.Esp + 4
                self.emit('hive-allocation-entry', requested_design=HIVE_DESIGN, requested_tile=HIVE_SITE, **self.hive_city())
                ctx.Dr3 = allocation.CREATE_RETURN
        elif hit == 8 and ctx.Eip == allocation.CREATE_RETURN:
            if self.hive_frame != ctx.Esp:
                raise RuntimeError('Original Hive allocator did not match its saved stack')
            result = c.c_int32(ctx.Eax).value
            info = self.hive_city()
            actor = self.actor(result) if 0 <= result < info['unit_count'] else None
            self.emit('hive-allocation-return', result=result, actor=actor, **info)
            self.hive_frame = None
            ctx.Dr3 = allocation.CREATE
        else:
            raise RuntimeError(f'Original Oak observer got unrecognized hardware event {hit}')
        ctx.Dr6=0
        ctx.EFlags|=debug.RESUME_FLAG
        ctx.flags=debug.CONTEXT_CONTROL_DEBUG
        debug.ensure(self.api.Wow64SetThreadContext(self.info.thread,c.byref(ctx)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('executable', 'events', 'arm', 'stop'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    executable = args.executable
    if (executable.stat().st_size != debug.EXECUTABLE_SIZE or
            sha256(executable.read_bytes()).hexdigest() != debug.EXECUTABLE_SHA256):
        raise RuntimeError('Unsupported original Oak executable fingerprint')
    with args.events.open('x', buffering=1, encoding='utf-8') as stream:
        Observer(stream).run(executable, args.arm, args.stop)


if __name__ == '__main__':
    main()
