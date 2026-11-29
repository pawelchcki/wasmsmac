"""Read original Pirates vehicle actions following the verified cargo delivery."""

import argparse
import hashlib
from pathlib import Path
import struct
import sys

SOURCE = Path(__file__).resolve()
sys.path[:0] = [str(SOURCE.parent), str(SOURCE.parents[1])]
import ai_pirate_boarded_win as boarded

prior, turn, movement = boarded.prior, boarded.turn, boarded.movement


class ContinuationObserver(boarded.BoardedObserver):
    def vehicle_edge(self, ctx, common):
        if common['turn'] == 4:
            return super().vehicle_edge(ctx, common)
        if ctx.Eip == movement.ENEMY_VEHICLE:
            returned, slot = struct.unpack('<Ii', self.read(ctx.Esp, 8))
            if slot not in (prior.SCOUT, prior.SHIP):
                return
            if (self.pending is not None or returned != movement.ENEMY_VEHICLE_RETURN
                    or common['active'] != prior.PIRATES or not 5 <= common['turn'] <= 6):
                raise RuntimeError('Original Pirates continuation action missed its owner, turn or caller')
            self.pending = (ctx.Esp + 4, slot)
            self.emit('unit-action-entry', slot=slot, actors=self.pair(), **common)
            ctx.Dr1 = returned
        elif self.pending is not None and (ctx.Eip, ctx.Esp) == (movement.ENEMY_VEHICLE_RETURN, self.pending[0]):
            self.emit('unit-action-return', slot=self.pending[1], actors=self.pair(), result=int(ctx.Eax), **common)
            self.pending = None
            ctx.Dr1 = movement.ENEMY_VEHICLE
        else:
            raise RuntimeError('Original Pirates continuation action missed its native return')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('executable', 'events', 'arm', 'stop'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    exe = args.executable
    if exe.stat().st_size != turn.EXECUTABLE_SIZE or hashlib.sha256(exe.read_bytes()).hexdigest() != turn.EXECUTABLE_SHA256:
        raise RuntimeError('Unsupported original Pirates continuation executable')
    with args.events.open('x', buffering=1, encoding='utf-8') as output:
        ContinuationObserver(output).run(exe, args.arm, args.stop)


if __name__ == '__main__':
    main()
