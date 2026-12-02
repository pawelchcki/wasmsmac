#!/usr/bin/env python3
"""Record twenty original Oak production turns and two private cadence saves."""

import argparse
from collections import Counter
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_city_growth_original as grew
from state_trace import workshop_t1180_role_apply_original as case
from ui.vision import VisionError

role, prior, dome, protected = case.role, case.prior, case.dome, case.protected
original, campaign, paint, require = case.original, case.campaign, case.paint, case.require
HERE = Path(__file__).resolve().parent
STEM = 'workshop-t1180-role-progress'
CASES = HERE / 'cases' / f'{STEM}.json'
DOCUMENT = HERE / f'{STEM}-contract.md'
BASE_ARCHIVE = HERE / 'observations' / f'smacx-gog-2.0-{case.STEM}.json'
START, END = 1181, 1201
CADENCES = (1191, 1201)
STOCKS = (*range(7, 40, 2), 1, 3, 5)


def fingerprint():
    digest = sha256((case.fingerprint() + grew.fingerprint()).encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, BASE_ARCHIVE):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def accepted(spec):
    suite, archive = read_json(case.CASES), read_json(BASE_ARCHIVE)
    accepted_case, = suite['cases']
    require(archive['repeat'] == 2 and archive['reference']['adapter_sha256'] == case.fingerprint() and
            (campaign.digest(BASE_ARCHIVE), accepted_case['input']['source_save_sha256']) ==
            (spec['base_archive_sha256'], spec['source_save_sha256']), 'Original progress needs the exact protected Apply archive')
    source_spec, setup = case.accepted(accepted_case['input'])
    return source_spec, setup, validate_observations(archive, suite)[accepted_case['id']]


def read_world(driver, vision):
    until = time.monotonic() + 8
    while True:
        raw = original.native(driver)
        try:
            return raw, prior.support.original_world(driver, vision.controller, raw)
        except ProtocolError as fault:
            if str(fault) != 'Original support world changed during native observation' or time.monotonic() >= until:
                raise
            time.sleep(.2)


def sample(driver, vision, identity):
    frame = vision.path / f'{identity}.png'
    driver.snapshot(frame)
    native, world = read_world(driver, vision)
    balances = dome.city.energy.balances(driver)
    oak, = (q for q in world['queues'] if q['owner'] == 1 and q['tile'] == [4, 38])
    require(oak['base_slot'] == 36, 'Original Oak slot identity changed; preserve the first new world')
    with closing(original.NativeMemory(driver)) as memory:
        address = memory.address(grew.BASE_TABLE + oak['base_slot'] * grew.BASE_STRIDE)
        city = grew.contract.decode_base(memory.read(address, grew.BASE_STRIDE))
    counts = Counter(unit['owner'] for unit in native['units'])
    actors = [row for row in native['units'] if row['owner'] == 1 and row['prototype_id'] == 74]
    row = {'id': identity, 'viewport_size': [1024, 768], 'native_turn': native['turn'],
           'modal': world['all_faction_diplomacy']['modal'], 'native_world_sha256': prior.typed_digest(prior.world_scope(world, balances)),
           'all_faction_energy': balances, 'faction_vehicle_counts': {f'player:{i}': counts[i] for i in range(1, 8)},
           'oak': oak, 'oak_resources': city, 'd74': actors, 'active_selection': world['active_selection']}
    campaign.write_json(vision.path / f'{identity}.private.json', {'observation': row, 'world': world})
    return row, world, prior.replay.screenshot(frame, vision)


def market_notice(image, vision):
    title = 'CHIEF ECONOMIST'
    elements = [paint.element('market-notice', 'dialog', title,
                              paint.bounds(image, (168, 251, 856, 548), {(73, 108, 61)}), 'painted-outline'),
                dome.glyph(image, vision, 'notice-title', (397, 260, 631, 282), paint.BLUE, title, 'market-notice')]
    for i, (box, text) in enumerate((((384, 289, 846, 312), 'CHAIRMAN YANG OF THE HIVE HAS LAUNCHED A PLAN TO CORNER THE'),
                                    ((384, 309, 846, 332), 'GLOBAL ENERGY MARKET. IF WE CANNOT CAPTURE THE HIVE HEADQUARTERS')), 1):
        elements.append(dome.glyph(image, vision, f'market-line-{i}', box, paint.BLUE, text, 'market-notice'))
    box = (384, 329, 846, 352)
    # The deadline digits had competing OCR reads in the original pilot.
    elements.append(paint.element('market-deadline', 'text', 'Market deadline line', paint.bounds(image, box, {paint.BLUE}),
                                 'glyph-pixels', 'market-notice'))
    elements.extend(dome.city.control(image, vision, 'ok', 'OK', (178, 419, 843, 445), (485, 422, 536, 441),
                                      parent='market-notice'))
    return elements


def completion_notice(image, vision):
    title = 'OPERATIONS DIRECTOR'
    area = (384, 289, 846, 312)
    line = paint.text(image, area, paint.BLUE, vision.vision).replace('(HIVE}', '(HIVE)')
    labels = ('SKY HYDROPONICS LAB', 'NESSUS MINING STATION', 'ORBITAL POWER TRANSMITTER')
    sunspots = 'SUNSPOT ACTIVITY HAS ENDED; OUR COMMUNICATIONS HAVE BEEN'
    require(line in {sunspots, *(f'MORGAN COLLECTIONS (HIVE) BUILDS {label}.' for label in labels)},
            'Original environmental or satellite notice differs')
    panel = paint.bounds(image, (168, 251, 856, 548), {(73, 108, 61)})
    items = [paint.element('completion-notice', 'dialog', title, panel, 'painted-outline'),
             dome.glyph(image, vision, 'notice-title', (397, 260, 631, 282), paint.BLUE, title, 'completion-notice'),
             paint.element('completion-text', 'text', line, paint.bounds(image, area, {paint.BLUE}),
                           'glyph-pixels', 'completion-notice')]
    if line == sunspots:
        items.append(dome.glyph(image, vision, 'communications-restored', (384, 309, 846, 332),
                                paint.BLUE, 'RESTORED.', 'completion-notice'))
    items.extend(dome.city.control(image, vision, 'ok', 'OK', (178, 419, 843, 445), (485, 422, 536, 441),
                                      parent='completion-notice'))
    return items


def do_turn(driver, vision, initial):
    row = dict(initial)
    current = row['native_turn']
    nominal = current + 1
    row['id'] = f'my{2100 + current}-turn-command'
    frame = vision.path / f'my{2100 + current}-preturn.png'
    # The settled applied route must actually expose Turn Complete before any input.
    campaign.opening.wait_turn_complete(driver, vision, frame)
    image = prior.replay.screenshot(frame, vision)
    items, _ = prior.probe.map_paint(image, vision, 2100 + current)
    camera = dome.former.free.source.rover.map_camera.camera(driver)
    width = vision.sealed['native']['map']['width']
    sites = {'capital': prior.CAPITAL, 'oak': prior.OAK}
    view = {'camera': camera, 'city_projection': {key: {'tile_xy': tile, 'tile_viewport_point':
            dome.known.flight.projection(tile, camera, width)} for key, tile in sites.items()}}
    require(row['active_selection'] == {'mode': 0, 'selected_native_slot': -1},
            'Original late replay has an active unit task at the turn boundary')
    row.update(view, locations=prior.prior.location_set(items))
    prior.attach_click(driver, row, 'turn-complete', [890, 584])
    deadline, previous = time.monotonic() + 85, None
    prompts = []
    previous_world = None
    while time.monotonic() < deadline:
        raw, native = read_world(driver, vision)
        state = (raw['turn'], native['all_faction_diplomacy']['modal'])
        require(state[0] <= nominal, 'Original exceeded the declared one-turn pilot')
        if state[0] == nominal and state[1] == 0 and state == previous and native == previous_world:
            time.sleep(.8)
            result, _, _ = sample(driver, vision, f'my{2100 + nominal}-settled')
            require((result['native_turn'], result['modal']) == (nominal, 0), 'Original settled round sample moved')
            return row, prompts, result
        if state[1] and state == previous:
            pending, _, notice = sample(driver, vision, f'my{2100 + nominal}-pending-{len(prompts)}')
            try:
                items = market_notice(notice, vision)
            except (ProtocolError, VisionError):
                try:
                    items, _ = dome.notice_view(notice, vision, 'riot')
                except (ProtocolError, VisionError):
                    items = completion_notice(notice, vision)
                    pending['locations'] = prior.prior.location_set(items)
                    prior.attach_click(driver, pending, 'ok')
                    prompts.append(pending)
                    previous = None
                    deadline = time.monotonic() + 85
                    continue
                pending['locations'] = prior.prior.location_set(items)
                prior.attach_click(driver, pending, 'proceed')
                prompts.append(pending)
                time.sleep(.65)
                focused, _, image = sample(driver, vision, f"{pending['id']}-proceed")
                require(focused['native_world_sha256'] == pending['native_world_sha256'] and
                        focused['modal'] == pending['modal'], 'Original riot focus unexpectedly changed the world')
                items, _ = dome.notice_view(image, vision, 'riot-proceed')
                focused['locations'] = prior.prior.location_set(items)
                prior.attach_click(driver, focused, 'ok')
                prompts.append(focused)
            else:
                pending['locations'] = prior.prior.location_set(items)
                prior.attach_click(driver, pending, 'ok')
                prompts.append(pending)
            previous = None
            continue
        previous, previous_world = state, native
        time.sleep(.7)
    sample(driver, vision, 'advance-await-timeout')
    raise ProtocolError(f'Original MY{2100 + nominal} did not settle')


def milestone_save(driver, vision, row, saved):
    row = dict(row)
    native_turn = row['native_turn']
    name = f'ROLE{native_turn - 1}.SAV'
    target = Path('/tmp/q') / name
    expect = {entry['filename']: entry['sha256'] for entry in saved}
    read_before = {path.name: campaign.digest(path) for path in target.parent.iterdir()}
    require(native_turn in (1191, 1201) and row['modal'] == 0 and not target.exists() and read_before == expect,
            'Original continuation Save requires the reached milestone and an isolated output directory')
    row['id'] = f'my{2100 + native_turn}-save-command'
    before_name = vision.path / f'milestone-{native_turn}-before-save.png'
    driver.snapshot(before_name)
    before = prior.replay.screenshot(before_name, vision)
    buttons, _ = prior.probe.map_paint(before, vision, 2100 + native_turn)
    row['locations'] = prior.prior.location_set(buttons)
    prior.attach_key(driver, row, 'save-game', 'ctrl+s')
    frame = vision.path / f'milestone-{native_turn}-save-opened.png'
    persistence = prior.prior.persistence
    persistence.wait_text(driver, vision, frame, persistence.TITLE_BOX, 'SAVE')
    opened = prior.replay.screenshot(frame, vision)
    outline = paint.outer_frame(opened, (320, 150, 705, 560))
    filename = r'Z:\tmp\q' + '\\' + name
    subprocess.run(['xdotool', 'type', '--clearmodifiers', '--delay', '80', '--', filename], env=driver.env,
                   stderr=driver.log, check=True, timeout=14)
    time.sleep(.45)
    typed = vision.path / f'milestone-{native_turn}-save-name.png'
    driver.snapshot(typed)
    image = prior.replay.screenshot(typed, vision)
    field = paint.bounds(image, (359, 473, 666, 498), {paint.BLUE})
    ink_region = (365, 481, 545, 493)
    try:
        text = paint.text(image, ink_region, paint.BLUE, vision.vision, compact=True)
    except VisionError:
        text = None
    # The unique writable alias and expected native filename establish the actual destination.
    require(filename.upper().endswith(name.upper()) and not target.exists(), 'Original private filename is already in use')
    items = [paint.element('save-dialog', 'dialog', 'Save', outline, 'contiguous-visible-frame'),
             dome.glyph(image, vision, 'save-title', (478, 162, 545, 178), paint.TEAL, 'SAVE', 'save-dialog'),
             paint.element('filename', 'field', 'Filename', field, 'painted-frame', 'save-dialog', focused=True),
             paint.element('filename-label', 'text', filename, paint.bounds(image, (365, 481, 545, 493), {paint.BLUE}),
                           'glyph-pixels', 'filename'), *paint.buttons(image, vision.vision, False)]
    dialog = {'id': f'my{2100 + native_turn}-save-dialog', 'viewport_size': [1024, 768], 'locations': prior.prior.location_set(items)}
    prior.attach_click(driver, dialog, 'ok')
    deadline, seen = time.monotonic() + 30, None
    while time.monotonic() < deadline:
        if target.is_file() and target.stat().st_size > 0:
            digest = campaign.digest(target)
            if seen == digest:
                actual = {path.name: campaign.digest(path) for path in target.parent.iterdir() if path != target}
                require(actual == expect, 'Original Save changed a prior cadence file or wrote an undeclared file')
                after, _, _ = sample(driver, vision, f'milestone-{native_turn}-saved-map')
                require(after['native_world_sha256'] == row['native_world_sha256'], 'Original Save changed the guarded settled world')
                target.chmod(0o400)
                result = {'filename': target.name, 'bytes': target.stat().st_size, 'sha256': digest,
                          'ocr_filename': text, 'dialog': dialog, 'after': after}
                campaign.write_json(vision.path / f'milestone-{native_turn}-save.private.json', result)
                return row, dialog, after, result
            seen = digest
        time.sleep(.5)
    raise ProtocolError('Original Save did not produce observable stable private bytes')


def capture(args, spec, directory):
    source_spec, setup_baseline, accepted_apply = accepted(spec)
    source, session, sealed = prior.sources(args.inputs, source_spec)
    require(shutil.disk_usage(tempfile.gettempdir()).free >= 4 * (2**30), 'Insufficient isolated original scratch')
    require(shutil.disk_usage(directory).free >= 4 * (2**30), 'Insufficient storage for protected original evidence')
    with ExitStack() as cleanup:
        setup = original.base.FactionVision()
        vision = prior.QuantumVision(directory, {**source_spec, 'recon_view_flags': [197, 197]}, sealed)
        cleanup.callback(setup.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        require(all(driver.metadata[key] == session[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')),
                'Actual installed original runtime differs from its source')
        isolation = protected.verify_wine_mapping(driver, source, source_spec)
        backups = dome.protect_saves(driver, source)
        game = driver.work / 'game'
        rules = next(path for path in game.iterdir() if path.name.casefold() == 'alphax.txt')
        require(campaign.digest(rules) == prior.prior.hive_trace.RULES_SHA, 'Original stock rules differ')
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.prior.pods.farm_resource_map(campaign.SITES)
        require(sha256(terrain).hexdigest() == session['map_sha256'], 'Original initial map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.prior.workshop.setup(driver, setup, vision, directory, 1)
        loaded = protected.load_read_only(driver, vision, directory, source, vision.turn)
        require(loaded == accepted_apply['load'] and isolation == accepted_apply['isolation'], 'Original protected Load route differs')
        vision.controller = campaign.Campaign(driver, vision, directory, backups)
        try:
            order = case.route(driver, vision, setup_baseline)
            require(order == {'registered_design': accepted_apply['registered_design'], 'offer': accepted_apply['offer'],
                              'offer_index': accepted_apply['offer_index']} and vision.trace == accepted_apply['trace'],
                    'Original measured same-year Apply/queue prefix differs')
            first, _, _ = sample(driver, vision, 'my3281-queued-map')
            require((first['native_turn'], first['modal'], first['oak']['project'], first['oak']['minerals']) == (START, 0, 74, 5),
                    'Original source no longer has the measured Oak order')
            trace, checkpoints, saved = [], [first], []
            for turn, stock in zip(range(START + 1, END + 1), STOCKS, strict=True):
                command, prompts, settled = do_turn(driver, vision, first)
                require((settled['native_turn'], settled['oak'], settled['d74'], settled['oak_resources']['mineral_surplus']) ==
                        (turn, {**first['oak'], 'minerals': stock}, [], 2) and
                        settled['faction_vehicle_counts'] == first['faction_vehicle_counts'] and
                        settled['all_faction_energy']['player:1'] == 0, 'Original Oak production or settled census differs')
                trace.extend((command, *prompts))
                checkpoints.append(settled)
                first = settled
                if turn in CADENCES:
                    save_command, dialog, after, receipt = milestone_save(driver, vision, settled, saved)
                    trace.extend((save_command, dialog))
                    saved.append(receipt)
                campaign.write_json(directory / 'rounds-in-progress.private.json', {'trace': trace, 'checkpoints': checkpoints})
        except (ProtocolError, VisionError):
            sample(driver, vision, 'pilot-stopped')
            raise
        require(protected.verify_wine_mapping(driver, source, source_spec) == isolation and list(backups.iterdir()) == [backups / source.name]
                and campaign.digest(source) == spec['source_save_sha256'], 'Original protected save inventory was changed')
        require(len(saved) == 2 and all(path.stat().st_mode & 0o777 == 0o400 for path in Path('/tmp/q').iterdir()),
                'Original owner-only cadence files are unavailable')
        milestones = [{'filename': item['filename'], 'bytes': item['bytes'], 'native_turn': item['after']['native_turn'],
                       'oak': item['after']['oak'], 'native_world_sha256': item['after']['native_world_sha256']}
                      for item in saved]
        metadata = dict(driver.metadata, source_save_sha256=spec['source_save_sha256'], map_sha256=session['map_sha256'],
                        original_rules_sha256=prior.prior.hive_trace.RULES_SHA, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256)
        output = {'load': loaded, 'isolation': isolation, 'applied_and_queued': order,
                  'replayed_checkpoints': [row['id'] for row in accepted_apply['trace']],
                  'trace': trace, 'settled': checkpoints, 'milestones': milestones}
        campaign.write_json(directory / 'completed-case.json', {'reference': metadata, 'output': output})
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{name}', required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    require(request == probe_request(read_json(CASES)), 'Undeclared protected TRACE1180 ordinary production case')
    declared, = request['cases']
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    require(not args.artifacts.stat().st_mode & 0o077, 'Original progress artifacts require owner-only permissions')
    start = fingerprint()
    directory = Path(tempfile.mkdtemp(prefix=declared['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, declared['input'], directory)
    require(fingerprint() == start, 'Original progress case changed during capture')
    write_response(dict(metadata, adapter_sha256=start, contract=declared['algorithm']),
                   [{'id': declared['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE1180 production replay failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
