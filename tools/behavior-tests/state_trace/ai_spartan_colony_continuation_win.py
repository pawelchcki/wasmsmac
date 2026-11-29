"""Observe original movement and founding by the same Spartan Colony Pod."""

import argparse
import hashlib
from pathlib import Path
import struct
import sys

SOURCE = Path(__file__).resolve()
sys.path[:0] = [str(SOURCE.parent), str(SOURCE.parents[1])]
import ai_spartan_colony_completion_win as prior
import ai_rival_founding_win as founding

debug, production, movement = prior.debug, prior.production, prior.prior.movement
OWNER, SLOT, HOME = 5, 18, 4
PREFIX_END = prior.END
FIRST = PREFIX_END + 1


class SpartanContinuationObserver(prior.CompletionObserver):
    def __init__(self, output):
        super().__init__(output)
        self.follow = False
        self.pending = {}
        self.consumed = False
        self.slot = SLOT

    def arm(self, request):
        self.check_call(movement.ENEMY_VEHICLE_RETURN, movement.ENEMY_VEHICLE)
        self.check_call(0x004C9875, founding.BASE_INIT)
        self.check_call(0x004C993B, founding.VEH_KILL)
        super().arm(request)

    def end(self, ctx, index, turn, active):
        super().end(ctx, index, turn, active)
        if (index, turn, active) == (0, PREFIX_END, OWNER):
            if self.frames or self.pending or self.follow:
                raise RuntimeError('Original Spartan founding observer lost its clean production handoff')
            self.actor(SLOT)
            self.follow = True
            ctx.Dr0, ctx.Dr1, ctx.Dr2, ctx.Dr3 = (
                movement.ENEMY_VEHICLE, founding.ACTION_BUILD, founding.BASE_INIT, founding.VEH_KILL)

    def unit(self, slot):
        if not 0 <= slot < self.word(founding.UNIT_COUNT):
            raise RuntimeError('Original Spartan founding lost a live vehicle slot')
        data = self.read(debug.UNIT_TABLE + slot * debug.UNIT_STRIDE, debug.UNIT_STRIDE)
        x, y = struct.unpack_from('<hh', data)
        return dict(slot=slot, owner=data[debug.UNIT_OWNER_OFFSET], prototype_id=struct.unpack_from('<h', data, 10)[0],
                    home_native_slot=struct.unpack_from('<h', data, 46)[0], tile=[x, y], order_code=data[17],
                    movement_spent_thirds=data[40], damage=data[16])

    def actor(self, slot):
        actor = self.unit(slot)
        if (slot, actor['owner'], actor['prototype_id'], actor['home_native_slot']) != (self.slot, OWNER, 0, HOME):
            raise RuntimeError('Original Spartan founding pod identity or home changed')
        return actor

    def common(self):
        return dict(turn=self.word(debug.CURRENT_TURN), active=self.word(debug.ACTIVE_FACTION),
                    base_count=self.word(founding.BASE_COUNT), unit_count=self.word(founding.UNIT_COUNT))

    def remember(self, ctx, index, instruction, common, begin, fields):
        caller = self.word(ctx.Esp)
        self.check_call(caller, instruction)
        self.pending[index] = (caller, ctx.Esp + 4, common, fields)
        self.register(ctx, index, caller)
        self.emit(begin, **common, **fields)

    def start(self, ctx, index, common):
        if not FIRST <= common['turn'] <= 36 or self.consumed:
            return
        if index == 2:
            if 1 not in self.pending:
                return
            owner, x, y = struct.unpack('<iii', self.read(ctx.Esp + 4, 12))
            actor = self.pending[1][3]['actor']
            if (owner, [x, y]) != (OWNER, actor['tile']):
                raise RuntimeError('Original Spartan base allocator differs from its actual founder and tile')
            self.remember(ctx, index, founding.BASE_INIT, common, 'base-create-entry', dict(owner=owner, tile=[x, y]))
            return
        slot = self.word(ctx.Esp + 4)
        if index == 3:
            if slot > self.slot:
                return
            target = self.actor(self.slot)
            if slot == self.slot:
                self.remember(ctx, index, founding.VEH_KILL, common, 'pod-remove-entry', dict(actor=target))
            else:
                self.remember(ctx, index, founding.VEH_KILL, common, 'pod-compaction-entry',
                              dict(actor=target, removed_actor=self.unit(slot)))
            return
        if slot != self.slot:
            return
        actor = self.actor(slot)
        choices = {
            0: (movement.ENEMY_VEHICLE, 'pod-action-entry'),
            1: (founding.ACTION_BUILD, 'colony-build-entry'),
        }
        instruction, event = choices[index]
        if common['active'] != OWNER:
            raise RuntimeError('Original Spartan unit action is outside the ordinary rival turn')
        if index == 0 and self.word(ctx.Esp) != movement.ENEMY_VEHICLE_RETURN:
            return
        self.remember(ctx, index, instruction, common, event, dict(actor=actor))

    def native_base(self, result):
        if not 0 <= result < self.word(founding.BASE_COUNT):
            raise RuntimeError('Original Spartan founding received an invalid new base slot')
        data = self.read(production.BASE_TABLE + result * production.BASE_STRIDE, production.BASE_STRIDE)
        x, y = struct.unpack_from('<hh', data)
        return dict(slot=result, owner=data[4], population=data[6], tile=[x, y])

    def finish_follow(self, ctx, index, common):
        caller, stack, before, fields = self.pending.pop(index)
        if (ctx.Eip, ctx.Esp, common['turn'], common['active']) != (caller, stack, before['turn'], before['active']):
            raise RuntimeError('Original Spartan founding lost an actual return frame')
        result = debug.c.c_int32(ctx.Eax).value
        if index == 0:
            instruction, event = movement.ENEMY_VEHICLE, 'pod-action-return'
            fields = dict(actor=None if self.consumed else self.actor(self.slot), result=result)
        elif index == 1:
            instruction, event = founding.ACTION_BUILD, 'colony-build-return'
            fields = dict(result=result, pod_consumed=self.consumed)
        elif index == 2:
            instruction, event = founding.BASE_INIT, 'base-create-return'
            base = self.native_base(result)
            if (base['owner'], base['tile']) != (fields['owner'], fields['tile']):
                raise RuntimeError('Original Spartan new base lost the founder or placement')
            fields = dict(base=base)
        else:
            instruction = founding.VEH_KILL
            if common['unit_count'] != before['unit_count'] - 1:
                raise RuntimeError('Original Spartan deletion return did not reduce the vehicle count exactly once')
            if 'removed_actor' in fields:
                event = 'pod-compaction-return'
                self.slot -= 1
                updated = self.actor(self.slot)
                if updated != dict(fields['actor'], slot=self.slot):
                    raise RuntimeError('Original Spartan compaction lost the exact adjacent slot identity')
                fields = dict(actor=updated, removed_slot=fields['removed_actor']['slot'])
            else:
                event = 'pod-remove-return'
                self.consumed = True
                fields = dict(actor_removed=True)
        self.register(ctx, index, instruction)
        self.emit(event, **common, **fields)

    def observe_hit(self):
        if not self.follow:
            return super().observe_hit()
        ctx = self.context()
        hit = ctx.Dr6 & 15
        if hit not in (1, 2, 4, 8):
            raise RuntimeError('Original Spartan founding received competing hardware edges')
        index = hit.bit_length() - 1
        common = self.common()
        if index in self.pending:
            self.finish_follow(ctx, index, common)
        else:
            self.start(ctx, index, common)
        ctx.EFlags |= debug.RESUME_FLAG
        ctx.Dr6 = 0
        ctx.flags = debug.CONTEXT_CONTROL_DEBUG
        debug.ensure(self.api.Wow64SetThreadContext(self.info.thread, debug.c.byref(ctx)))

    def restore(self):
        if self.pending:
            raise RuntimeError('Original Spartan founding trace ended inside a watched action')
        super().restore()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('executable', 'events', 'arm', 'stop'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    exe = args.executable
    if exe.stat().st_size != debug.EXECUTABLE_SIZE or hashlib.sha256(exe.read_bytes()).hexdigest() != debug.EXECUTABLE_SHA256:
        raise RuntimeError('Unsupported original Spartan founding executable')
    with args.events.open('x', buffering=1, encoding='utf-8') as output:
        SpartanContinuationObserver(output).run(exe, args.arm, args.stop)


if __name__ == '__main__':
    main()
