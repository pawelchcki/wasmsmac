"""Declare and verify the scoped original Pirates sea-encounter input."""

from copy import deepcopy
import os
from pathlib import Path
import signal
import struct

from protocol import ProtocolError
from state_trace import ai_hive_probe_theft_original as placement
from state_trace import ai_rival_attack_original as attack
from state_trace import original, world_locations_original as locations


ROSTER = {'slot': 7, 'before': 'PEACE', 'after': 'PIRATES'}
TURN, HULL, DAMAGE = 2, 22, 9
ORIGIN, TARGET, PIRATE = (13, 53), (1, 75), (2, 76)
RELATION_FLAGS = 24


def stage(driver, raw):
    gaian, pirate = raw['units'][0], raw['units'][6]
    if ((raw['turn'], len(raw['units']), len(raw['bases'])) != (TURN, 7, 8)
            or (gaian['owner'], gaian['runtime_id'], gaian['x'], gaian['y'], gaian['prototype_id'],
                gaian['order_code'], gaian['damage']) != (1, 0, *ORIGIN, 2, 2, 0)
            or (pirate['owner'], pirate['runtime_id'], pirate['x'], pirate['y'], pirate['prototype_id'],
                pirate['damage']) != (7, 6, *PIRATE, HULL, 0)):
        raise ProtocolError('Original Pirates encounter did not start at the verified MY2102 actor boundary')
    expected = deepcopy(raw)
    expected['units'][0].update(x=TARGET[0], y=TARGET[1], prototype_id=HULL,
                                prototype_name=pirate['prototype_name'], damage=DAMAGE)

    memory = original.NativeMemory(driver)
    process = Path(memory.file.name).parent
    pid = int(process.name)
    try:
        table = memory.image_word(locations.MAP_TILE_POINTER)
        columns = raw['map']['width'] // 2

        def tile_address(tile):
            x, y = tile
            return table + locations.MAP_RECORD_BYTES * (y * columns + x // 2)

        start, destination = tile_address(ORIGIN), tile_address(TARGET)
        with Path(memory.file.name).open('r+b', buffering=0) as writer:
            os.kill(pid, signal.SIGSTOP)
            try:
                placement.wait_private_stop(process)

                def put(where, data):
                    memory.read(where, len(data))
                    if os.pwrite(writer.fileno(), data, where) != len(data) or memory.read(where, len(data)) != data:
                        raise ProtocolError('Original Pirates encounter input failed exact native readback')

                origin = memory.read(start, locations.MAP_RECORD_BYTES)
                target = memory.read(destination, locations.MAP_RECORD_BYTES)
                if (origin[8] & 3 != 3 or target[8] & 3 or target[0] >> 5 != 2 or not target[4] & (1 << 7)):
                    raise ProtocolError('Original encounter did not have an empty Pirates-visible shelf tile and occupied origin')
                tiles = locations.tiles_at_checkpoint(driver, raw['map'])['tiles']
                by_point = {tuple(row[1:3]): row for row in tiles}
                by_point[ORIGIN][9] &= ~locations.VEHICLE_PRESENT
                by_point[TARGET][8] = 1
                by_point[TARGET][9] |= locations.VEHICLE_PRESENT
                put(start + 8, struct.pack('<I', memory.word(start + 8) & ~locations.VEHICLE_PRESENT))
                put(destination + 8, struct.pack('<I', memory.word(destination + 8) | locations.VEHICLE_PRESENT))
                put(destination + 2, bytes([(target[2] & 0xF0) | 1]))
                unit = memory.address(attack.units.UNIT_TABLE)
                put(unit, struct.pack('<hh', *TARGET))
                put(unit + 10, struct.pack('<h', HULL))
                put(unit + 16, bytes([DAMAGE]))
                before = attack.relations(memory)
                after = dict(before)
                for owner, peer in ((1, 7), (7, 1)):
                    changed = before[owner, peer] | RELATION_FLAGS
                    put(attack.relation_address(memory, owner, peer), struct.pack('<I', changed))
                    after[owner, peer] = changed
                if attack.relations(memory) != after:
                    raise ProtocolError('Original naval encounter changed additional relationship fields')
                if locations.tiles_at_checkpoint(driver, raw['map'])['tiles'] != tiles:
                    raise ProtocolError('Original naval encounter changed an unrelated tile field')
            finally:
                os.kill(pid, signal.SIGCONT)
    finally:
        memory.close()
    current = original.native(driver)
    if current != expected:
        raise ProtocolError('Original naval encounter changed additional units, cities or factions')
    return current
