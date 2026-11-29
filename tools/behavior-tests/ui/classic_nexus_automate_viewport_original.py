#!/usr/bin/env python3
"""Measure the original Classic Nexus Automate Units and Cancel Orders at 800×600."""

import argparse
from collections import Counter
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import struct
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_group_go_turn_viewport_original as travel
from ui import classic_nexus_cancel_orders_viewport_original as nexus


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-nexus-automate-viewport.json'
MAP = nexus.group.prior.MAP
CLASSIC, startup, baseline = nexus.CLASSIC, nexus.startup, nexus.group.prior.baseline
native = nexus.group.native
ROVERS = (2, 6, 7)
ALERT_BIT = 0x200
TILES = ((28, 22), (26, 20), (23, 21), (26, 14))


def fingerprint():
    digest = sha256(nexus.fingerprint().encode() + baseline.fingerprint().encode())
    for path in (Path(__file__), CASES, MAP, Path(travel.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def actor_records(driver, world):
    with closing(native.ClassicMemory(driver)) as memory:
        if memory.word(native.UNIT_COUNT) != len(world['units']):
            raise ProtocolError('Original Classic Nexus actor count differs during record read')
        records = []
        for unit in world['units']:
            slot = unit['slot']
            row = memory.image(native.UNIT_TABLE + slot * native.UNIT_STRIDE, native.UNIT_STRIDE)
            if (slot, *struct.unpack_from('<hh', row), row[17], row[40]) != (
                len(records), unit['x'], unit['y'], unit['order'], unit['moves_spent']
            ):
                raise ProtocolError('Original Classic Nexus actor fields differ during record read')
            records.append(row)
    return records


def state_word(row):
    return struct.unpack_from('<I', row, 4)[0]


def set_alert(record):
    with_alert = bytearray(record)
    struct.pack_into('<I', with_alert, 4, state_word(record) | ALERT_BIT)
    return bytes(with_alert)


def original_rovers(world):
    result = tuple(row['slot'] for row in world['units']
                   if row['owner'] == 5 and row['prototype_name'] == 'Unity Rover')
    if result != ROVERS:
        raise ProtocolError('Original Classic Nexus requires the three stock owned Unity Rovers')
    return result


def route(driver, ocr, folder, initial, hq_index):
    source, = validate_observations(read_json(MAP), read_json(CLASSIC.original_map.CASES)).values()
    loaded = next(stage for stage in source['trace'] if stage['id'] == 'map-loaded')
    if loaded['world'] != initial:
        raise ProtocolError('Original Classic Nexus automation requires the frozen Conquer load')
    selection = original_rovers(initial)
    initial_records, automated_records, original_paths = None, None, None
    trace = []

    def observe(stage, reader, *args, automated=False):
        nonlocal initial_records, automated_records, original_paths
        locations = startup.settled(driver, ocr, folder, stage, reader, ocr, *args)
        world = CLASSIC.saved.scenario.state(driver)
        (folder / f'{stage}-private-world.json').write_text(canonical(world) + '\n')
        if world != initial:
            raise ProtocolError(f'Original Classic Nexus world changed at {stage}')
        records = actor_records(driver, world)
        (folder / f'{stage}-private-actors.bin').write_bytes(b''.join(records))
        if initial_records is None:
            initial_records = records
            if any(state_word(row) & ALERT_BIT for row in initial_records):
                raise ProtocolError('Original Classic Nexus already had a stock actor on alert')
            automated_records = [set_alert(row) if slot in selection else row
                                 for slot, row in enumerate(initial_records)]
        if records != (automated_records if automated else initial_records):
            raise ProtocolError(f'Original Classic Nexus actor byte delta differs at {stage}')
        waypoints, tiles = travel.native_observe(driver, world, TILES)
        if original_paths is None:
            original_paths = waypoints
        if original_paths != waypoints:
            raise ProtocolError(f'Original Classic Nexus unexpectedly changes waypoints at {stage}')
        states = [{'slot': slot, 'state_word': state_word(row), 'alert_bit_0x200': bool(state_word(row) & ALERT_BIT)}
                  for slot, row in enumerate(records)]
        trace.append({'id': stage, 'locations': locations, 'world': world, 'waypoints': waypoints, 'tiles': tiles,
                      'actor_states': states})
        return locations

    def click(view, key):
        element, = (entry for entry in view['elements'] if entry['id'] == key)
        startup.click(driver, element['bounds'])

    start = observe('stock-map', baseline.map_view, False)
    accepted = loaded['locations']['elements']
    if start['elements'][:len(accepted)] != accepted:
        raise ProtocolError('Original Classic Nexus load paint differs from Conquer')
    click(start, 'menu')
    menu = observe('menu-headings', lambda image, _ocr: nexus.nexus.classic.read_menu(image, False))
    heading, = (entry for entry in menu['headers'] if entry['label'] == 'HQ')
    startup.click(driver, heading['bounds'])
    hq = observe('headquarters', nexus.nexus.read_hq, hq_index)
    startup.click(driver, hq['child']['rows'][hq_index]['bounds'])
    opened = observe('nexus-open', nexus.report, 'all', None)
    counts = {entry['design']: entry['active'] for entry in opened['rows']}
    own = Counter(unit['prototype_name'].upper() for unit in initial['units'] if unit['owner'] == 5)
    if counts != own:
        raise ProtocolError('Original Spartan Nexus active rows differ from the complete owned actor roster')
    rover, = (entry for entry in opened['rows'] if entry['design'] == 'UNITY ROVER')
    startup.click(driver, rover['bounds'])
    selected = observe('unity-rover-selected', nexus.report, 'all', 'UNITY ROVER')
    click(selected, 'automate-units')
    alerted = observe('automate-unity-rovers', nexus.report, 'all', 'UNITY ROVER', automated=True)
    click(alerted, 'automate-units')
    repeated = observe('automate-repeated', nexus.report, 'all', 'UNITY ROVER', automated=True)
    click(repeated, 'cancel-orders')
    canceled = observe('rover-automation-cleared', nexus.report, 'all', 'UNITY ROVER')
    if not selected == alerted == repeated == canceled:
        raise ProtocolError('Original Spartan Nexus selection or layout differs during automation')
    click(canceled, 'close')
    restored = observe('stock-map-restored', baseline.map_view, False)
    elements = [
        {**entry, 'bounds': [656, 472, 715, 502]} if entry['id'] == 'minimap-water' else entry
        for entry in start['elements']
    ]
    if restored != {**start, 'elements': elements}:
        raise ProtocolError('Original Classic Nexus returned to a different measured map')
    return trace


def capture(args, folder, spec):
    origin, target = folder / 'source', folder / 'compact'
    origin.mkdir()
    target.mkdir()
    with ExitStack() as close:
        ocr = close.enter_context(closing(CLASSIC.controls.vision.MenuVision()))
        save, stages, count, source = CLASSIC.source_save.source_capture(args, ocr, origin, spec)
        driver = close.enter_context(closing(CLASSIC.viewport.classic_800(args.assets, args.wine, target)))
        copied = driver.executable.parent / 'saves' / CLASSIC.original_map.FILE
        if copied.exists():
            raise ProtocolError('Original Classic Nexus save destination already exists')
        copied.parent.mkdir(exist_ok=True)
        shutil.copyfile(save, copied)
        startup.load_conquer(driver, ocr, target)
        trace = route(driver, ocr, target, stages[-1]['world'], spec['hq_index'])
        if save.read_bytes() != copied.read_bytes():
            raise ProtocolError('Original Classic Nexus changed the private source save')
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return metadata, {
        'space': nexus.group.vehicle.stock.spatial.VIEWPORT_SPACE, 'size': list(startup.SIZE),
        'source': {
            'case': spec['source_case'], 'launch_checkpoints': count, 'save_checkpoints': len(stages),
            'loaded_map_observation_sha256': sha256(MAP.read_bytes()).hexdigest(),
            'executable_sha256': source['executable_sha256'], 'bytes_preserved': True,
        },
        'raw_actor_guard': {'record_bytes': native.UNIT_STRIDE, 'state_word_offset_bytes': 4,
                            'changed_bit': ALERT_BIT, 'activated_slots': list(ROVERS)},
        'trace': trace,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    cases = read_json(CASES)
    if load_request() != probe_request(cases):
        raise ProtocolError('Expected the original Classic Nexus Automate Units case')
    case, = cases['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-nexus-automate-800-', dir=args.artifacts))
    metadata, result = capture(args, folder, case['input'])
    if fingerprint() != before:
        raise ProtocolError('Original Classic Nexus recorder changed during capture')
    (folder / 'normalized-observations.json').write_text(canonical(result) + '\n')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': result}])


if __name__ == '__main__':
    main()
