#!/usr/bin/env python3
"""Continue the original retirement, play one turn, and perform an original save."""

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

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_mandatory_retirement_replay_original as retirement
from state_trace import ai_retirement_continuation_replay_contract as contract
from ui import energy_market_ending_original as ending
from ui.vision import VisionError


original, prior, campaign, paint = retirement.original, retirement.prior, retirement.campaign, retirement.paint


def adapter_sha256():
    value = sha256(retirement.adapter_sha256().encode())
    for path in (SOURCE, Path(contract.__file__), contract.CASES, contract.PREFIX,
                 Path(ending.__file__), Path(ending.victory.__file__)):
        value.update(path.read_bytes())
    return value.hexdigest()


def do_click(driver, control, point):
    x, y = point
    left, top, right, bottom = control['bounds']
    if not (left < x < right and top < y < bottom):
        raise ProtocolError('Declared original pointer action falls outside the measured control')
    driver.click(x, y)
    return {'control': control['id'], 'click_viewport_point': point}


def find_control(elements, identity):
    control, = (element for element in elements if element['id'] == identity)
    return control


def ink(image, area, color):
    return bytes(pixel == color for pixel in image.crop(area).getdata())


def guarded_context(driver):
    with closing(original.NativeMemory(driver)) as memory:
        fields = retirement.resign.main_view(memory)
        fields['base_count'] = memory.image_word(0x009A64CC, signed=True)
        fields['unit_count'] = memory.image_word(0x009A64C8, signed=True)
    return fields


def historical_replay(driver, vision, folder, primary, point):
    area = (455, 87, 580, 108)
    expected = ink(primary, area, paint.BLUE)
    frame = folder / 'replay-sampling.png'
    notes = []
    deadline = time.monotonic() + 85
    while time.monotonic() < deadline:
        driver.snapshot(frame)
        image = prior.screenshot(frame, vision)
        if ink(image, area, paint.BLUE) == expected:
            close = ending.victory.button(image, vision.vision, (113, 657, 911, 684), 'CLOSE')
            map_area = (253, 130, 757, 608)
            observed = guarded_context(driver)
            try:
                original.native(driver)
            except (ProtocolError, ValueError) as fault:
                boundary = str(fault)
            else:
                raise ProtocolError('Original historical view unexpectedly passed the settled-world reader')
            if guarded_context(driver) != observed:
                raise ProtocolError('Original historical Replay context changed while observed')
            pixels = Counter(image.crop(map_area).getdata())
            layers = [{'rgb': color, 'bounds': paint.bounds(image, map_area, {color}), 'pixels': pixels[color]}
                      for color in sorted(retirement.high.REPLAY_COLORS) if pixels[color]]
            elements = [paint.element('title', 'text', 'REPLAY: 2599', paint.bounds(image, area, {paint.BLUE}), 'glyph-pixels'),
                        paint.element('replay-frame', 'panel', 'Replay frame',
                                      paint.bounds(image, (112, 84, 912, 684), {(73, 108, 61)}), 'painted-frame'),
                        paint.element('map', 'graphic', 'Historical map colors',
                                      paint.bounds(image, map_area, retirement.high.REPLAY_COLORS), 'measured-color-pixels'),
                        paint.element('replay-close', 'button', 'CLOSE', close['bounds'], 'painted-control'),
                        paint.element('replay-close-label', 'text', 'CLOSE', close['glyph_bounds'], 'glyph-pixels', 'replay-close')]
            image.save(folder / 'replay-final.png')
            campaign.write_json(folder / 'replay-final.private.json', {'context': observed, 'boundary': boundary,
                                                                        'layers': layers, 'sampled_replay_captions': notes})
            return {'id': 'replay-final', 'context': {key: value for key, value in observed.items() if key != 'unit_count'},
                    'settled_world': boundary, 'locations': {'elements': elements},
                    'action': do_click(driver, find_control(elements, 'replay-close'), point)}
        try:
            title = ending.replay_caption(image, vision.vision)
            if title['year'] < 2599:
                if not notes:
                    image.save(folder / 'replay-earlier.png')
                if not notes or title['year'] != notes[-1]:
                    notes.append(title['year'])
        except VisionError:
            pass
        time.sleep(.15)
    raise ProtocolError('Original Replay did not reach the measured final caption and Close control')


def game_over(driver, vision, controller, folder, identity, selected, point):
    deadline, failure = time.monotonic() + 42, None
    frame = folder / f'{identity}.png'
    while time.monotonic() < deadline:
        driver.snapshot(frame)
        image = prior.screenshot(frame, vision)
        try:
            observed = ending.game_over(image, vision.vision, selected)
            title = observed['title']
            message = prior.glyph(image, vision, 'message', (385, 289, 843, 311), paint.BLUE,
                                  'SO THIS GAME IS, LIKE, OVER. NO FURTHER SCORE WILL BE ENTERED.')
            wait = prior.glyph(image, vision, 'wait-label', (185, 444, 554, 462), paint.BLACK,
                               'WAIT, LEMME JUST PLAY A COUPLE MORE TURNS...')
            raw = original.native(driver)
            state = controller.world(raw)
            if original.native(driver) != raw:
                raise VisionError('Original Game Over world changed while observed')
            focus = retirement.contract.native_focus(state, 2600, vision.fixture)
            if focus['modal'] != 1:
                raise VisionError('Original Game Over modal did not settle')
        except VisionError as fault:
            failure = fault
            time.sleep(.2)
            continue
        elements = [paint.element('title', 'text', title['label'], title['glyph_bounds'], 'glyph-pixels'), message,
                    paint.element('illustration', 'graphic', 'Game Over illustration', observed['illustration_bounds'], 'measured-color-pixels'),
                    wait]
        for name, row in zip(('good', 'wait'), observed['choices'], strict=True):
            elements.append(paint.element(name, 'option', row['label'], row['bounds'], 'painted-control', selected=row['selected']))
            if name == 'good':
                elements.append(paint.element('good-label', 'text', row['label'], row['glyph_bounds'], 'glyph-pixels', 'good'))
        elements.extend((paint.element('ok', 'button', 'OK', observed['ok']['bounds'], 'painted-control'),
                         paint.element('ok-label', 'text', 'OK', observed['ok']['glyph_bounds'], 'glyph-pixels', 'ok')))
        campaign.write_json(folder / f'{identity}.private.json', state)
        control = find_control(elements, 'ok' if selected else 'wait')
        visible = 'wait' if selected else 'good'
        return {'id': identity, 'native_turn': focus['native_turn'], 'modal': focus['modal'], 'selected': visible,
                'locations': {'elements': elements}, 'action': do_click(driver, control, point)}
    raise ProtocolError(f'Original Game Over screen did not show the measured choice: {failure}')


def identical_except_modal(left, right):
    def without_modal(state):
        return {**state, 'all_faction_diplomacy': {key: value for key, value in state['all_faction_diplomacy'].items() if key != 'modal'}}
    return without_modal(left) == without_modal(right)


def map_state(driver, vision, controller, folder, identity, year):
    frame = folder / f'{identity}.png'
    deadline, last = time.monotonic() + 35, None
    while time.monotonic() < deadline:
        driver.snapshot(frame)
        try:
            fields = guarded_context(driver)
            if (fields['turn'], fields['modal_flag']) != (year - 2100, 0):
                raise VisionError('Original continued map has not settled')
            hud = prior.map_hud(frame, vision, year)
            raw = original.native(driver)
        except VisionError:
            last = None
            time.sleep(.25)
            continue
        if raw == last:
            private = controller.world(raw)
            if original.native(driver) != raw:
                raise ProtocolError('Original continued world changed while observed')
            campaign.write_json(folder / f'{identity}.private.json', private)
            point = retirement.contract.native_focus(private, year, vision.fixture)
            point.pop('unit_count')
            return {'id': identity, **point, 'locations': hud}, private
        last = raw
        time.sleep(.25)
    raise ProtocolError('Original did not return to a readable ordinary map')


def save_after_turn(driver, vision, controller, folder, advanced, primary, destination):
    runtime = driver.work
    filename = 'TRACE500.SAV'
    source = destination / filename
    typed = vision.fixture['save_destination']
    if list(destination.iterdir()):
        raise ProtocolError('Original continuation destination is expected to start empty')
    original.base.raw_key(driver, 'ctrl+s')
    prior.persistence.wait_text(driver, vision, folder / 'save-500-opened.png', prior.persistence.TITLE_BOX, 'SAVE')
    subprocess.run(['xdotool', 'type', '--clearmodifiers', '--delay', '90', typed], env=driver.env, check=True, timeout=10)
    time.sleep(.5)
    frame = controller.screen('save-500-named')
    image = prior.screenshot(frame, vision)
    measured = paint.bounds(primary, (365, 481, 453, 492), {paint.BLUE})
    left, top, right, bottom = measured
    expected = ink(primary, measured, paint.BLUE)
    suffixes = [(x, top, x + right - left, bottom) for x in range(left + 1, 620)]
    matched = [area for area in suffixes if ink(image, area, paint.BLUE) == expected]
    if len(matched) != 1:
        raise VisionError('Original absolute Save field lacks an exact TRACE500.SAV filename suffix')
    glyph_area, = matched
    controls = paint.buttons(image, vision.vision, False)
    field = paint.bounds(image, (359, 473, 666, 498), {paint.BLUE})
    elements = [prior.glyph(image, vision, 'save-title', (478, 162, 545, 178), paint.TEAL, 'SAVE'),
                paint.element('filename-field', 'textbox', 'Filename', field, 'painted-frame'),
                paint.element('filename', 'text', filename, list(glyph_area), 'glyph-pixels', 'filename-field'),
                *controls]
    prior.click(driver, elements, 'ok')
    deadline, previous = time.monotonic() + 35, None
    while time.monotonic() < deadline:
        frame = controller.screen('save-500-after-submit')
        if source.is_file() and source.stat().st_size:
            observed = (source.stat().st_size, campaign.digest(source))
            flags = guarded_context(driver)
            if previous == observed and (flags['turn'], flags['modal_flag']) == (501, 0):
                try:
                    prior.map_hud(frame, vision, 2601)
                except VisionError:
                    pass
                else:
                    break
            previous = observed
        time.sleep(.35)
    else:
        raise ProtocolError('Original Save did not yield an observed stable file and return to MY2601')
    retained = controller.save_dir / filename
    shutil.copyfile(source, retained)
    prior.private_source(retained, observed[1])
    if retained.stat().st_size != observed[0] or campaign.digest(source) != observed[1]:
        raise ProtocolError('The newly generated original Save bytes changed while retained')
    save = {'name': retained.name, 'native_turn': 501, 'year': 2601, 'completed_turns': 500}
    campaign.write_json(folder / 'save-500.private.json', {**save, 'path': str(retained), 'typed': typed,
                        'runtime_location': source.relative_to(runtime).as_posix(), 'byte_count': observed[0], 'sha256': observed[1]})
    result = controller.world(original.native(driver))
    campaign.write_json(folder / 'after-save-world.private.json', result)
    point = retirement.contract.native_focus(result, 2601, vision.fixture)
    point.pop('unit_count')
    return {'id': 'save-T500', **point, 'native_world_preserved': result == advanced, 'save': save,
            'locations': {'elements': elements}}


def replay_prefix(driver, menu, vision, controller, folder, fixture, save):
    maps = driver.work / 'game/maps'
    for path in maps.iterdir():
        if path.is_file() and path.suffix.casefold() == '.mp':
            path.unlink()
    terrain = prior.pods.farm_resource_map(campaign.SITES)
    if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
        raise ProtocolError('Original continuation initial map differs from its source')
    (maps / 'PLANET.MP').write_bytes(terrain)
    prior.workshop.setup(driver, menu, vision, folder, fixture['campaign']['seed'])
    raw, loaded = retirement.chain.load(driver, vision, folder, save, fixture)
    for index, year in enumerate(fixture['years']):
        if index:
            vision.pending_toward = year
            raw, _ = prior.advance(driver, vision, folder, controller, year)
            vision.pending_toward = None
        vision.record(driver, raw, f'MY{year}', prior.map_hud(controller.screen(f'my{year}-map'), vision, year))
    vision.pending_toward = 2600
    try:
        prior.advance(driver, vision, folder, controller, 2600)
    except retirement.TerminalReached:
        ending_input = retirement.score_sequence(driver, vision, folder)
    else:
        raise ProtocolError('Original continuation did not reach its mandatory retirement prefix')
    return {'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'], 'load': loaded,
            'terminal_acknowledgment': ending_input, 'trace': vision.trace}


def capture(args, fixture, folder):
    save, session, references, modals = retirement.load_inputs(args.inputs, fixture)
    if retirement.campaign.digest(contract.PREFIX) != fixture['prior_observation_sha256']:
        raise ProtocolError('Original continuation retirement reference changed')
    accepted, = validate_observations(read_json(contract.PREFIX), read_json(retirement.contract.CASES)).values()
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), retirement.RetirementVision(folder, fixture)
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original continuation runtime differs from its source')
        runtime_saves = driver.work / 'game/saves'
        runtime_saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in runtime_saves.iterdir()):
            raise ProtocolError('Fresh original runtime already has another save')
        copied = runtime_saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        retained = folder / 'private-saves'
        retained.mkdir(mode=0o700)
        destination = driver.work / 'continuation-output'
        destination.mkdir(mode=0o700)
        drive = driver.work / 'prefix/dosdevices/t:'
        drive.symlink_to(destination, target_is_directory=True)
        controller = campaign.Campaign(driver, vision, folder, retained)
        prefix = replay_prefix(driver, menu, vision, controller, folder, fixture, save)
        loaded = read_json(folder / 'MY2591.private.json')['state']
        if loaded['native'] != references[2591]['native'] or contract.projection(prefix) != contract.projection(accepted):
            raise ProtocolError('Original continuation rebuilt a different retirement prefix')
        primary_frames = {name: prior.screenshot(prior.private_source(args.inputs / name, digest), vision)
                          for name, digest in fixture['geometry_sources'].items()}
        actions = fixture['actions']
        highest = find_control(prefix['trace'][-1]['locations']['elements'], 'close')
        highest = {**highest, 'id': 'highest-close'}
        highest_close = do_click(driver, highest, actions['highest-close'])
        historical = historical_replay(driver, vision, folder, primary_frames['campaign-my2600-ending-replay-later.png'],
                                       actions['replay-close'])
        chooser = game_over(driver, vision, controller, folder, 'game-over', 0, actions['wait-option'])
        selected = game_over(driver, vision, controller, folder, 'wait-selected', 1, actions['confirm-wait'])
        resumed, previous = map_state(driver, vision, controller, folder, 'resumed-MY2600', 2600)
        terminal = read_json(folder / 'mandatory-retirement.private.json')['state']
        resumed['matches_terminal_world_except_modal'] = identical_except_modal(terminal, previous)
        vision.pending_toward = 2601
        prior.advance(driver, vision, folder, controller, 2601)
        vision.pending_toward = None
        advanced, state = map_state(driver, vision, controller, folder, 'MY2601', 2601)
        saved = save_after_turn(driver, vision, controller, folder, state, primary_frames['save-500-named.png'], destination)
        prior.private_source(copied, fixture['save']['sha256'])
        campaign.write_json(folder / 'comparison.private.json', {'primary_modals': modals, 'terminal_matches_resumed': resumed['matches_terminal_world_except_modal']})
        output = {'space': prefix['space'], 'size': prefix['size'], 'highest_close': highest_close,
                  'trace': [historical, chooser, selected, resumed, advanced, saved]}
        metadata = dict(driver.metadata, ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)) or args.inputs.stat().st_mode & 0o077:
        raise ProtocolError('Original continuation needs the declared owner-only inputs')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original continuation')
    case, = request['cases']
    digest = adapter_sha256()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original continuation artifacts must be owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original retirement continuation: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if adapter_sha256() != digest:
        raise ProtocolError('Original continuation source changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    retirement_reference_sha256=case['input']['prior_observation_sha256'])
    output = contract.validate(output, case['input'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    write_response(metadata, [{'id': case['id'], 'output': output, 'status': 'ok'}])


if __name__ == '__main__':
    main()
