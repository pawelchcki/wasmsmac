#!/usr/bin/env python3
"""Replay the original Drone Mound project switch from sealed TRACE520."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_hive_trained_tachyon_original as start
from state_trace import ai_late_recycling_tanks_original as capital
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/ai-hive-tachyon-switch.json'
HELPER = HERE / 'ai_hive_tachyon_switch_win.py'
DOCUMENT = HERE / 'ai-hive-tachyon-switch-contract.md'
PREFIX = HERE / 'observations/smacx-gog-2.0-ai-late-recycling-tanks.json'
original, prior, replay, campaign, paint = start.original, start.prior, start.replay, start.campaign, start.paint
support = start.support
CAPITAL_CASE, = read_json(capital.contract.CASES)['cases']
MODALS = {'creche-protest': 'campaign-my2627-gaia-creche-protest',
          'drone-riots': 'campaign-my2627-gaia-drone-riots'}


def fingerprint():
    digest = sha256((start.fingerprint() + capital.adapter_sha256()).encode('ascii'))
    for path in (Path(__file__), HELPER, CASES, DOCUMENT, PREFIX):
        digest.update(path.read_bytes())
    return digest.hexdigest()


class SwitchDriver(support.aircraft.SortieDriver):
    def reset(self):
        game = self.work / 'game'
        (game / 'Alpha Centauri.Ini').write_text(
            '[Alpha Centauri]\nDirectDraw=0\nds3d=0\neax=0\nDisableOpeningMovie=1\nVideo Mode=1024\n'
            '[PREFERENCES]\nForceOldVoxelAlgorithm=1\n')
        command = [str(self.wine), str(original.transport.runtime / 'pythonw.exe')]
        command.extend(map(original.transport.winpath, (HELPER, game / 'terranx.exe', self.events, self.arm, self.stop)))
        self.process = subprocess.Popen(command, cwd=game, env=self.env, stdout=self.log, stderr=self.log)


def source_inputs(folder, fixture):
    if folder.stat().st_mode & 0o077:
        raise ProtocolError('Original Hive redirection needs owner-only inputs')
    private = replay.private_source
    files = {name: read_json(private(folder / name, digest)) for name, digest in fixture['source_files'].items()}
    want = fixture['save']
    path = private(folder / want['filename'], want['sha256'])
    receipt = files['save-520.private.json']
    session = files['session.private.json']
    follow_on = files['post-retirement-follow-on-530.private.json']
    if (path.stat().st_size != want['byte_count'] or Path(receipt['path']).name != path.name or
            any(receipt[key] != want[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            receipt['year'] != 2621 or session['seed'] != 1 or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__)) or
            follow_on['source_save_sha256']['start'] != want['sha256'] or
            want['sha256'] != CAPITAL_CASE['input']['save']['sha256']):
        raise ProtocolError('Original Hive redirection differs from the sealed T520 and capital source')
    modals = {}
    for key, stem in MODALS.items():
        name = stem + '.private.json'
        if follow_on['creche_protest_and_riot_sources'][stem]['checkpoint_sha256'] != fixture['source_files'][name]:
            raise ProtocolError('Original Hive redirection primary unrest receipt does not match')
        modals[key] = files[name]
    return path, session, {year: files[f'my{year}.private.json']['state'] for year in fixture['years']}, modals


def verified_capital(fixture, actual):
    archive = read_json(PREFIX)
    expected = validate_observations(archive, read_json(capital.contract.CASES))[CAPITAL_CASE['id']]
    if (archive['repeat'] != 2 or campaign.digest(PREFIX) != fixture['capital_prefix_sha256'] or
            archive['reference']['adapter_sha256'] != capital.adapter_sha256() or
            capital.contract.validate(actual, CAPITAL_CASE['input']) != expected):
        raise ProtocolError('Original Hive replay did not exactly reproduce the accepted capital purchase')


def stock_definitions(driver):
    with closing(original.NativeMemory(driver)) as memory:
        actual = {project: prior.opening.project_name(memory, project) for project in (-6, -24)}
    if actual != {-6: 'recreation-commons', -24: 'hab-complex'}:
        raise ProtocolError('Original Drone Mound intermediate or final facility name differs')
    return [{'project': project, 'label': label} for project, label in actual.items()]


def unrest_paint(image, vision):
    caption = prior.hive_trace.original_label(image, vision, 'title', (395, 257, 631, 282), paint.BLUE, parent='dialog')
    lines = [prior.hive_trace.original_label(image, vision, f'message-{i}', area, paint.BLUE, parent='dialog')
             for i, area in enumerate(((384, 290, 848, 310), (384, 310, 848, 330)), 1)]
    message, detail = (row['label'] for row in lines)
    frame = paint.element('dialog', 'dialog', caption['label'],
                          paint.bounds(image, (150, 251, 872, 548), {(73, 108, 61)}), 'painted-frame')
    items = [frame, caption, *lines]
    if (caption['label'] == 'OPERATIONS DIRECTOR' and 'PROTEST LACK OF CHILDREN' in message
            and 'DRONE ACTIVITY INCREASED' in detail):
        bounds = paint.bounds(image, (180, 418, 842, 446), paint.spatial.CONTROL_FILL)
        items.extend((paint.element('ok', 'button', 'OK', bounds, 'painted-control', 'dialog'),
                      replay.glyph(image, vision, 'ok-label', (494, 422, 531, 442), paint.BLACK, 'OK', 'ok')))
        return 'creche-protest', items
    if caption['label'] != 'PSYCH CHAPLAIN' or 'DRONE RIOTS AT GAIA' not in message or 'SUSPENDED' not in detail:
        raise VisionError('Original Operations notice is outside the measured unrest')
    for index, (key, name) in enumerate((('zoom', 'ZOOM TO BASE CONTROL'), ('proceed', 'PROCEED'))):
        top = 420 + 22 * index
        bounds = paint.bounds(image, (180, top, 842, top + 20), paint.spatial.CONTROL_FILL)
        active = image.getpixel((824, top + 9)) in paint.SELECTED_FILL
        items.extend((paint.element(key, 'option', name, bounds, 'painted-control', 'dialog', selected=active),
                      replay.glyph(image, vision, key + '-label', (184, top + 2, 530, top + 19), paint.BLACK, name, key)))
    for key, name, area, text_area in (
        ('suppress', "DON'T SHOW AS POPUP", (181, 470, 510, 494), (210, 474, 480, 491)),
        ('ok', 'OK', (512, 470, 842, 494), (657, 475, 695, 491)),
    ):
        bounds = paint.bounds(image, area, paint.spatial.CONTROL_FILL)
        items.extend((paint.element(key, 'button', name, bounds, 'painted-control', 'dialog'),
                      replay.glyph(image, vision, key + '-label', text_area, paint.BLACK, name, key,
                                   alternate='DON’T SHOW AS POPUP' if key == 'suppress' else None)))
    return 'drone-riots', items


class SwitchVision(capital.CapitalVision):
    def __init__(self, path):
        super().__init__(path, CAPITAL_CASE['input'])
        self.controller = None
        self.unrest = []

    def observation(self, driver, image, identity, items, next_control):
        raw = original.native(driver)
        native = support.original_world(driver, self.controller, raw)
        if (raw['turn'], native['all_faction_diplomacy']['modal']) != (527, 1):
            raise ProtocolError('Original unrest native pause differs')
        event = {'id': identity, 'native_turn': raw['turn'], 'locations': prior.location_set(items),
                 'world': prior.traced_world(native), 'subject': start.focus(native), 'input_control': next_control,
                 'input_viewport_point': support.center(items, next_control), 'viewport_size': [1024, 768]}
        self.unrest.append(event)
        image.save(self.path / f'{identity}.png')
        campaign.write_json(self.path / f'{identity}.private.json', native)
        campaign.write_json(self.path / 'unrest-progress.json', self.unrest)

    def close_known_prompt(self, driver, image):
        rgb = image.convert('RGB')
        try:
            identity, items = unrest_paint(rgb, self)
        except VisionError:
            return super().close_known_prompt(driver, rgb)
        if identity == 'creche-protest':
            self.observation(driver, rgb, identity, items, 'ok')
            driver.click(*support.center(items, 'ok'))
            return True
        self.observation(driver, rgb, identity, items, 'proceed')
        driver.click(*support.center(items, 'proceed'))

        def focused(frame):
            what, elements = unrest_paint(frame.convert('RGB'), self)
            if what != identity or [row['id'] for row in elements if row.get('selected')] != ['proceed']:
                raise VisionError('Original Drone Riots Proceed selection has not settled')
            return elements

        focused_frame = self.path / 'drone-riots-focus.png'
        selected = self.wait(driver, focused, focused_frame, 20)
        self.observation(driver, replay.screenshot(focused_frame, self), 'drone-riots-proceed', selected, 'ok')
        driver.click(*support.center(selected, 'ok'))
        return True


def validate_switch(points, notices, events, primary):
    old_design = points[0]['subject']['design']
    if (old_design['slot'], old_design['name'], old_design['cost'], old_design['abilities']) != (
            140, 'Trained Tachyon Speeder', 11, 16384):
        raise ProtocolError('Original Drone Mound did not start with the verified trained design')
    for index, point in enumerate(points):
        actual, uninterrupted = point['subject'], point['primary_subject']
        expected = (-24, 22) if index == 6 else (140, 42 + 2 * index)
        city = actual['city']
        design = dict(old_design, flags=261 if index == 6 else 389)
        if (point['city_name'] != 'The Drone Mound' or (city['base_slot'], city['owner'], city['tile']) != (26, 2, [23, 5]) or
                (city['project'], city['minerals']) != expected or city['waiting'] or
                actual['actors_of_design'] or actual['design'] != design or actual != uninterrupted or
                (40 in actual['hive']['owned_tech_ids']) != (index == 6)):
            raise ProtocolError('Original Hive subject differs from the observed route or sealed primary')
    if [(point['subject']['hive']['research_target'], point['subject']['hive']['research_accumulated']) for point in points] != (
            [(40, lab) for lab in (254, 319, 384, 452, 520, 588)] + [(36, 55)]):
        raise ProtocolError('Original Drone Mound companion Hive research differs')
    if [row['kind'] for row in events] != ['city-project-write', 'city-production-entry', 'city-project-write', 'city-production-return']:
        raise ProtocolError('Original Drone Mound observed actions include a different project or d140 actor event')
    if any((row['turn'], row['active'], row['city']['slot'], row['city']['owner'], row['city']['tile']) !=
           (526, 2, 26, 2, [23, 5]) for row in events):
        raise ProtocolError('Original Drone Mound native timing or location differs')
    first, entry, second, returned = events
    if ((first['previous_project'], second['previous_project'], returned['result']) != (140, -6, 0) or
            any(row['source'] != 'indexed-city-project-store' for row in (first, second)) or
            [(row['city']['project'], row['city']['minerals'], row['inside_city_production']) for row in events] !=
            [(-6, 52, False), (-6, 52, False), (-24, 22, True), (-24, 22, True)]):
        raise ProtocolError('Original Drone Mound direct writes or their paired production timing differ')
    if [row['id'] for row in notices] != ['creche-protest', 'drone-riots', 'drone-riots-proceed']:
        raise ProtocolError('Original Drone Mound replay has different neighboring protests or focus')
    protest, riot, focused = notices
    for row in (protest, riot):
        if row['subject'] != start.focus(primary[row['id']]):
            raise ProtocolError('Original Drone Mound modal subject differs from the sealed primary')
    if focused['world'] != riot['world'] or focused['subject'] != riot['subject']:
        raise ProtocolError('Original Drone Riots selection changed the paused world')
    return {'native_year_of_writes': 2626, 'settled_year': 2627, 'design_slot': 140, 'city_slot': 26, 'tile': [23, 5],
            'projects': [140, -6, -24], 'observed_minerals': [52, 52, 22],
            'matching_allocations': 0, 'matching_removals': 0}


def capture(args, fixture, directory):
    save, session, references, primary = source_inputs(args.inputs, fixture)
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private scratch for a fresh original Hive redirection replay')
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), SwitchVision(directory)
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = SwitchDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        if any(driver.metadata[k] != session[k] for k in ('assets_sha256', 'executable_sha256', 'engine_version')):
            raise ProtocolError('Original Hive redirection runtime differs from its source')
        game = driver.work / 'game'
        if campaign.digest(next(path for path in game.iterdir() if path.name.casefold() == 'alphax.txt')) != prior.hive_trace.RULES_SHA:
            raise ProtocolError('Original Drone Mound replay requires stock Alien Crossfire rules')
        saves = game / 'saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original Hive redirection replay has an unrelated save in its selector')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        copied.chmod(0o600)
        replay.private_source(copied, fixture['save']['sha256'])
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != session['map_sha256']:
            raise ProtocolError('Original Hive redirection replay map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, menu, vision, directory, 1)
        raw, loaded = capital.load(driver, vision, directory, copied, CAPITAL_CASE['input'])
        controller = campaign.Campaign(driver, vision, directory, saves)
        vision.controller = controller
        vision.record(driver, 'loaded', capital.prior.map_hud(controller.screen('loaded'), vision, 2621)['elements'], {})
        points = []
        for year in references:
            if year == 2622:
                capital.route_from_map(driver, vision, controller)
                original.base.raw_key(driver, 'Escape')
                raw = original.stable(driver, vision, directory / 'capital-closed.png', 45, 522)
            elif year > 2622:
                raw, acknowledgments = replay.advance(driver, vision, directory, controller, year)
                if acknowledgments != (2 if year == 2627 else 0):
                    raise ProtocolError('Original Drone Mound reached different neighboring modal timing')
            observed = start.checkpoint(driver, vision, directory, controller, raw, year, references[year])
            points.append(observed)
            if year == 2621 and not all(observed['comparison_to_primary_campaign']['native_exact'].values()):
                raise ProtocolError('Original Drone Mound Load differs from its sealed world')
            campaign.write_json(directory / 'switch-progress.json', {'trace': points, 'notices': vision.unrest,
                                                                     'capital': vision.trace})
            if year == 2626:
                driver.arm_after_hold(start.CITY)
        definitions = stock_definitions(driver)
        events = driver.finish()
        for path in (copied, save):
            replay.private_source(path, fixture['save']['sha256'])
        prefix = {'space': 'viewport-pixels-top-left', 'size': [1024, 768], 'load': loaded, 'trace': vision.trace}
        verified_capital(fixture, prefix)
        outcome = validate_switch(points, vision.unrest, events, primary)
        measured = [{key: value for key, value in row.items() if key != 'instruction'} for row in events]
        output = {'capital_prefix': prefix, 'trace': points, 'notices': vision.unrest, 'events': measured,
                  'outcome': outcome, 'project_definitions': definitions,
                  'primary': {key: start.focus(value) for key, value in primary.items()}}
        metadata = dict(driver.metadata, source_save_sha256=fixture['save']['sha256'], map_sha256=session['map_sha256'],
                        original_rules_sha256=prior.hive_trace.RULES_SHA, capital_prefix_sha256=fixture['capital_prefix_sha256'],
                        ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        campaign.write_json(directory / 'completed-case.json', {'reference': metadata, 'output': output})
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', type=Path, required=True)
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Undeclared original Drone Mound switch request')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original Hive redirection needs owner-only artifacts')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    if fingerprint() != before:
        raise ProtocolError('Original Hive redirection adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError, subprocess.SubprocessError) as error:
        print(f'Original Hive redirection failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
