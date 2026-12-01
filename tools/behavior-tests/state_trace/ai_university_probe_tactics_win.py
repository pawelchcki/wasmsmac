"""Observe the original University Probe's tactical entry and scoped native activity."""

import argparse
import hashlib
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

import ai_hive_probe_theft_win as theft


probe, turn = theft.probe, theft.turn
OWNER = 3
MAP_HALF_WIDTH = 0x0068FAF0
MAP_TILE_POINTER = 0x0094A30C
WATCH_TILE = (18, 64)
TILE_STRIDE = 44
VISIBILITY_OFFSET = 4


class UniversityProbeObserver(theft.TheftObserver):
    def arm(self, slot):
        unit = self.unit(slot)
        addresses = (probe.STATUS + probe.STRIDE + OWNER * 4, probe.STATUS + OWNER * probe.STRIDE + 4)
        status = [struct.unpack('<I', self.read(address, 4))[0] for address in addresses]
        owned = self.read(theft.OWNERSHIP_BYTE, 1)[0]
        if (self.word(turn.CURRENT_TURN) != 1 or self.read(0x00400000, 2) != b'MZ'
                or self.word(probe.UNIT_COUNT) != 8 or status != [24, 24]
                or owned not in (2, 10)
                or (unit['owner'], unit['prototype_id'], unit['x'], unit['y']) != (OWNER, 6, 19, 69)):
            raise RuntimeError('Original University Probe observer armed outside the declared tactics context')
        position = turn.UNIT_TABLE + slot * turn.UNIT_STRIDE
        x, y = WATCH_TILE
        width = self.word(MAP_HALF_WIDTH)
        array = self.word(MAP_TILE_POINTER)
        visibility = array + (width * y + x // 2) * TILE_STRIDE + VISIBILITY_OFFSET
        if not array or width != 20 or self.read(visibility, 1) != b'\x02':
            raise RuntimeError('Original University Probe watch tile lacks its declared Gaian-only visibility')
        self.visibility_watch = visibility if owned == 10 else None
        effect = self.visibility_watch if self.visibility_watch is not None else theft.OWNERSHIP_BYTE
        hooks = (probe.PROBE, position, effect, probe.VEH_KILL, 0, theft.WATCHES)
        turn.ensure(self.api.SuspendThread(self.info.thread) != 0xFFFFFFFF)
        try:
            self.previous_registers = self.registers(self.context())
            self.replace_registers(hooks)
            actual = self.registers(self.context())
            if actual[:4] != hooks[:4] or actual[5] != theft.WATCHES:
                raise RuntimeError('Original University Probe watchpoints failed hardware readback')
        finally:
            turn.ensure(self.api.ResumeThread(self.info.thread) != 0xFFFFFFFF)
        self.unit_position = position
        self.slot = slot
        self.emit('ready')


    def observe_hit(self):
        ctx = self.context()
        if ctx.Dr6 & 15 != 4 or self.visibility_watch is None:
            super().observe_hit()
            return
        self.emit('world-map-visibility-write', tile=list(WATCH_TILE),
                  visibility_mask=self.read(self.visibility_watch, 1)[0], turn=self.word(turn.CURRENT_TURN),
                  active=self.word(turn.ACTIVE_FACTION), unit_count=self.word(probe.UNIT_COUNT),
                  centauri_ecology_owner_mask=self.read(theft.OWNERSHIP_BYTE, 1)[0], actor=self.unit(self.slot))
        ctx.EFlags |= turn.RESUME_FLAG
        ctx.Dr6 = 0
        ctx.flags = turn.CONTEXT_CONTROL_DEBUG
        turn.ensure(self.api.Wow64SetThreadContext(self.info.thread, turn.c.byref(ctx)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('executable', 'events', 'arm', 'stop'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    if (args.executable.stat().st_size != turn.EXECUTABLE_SIZE
            or hashlib.sha256(args.executable.read_bytes()).hexdigest() != turn.EXECUTABLE_SHA256):
        raise RuntimeError('Unsupported original executable fingerprint')
    with args.events.open('x', buffering=1, encoding='utf-8') as log:
        UniversityProbeObserver(log).run(args.executable, args.arm, args.stop)


if __name__ == '__main__':
    main()
