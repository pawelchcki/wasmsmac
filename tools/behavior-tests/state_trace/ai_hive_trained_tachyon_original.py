#!/usr/bin/env python3
"""Replay the original Hive's trained Tachyon redesign and city queue change."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import struct
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import original_campaign_research as research
from state_trace import workshop_late_support_loss_original as support
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/ai-hive-trained-tachyon.json'
DOCUMENT = HERE / 'ai-hive-trained-tachyon-contract.md'
original, prior, replay, campaign, paint = support.original, support.prior, support.replay, support.campaign, support.paint
CITY, DESIGN = 26, 140
TILE = [23, 5]
SOURCE_PREFIX = 'campaign-my2603-'
PRIMARY = {'optical-computers': SOURCE_PREFIX + 'optical-computers-breakthrough',
           'research-chooser': SOURCE_PREFIX + 'research-picker',
           'military-algorithms-selected': SOURCE_PREFIX + 'advanced-military-algorithms-selected'}
CHOICE = 'ADVANCED MILITARY ALGORITHMS'


def fingerprint():
    digest = sha256(support.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, Path(research.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def inputs(folder, fixture):
    if folder.stat().st_mode & 0o077:
        raise ProtocolError('Original Hive redesign requires owner-only inputs')
    private = replay.private_source
    files = {name: read_json(private(folder / name, digest)) for name, digest in fixture['source_files'].items()}
    want = fixture['save']
    path = private(folder / want['filename'], want['sha256'])
    receipt = files['save-500.private.json']
    session = files['session.private.json']
    follow_on = files['post-retirement-follow-on-510.private.json']
    if (path.stat().st_size != want['byte_count'] or Path(receipt['path']).name != path.name or
            any(receipt[key] != want[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            receipt['year'] != fixture['years'][0] or session['seed'] != 1 or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__)) or
            follow_on['source_save_sha256']['start'] != want['sha256']):
        raise ProtocolError('Original Hive redesign differs from its sealed T500 source')
    modals = {}
    for key, stem in PRIMARY.items():
        name = stem + '.private.json'
        if follow_on['awards_and_branch_sources'][stem][name] != fixture['source_files'][name]:
            raise ProtocolError('Original Hive redesign has a mismatched primary human research receipt')
        modals[key] = files[name]
    for key in ('optical-computers', 'research-chooser'):
        stem = PRIMARY[key]
        geometry = files[stem + '.elements.private.json']
        if geometry['frame_sha256'] != follow_on['awards_and_branch_sources'][stem][stem + '.png']:
            raise ProtocolError('Original Hive redesign primary research paint has a mismatched source frame')
    return path, session, {year: files[f'my{year}.private.json']['state'] for year in fixture['years']}, modals


def rules(game):
    path, = (item for item in game.iterdir() if item.name.casefold() == 'alphax.txt')
    if campaign.digest(path) != prior.hive_trace.RULES_SHA:
        raise ProtocolError('Original Hive redesign requires stock Alien Crossfire rules')
    sections, rows = {}, None
    for line in path.read_text(encoding='cp1252').splitlines():
        content = line.partition(';')[0].strip()
        if content.startswith('#'):
            rows = sections[content] = []
        elif ',' in content and rows is not None:
            rows.append([field.strip() for field in content.split(',')])
    technologies = sections['#TECHNOLOGY']
    lookup = {row[1]: (i, row[0]) for i, row in enumerate(technologies)}
    expected = {5: ['Doctrine: Mobility', 'Mobile'], 17: ['Advanced Military Algorithms', 'MilAlg'],
                20: ['Unified Field Theory', 'Unified'], 37: ['Intellectual Integrity', 'Integ'],
                40: ['Photon/Wave Mechanics', 'DocSec'], 58: ['Centauri Empathy', 'CentEmp'],
                72: ['Optical Computers', 'OptComp']}
    ability = sections['#ABILITIES'][14][:4]
    chassis, weapon, reactor = [sections[k][i] for k, i in (('#CHASSIS', 1), ('#WEAPONS', 7), ('#REACTORS', 0))]
    facility = sections['#FACILITIES'][2][0]
    if (any(technologies[i][:2] != fields for i, fields in expected.items()) or facility != 'Recycling Tanks' or
            ability != ['High Morale', '1', 'Integ', 'Trained'] or
            (chassis[0], weapon[0], reactor[0]) != ('Speeder', 'Tachyon Bolt', 'Fission Plant')):
        raise ProtocolError('Original Hive redesign stock technology or component rows differ')
    return {'technology': [{'id': i, 'name': fields[0], 'source_key': fields[1]} for i, fields in expected.items()],
            'ability': {'native_flag': 1 << 14, 'name': ability[0], 'name_prefix': ability[3],
                        'required_technology_id': lookup[ability[2]][0]},
            'chassis': {'native_id': 1, 'name': chassis[0], 'technology_id': lookup[chassis[14]][0]},
            'weapon': {'native_id': 7, 'name': weapon[0], 'technology_id': lookup[weapon[6]][0]},
            'reactor': {'native_id': 1, 'name': reactor[0]},
            'initial_facility_project': {'native_id': -3, 'name': facility}}


def focus(state):
    native = state['native']
    p1, p2 = native['players'][:2]
    city, = (row for row in state['queues'] if row['base_slot'] == CITY)
    design, = (row for row in state['prototype_registry'] if row['slot'] == DESIGN)
    positions = {row['native_slot']: row['tile'] for row in state['entity_locations']['units']}
    actors = [{**row, 'tile': positions[row['runtime_id']]} for row in native['units']
              if (row['owner'], row['prototype_id']) == (2, DESIGN)]
    keys = ('id', 'is_human', 'owned_tech_ids', 'research_target', 'research_accumulated')
    return {'gaia': {k: p1[k] for k in keys}, 'hive': {k: p2[k] for k in keys},
            'city': city, 'design': design, 'actors_of_design': actors}


def award(image, vision):
    data = [('heading', (314, 97, 711, 126), research.work.BLUE, 'OUR RESEARCHERS HAVE MADE A BREAKTHROUGH!'),
            ('technology-name', (367, 134, 658, 172), (173, 196, 192), 'OPTICAL COMPUTERS')]
    elements = [replay.glyph(image, vision, key, box, color, label) for key, box, color, label in data]
    ok = paint.bounds(image, (250, 648, 773, 670), paint.spatial.CONTROL_FILL)
    elements.extend((paint.element('ok', 'button', 'OK', ok, 'painted-control'),
                     replay.glyph(image, vision, 'ok-label', (475, 651, 549, 668), paint.BLACK, 'OK', 'ok')))
    return elements


def chooser(image, vision):
    observed = research.chooser(image, vision.vision)
    caption = observed['caption']
    elements = [paint.element('chooser-title', 'text', caption['painted_label'], caption['bounds'], 'glyph-pixels')]
    cards = observed['cards']
    if [(row['row'], row['column']) for row in cards] != [(0, i) for i in range(4)]:
        raise VisionError('Original Optical Computers follow-up does not offer the observed four cards')
    expected = (('PROGENITOR PSYCH',),
                ('ADVANCED SUBATOMIC', 'THEORY'),
                ('SECRETS OF THE HUMAN', 'BRAIN'),
                ('ADVANCED MILITARY', 'ALGORITHMS'))
    for i, (row, words) in enumerate(zip(cards, expected, strict=True)):
        left, top, right, _ = row['card_bounds']
        key = f'card-{i}'
        label = ' '.join(words)
        elements.append(paint.element(key, 'option', label, row['card_bounds'], 'painted-frame'))
        for line, word in enumerate(words):
            box = (left + 20, top + 8, right - 16, top + 30) if line == 0 else (
                left + 35, top + 28, right - 36, top + 52)
            item = replay.glyph(image, vision, f'{key}-title-{line + 1}', box, research.work.TEAL, word, key)
            if line == 1:
                item['bounds'] = paint.bounds(image, (box[0], top + 34, box[2], top + 46), {research.work.TEAL})
            elements.append(item)
    return elements


class ResearchVision(campaign.CampaignVision):
    def __init__(self, path):
        super().__init__()
        self.path = path
        self.controller = None
        self.events = []

    def record(self, driver, image, identity, elements, click_control):
        raw = original.native(driver)
        native = support.original_world(driver, self.controller, raw)
        subject = focus(native)
        if (raw['turn'], native['all_faction_diplomacy']['modal'], subject['gaia']['research_target']) != (503, 1, -1) or (
                72 not in subject['gaia']['owned_tech_ids']):
            raise ProtocolError('Original Gaian award or chooser differs from the verified native paused state')
        self.events.append({'id': identity, 'native_turn': raw['turn'], 'locations': prior.location_set(elements),
                            'world': prior.traced_world(native), 'subject': subject, 'input_control': click_control,
                            'input_viewport_point': support.center(elements, click_control), 'viewport_size': [1024, 768]})
        image.save(self.path / f'{identity}.png')
        campaign.write_json(self.path / f'{identity}.private.json', native)
        campaign.write_json(self.path / 'research-progress.json', self.events)

    def close_known_prompt(self, driver, image):
        rgb = image.convert('RGB')
        try:
            self.require_text(rgb, (275, 94, 753, 126), 'OUR RESEARCHERS HAVE MADE A BREAKTHROUGH')
        except VisionError:
            pass
        else:
            elements = award(rgb, self)
            self.record(driver, rgb, 'optical-computers', elements, 'ok')
            driver.click(*support.center(elements, 'ok'))
            return True
        try:
            self.require_text(rgb, (375, 176, 650, 204), 'SELECT RESEARCH GOAL')
        except VisionError:
            return super().close_known_prompt(driver, rgb)
        elements = chooser(rgb, self)
        target, = (row['id'] for row in elements if row['role'] == 'option' and row['label'] == CHOICE)
        self.record(driver, rgb, 'research-chooser', elements, target)
        driver.click(*support.center(elements, target))
        return True


def checkpoint(driver, vision, directory, controller, raw, year, primary):
    world = support.original_world(driver, controller, raw)
    if world['all_faction_diplomacy']['modal']:
        raise ProtocolError('Original Hive redesign settled checkpoint still has an open modal')
    anchors = prior.anchors
    subject = focus(world)
    with closing(original.NativeMemory(driver)) as memory:
        city_address = memory.address(anchors.BASES_ADDRESS + CITY * anchors.BASE_RECORD_BYTES + anchors.BASE_NAME_OFFSET)
        city_name = memory.text(city_address)
        project_name = prior.opening.project_name(memory, subject['city']['project'])
        camera = list(struct.unpack('<11i', memory.read(memory.address(anchors.MAP_CONSOLE + anchors.CAMERA_FIELDS), 44)))
    campaign.write_json(directory / f'my{year}.private.json', world)
    frame = controller.screen(f'my{year}-map')
    items = prior.hive_trace.measured_map.MEASURED.surface(replay.screenshot(frame, vision), {}, vision)
    if next(row['label'] for row in items if row['id'] == 'mission-year') != f'MISSION YEAR {year}':
        raise ProtocolError('Original Hive redesign native and painted years differ')
    node = {'id': f'MY{year}', 'year': year, 'native_turn': raw['turn'], 'world': prior.traced_world(world),
            'subject': subject, 'primary_subject': focus(primary), 'city_name': city_name, 'project_name': project_name,
            'camera': camera, 'pixel_origin_xy': camera[5:7], 'locations': prior.location_set(items)}
    node['comparison_to_primary_campaign'] = support.aircraft.launch.comparison(node, primary)
    return node


def redesign(points, modals, primary):
    if [row['id'] for row in modals] != ['optical-computers', 'research-chooser']:
        raise ProtocolError('Original Hive redesign replay missed the measured human research choices')
    for modal in modals:
        if modal['subject'] != focus(primary[modal['id']]):
            raise ProtocolError('Original human research modal diverged at a scoped native field')
    chosen = points[2]['subject']['gaia']
    if chosen != focus(primary['military-algorithms-selected'])['gaia'] or (
            chosen['research_target'], chosen['research_accumulated']) != (17, 1):
        raise ProtocolError('Original research card did not select Advanced Military Algorithms')
    before = {'slot': 140, 'name': 'Tachyon Rover', 'chassis': 1, 'weapon': 7, 'armor': 0, 'reactor': 1, 'capacity': 0,
              'cost': 9, 'abilities': 0, 'obsolete': 4, 'flags': 453, 'prototyped': True}
    after = dict(before, name='Trained Tachyon Speeder', cost=11, abilities=16384, obsolete=0, flags=389)
    for index, point in enumerate(points):
        actual, uninterrupted = point['subject'], point['primary_subject']
        latest = index == len(points) - 1
        project = DESIGN if latest else -3
        expected = after if latest else before
        city = {'base_slot': CITY, 'owner': 2, 'tile': TILE, 'project': project, 'waiting': [], 'minerals': 2 * (index + 1)}
        if (point['city_name'] != 'The Drone Mound' or actual['hive']['id'] != 2 or actual['hive']['is_human'] or
                actual['city'] != city or actual['design'] != expected or actual['actors_of_design'] or
                not {5, 20} <= set(actual['hive']['owned_tech_ids']) or
                (37 in actual['hive']['owned_tech_ids']) != latest or
                any(actual[key] != uninterrupted[key] for key in ('gaia', 'city', 'design', 'actors_of_design'))):
            raise ProtocolError('Original Hive redesign or Drone Mound queue does not follow the observed course')
    labs = [(row['subject']['hive']['research_target'], row['subject']['hive']['research_accumulated']) for row in points]
    primary_labs = [(row['primary_subject']['hive']['research_target'], row['primary_subject']['hive']['research_accumulated'])
                    for row in points]
    if (labs != [(37, lab) for lab in (130, 186, 243, 300, 357, 414, 471, 530)] + [(58, 17)] or
            primary_labs != labs[:7] + [(37, 528), (40, 14)]):
        raise ProtocolError('Original Hive research differs from the observed replay or uninterrupted track')
    return {'native_year': 2609, 'new_hive_technology_id': 37, 'old_design': before, 'new_design': after,
            'city_slot': CITY, 'tile': TILE, 'old_project': -3, 'new_project': DESIGN, 'settled_minerals': 18}


def capture(args, fixture, directory):
    save, session, references, primary = inputs(args.inputs, fixture)
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private scratch for a fresh original Hive redesign replay')
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), ResearchVision(directory)
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        if any(driver.metadata[k] != session[k] for k in ('assets_sha256', 'executable_sha256', 'engine_version')):
            raise ProtocolError('Original Hive redesign runtime differs from its source')
        game = driver.work / 'game'
        components = rules(game)
        saves = game / 'saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original Hive redesign replay has an unrelated save in its selector')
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
            raise ProtocolError('Original Hive redesign replay map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, menu, vision, directory, 1)
        raw, loaded = prior.load(driver, vision, directory, copied, 2601)
        controller = campaign.Campaign(driver, vision, directory, saves)
        vision.controller = controller
        points = []
        for year in references:
            if year != 2601:
                raw, acknowledgments = replay.advance(driver, vision, directory, controller, year)
                if acknowledgments != (2 if year == 2603 else 0):
                    raise ProtocolError('Original Hive redesign reached a different human prompt sequence')
            observed = checkpoint(driver, vision, directory, controller, raw, year, references[year])
            points.append(observed)
            if year == 2601 and not all(observed['comparison_to_primary_campaign']['native_exact'].values()):
                raise ProtocolError('Original fresh Load did not restore the sealed T500 native campaign')
            campaign.write_json(directory / 'tachyon-progress.json', {'trace': points, 'notices': vision.events})
        for path in (copied, save):
            replay.private_source(path, fixture['save']['sha256'])
        loaded['selector']['elements'] = [row for row in loaded['selector']['elements'] if row['id'] != 'filename-selection']
        action_trace = redesign(points, vision.events, primary)
        output = {'load': loaded, 'trace': points, 'notices': vision.events, 'rules': components, 'outcome': action_trace,
                  'primary': {key: focus(value) for key, value in primary.items()}}
        metadata = dict(driver.metadata, source_save_sha256=fixture['save']['sha256'], map_sha256=session['map_sha256'],
                        original_rules_sha256=prior.hive_trace.RULES_SHA, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256)
        campaign.write_json(directory / 'completed-case.json', {'reference': metadata, 'output': output})
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Undeclared original Hive redesign request')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original Hive redesign replay requires owner-only artifacts')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    if fingerprint() != before:
        raise ProtocolError('Original Hive redesign adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original Hive redesign replay failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
