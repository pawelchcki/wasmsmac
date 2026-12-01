#!/usr/bin/env python3
"""Measure a Secret Project transfer through the original Classic Conquer combat."""

import argparse
from contextlib import ExitStack, closing
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import subprocess
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_conquer_capture_original as conquer
from ui import classic_hotseat_dogpile_viewport_original as compact
from ui import classic_map_camera_original as camera
from ui import classic_project_orbital_reports_original as reports
from ui import classic_scenario_base_population_original as population
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-conquer-project-capture.json'
PREFIX = UI / 'observations/smac-gog-classic-conquer-capture.json'
PROJECT = 'THE WEATHER PARADIGM'
TARGET = "GAIA'S HIGH GARDEN"
TITLE = 'SPARTAN SECRET PROJECT REPORTS'
BLUE = (104, 140, 196)
BRIGHT = (176, 212, 235)
FACILITIES = (59, 111, 128)
EDITOR_TOOL_INKS = {(136, 12, 12), (32, 8, 6), (224, 44, 20)}
STOCK_PROJECTS = (
    'THE HUMAN GENOME PROJECT', 'THE COMMAND NEXUS', PROJECT, 'THE MERCHANT EXCHANGE', 'THE EMPATH GUILD',
    "THE CITIZENS' DEFENSE FORCE", 'THE VIRTUAL WORLD', 'THE PLANETARY TRANSIT SYSTEM', 'THE XENOEMPATHY DOME',
    'THE NEURAL AMPLIFIER', 'THE MARITIME CONTROL CENTER', 'THE PLANETARY DATALINKS',
)
DESTINATIONS = (
    ('RESET TO UNBUILT', None, None), ('SET TO DESTROYED', None, None), (TARGET, 'GAIANS', (28, 12)),
    ('VIRGIN SOIL', 'GAIANS', (23, 13)), ('SPARTA COMMAND', 'SPARTANS', (22, 26)),
    ('IRONHOLM', 'SPARTANS', (23, 21)), ('BUNKER 118', 'SPARTANS', (30, 20)),
    ('U.N. HEALTH AUTHORITY', 'PEACEKEEPERS', (5, 19)),
)
Paint, editor, stock = compact.Paint, conquer.editor, conquer.stock


def fingerprint():
    digest = sha256((conquer.fingerprint() + reports.fingerprint() + camera.fingerprint()).encode())
    for path in (Path(__file__), CASES, PREFIX, Path(population.__file__), Path(compact.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def locations(p, record=None):
    return {**p.location(), **(record or {})}


def camera_state(driver):
    with closing(conquer.native.ClassicMemory(driver)) as memory:
        return camera.read_camera(memory)


def map_view(image, ocr, mode):
    p = Paint(image, ocr)
    active = mode == 'editor-active'
    captured = mode in ('captured', 'closed')
    shift = 0 if active else 48
    ink = conquer.OWNED_LABEL if captured else conquer.FOREIGN_LABEL
    p.text('target-city', TARGET, (471, 277 + shift, 594, 292 + shift), ink)
    p.text('objective', '(OBJECTIVE: SCOUT PATROL)' if captured else 'OBJECTIVE',
           (449, 291 + shift, 611, 307 + shift), ink)
    # The boundary shades alternate by one pixel. Use the stable interior shades of the painted base.
    clip = {'clipped': True, 'clip_reason': 'Stationed Rover'} if captured else {}
    p.add('target-map-anchor', 'image', "Gaia's High Garden map marker", (508, 239 + shift, 553, 278 + shift),
          {(92, 89, 31), (162, 137, 58), (160, 100, 55)}, 'painted-map-anchor', **clip)
    view = {}
    if mode in ('editor-active', 'editor-off'):
        area = (497, 589, 547, 674)
        observed = bool(EDITOR_TOOL_INKS & set(image.crop(area).getdata()))
        if observed != active:
            raise VisionError('Original Scenario Editor toolbar visibility differs')
        if active:
            p.add('editor-palette', 'group', 'Scenario Editor color palette', area, EDITOR_TOOL_INKS, 'painted-control')
            tool = conquer.label(image, ocr, (543, 603, 715, 616), 'EDITING: ELEVATIONS',
                                 ink={editor.EDITOR_GREEN})
            p.put('editor-tool', 'text', tool['label'], tool['bounds'], 'glyph-pixels')
        view['editor_tools_visible'] = observed
    hud_mode = {'editor-active': 'ready', 'editor-off': 'ready', 'ready': 'ready', 'damaged': 'damage-map',
                'captured': 'captured', 'closed': 'closed'}[mode]
    return locations(p, {**view, 'campaign': conquer.viewport(image, ocr),
                         'rover': conquer.rover_hud(image, ocr, {'view': hud_mode})})


def editor_city(image, ocr, assigned):
    p = Paint(image, ocr)
    for identity, title, region in (
        ('city-title', 'Gaian city title pane', (261, 573, 765, 627)),
        ('facilities', 'Base Facilities pane', (707, 97, 850, 323)),
        ('resources', 'Resource flows', (314, 325, 848, 415)),
        ('inhabitants', 'Inhabitants pane', (264, 622, 763, 685)),
        ('forces-supported', 'Forces Supported pane', (781, 569, 1019, 765)),
    ):
        p.frame(identity, title, region)
    p.text('city-name', TARGET + ' (GAIANS)', (291, 585, 732, 620), conquer.FOREIGN_LABEL, 'city-title')
    p.text('facilities-heading', 'BASE FACILITIES', (718, 102, 839, 120), (53, 61, 115), 'facilities')
    p.button('edit-base', 'EDIT BASE', (716, 293, 846, 320), 'facilities')
    p.button('city-ok', 'OK', (526, 509, 772, 539))
    link_area = (718, 124, 837, 139)
    if assigned:
        p.text('project-entry', 'THE WEATHER', link_area, FACILITIES, 'facilities')
    elif FACILITIES in set(image.crop(link_area).getdata()):
        raise VisionError('Original target already shows a completed project')
    return locations(p, {'city_slot': 1, 'faction_slot': 1, 'project_installed': assigned,
                         'inhabitants': population.citizen_portraits(image, 2)})


def edit_menu(image, ocr):
    p = Paint(image, ocr)
    p.add('edit-menu', 'menu', 'Edit Base', (487, 307, 781, 690), population.MENU_FACE, 'painted-menu')
    for index, label in enumerate(population.MENU_ROWS):
        y = 308 + 20 * index
        if label is None:
            continue
        label = 'CLEAR OBJECTIVE FLAG' if index == 8 else label
        identity = 'edit-secret-projects' if label == 'EDIT SECRET PROJECTS' else f'row-{index}'
        p.add(identity, 'menuitem', label, (488, y, 781, y + 20), population.MENU_FACE, 'painted-menu-row',
              'edit-menu')
        p.text(identity + '-label', label, (496, y + 2, 748, y + 20), BRIGHT, identity, verify=index == 11)
    return p.location()


def choice_row(p, identity, label, active, left, right, y, label_stop, parent):
    fill = editor.SELECTED if active else editor.NORMAL
    if p.image.getpixel((left + 387, y + 7)) not in fill:
        raise VisionError(f'Original choice focus differs at {label}')
    choice = p.add(identity, 'option', label, (left, y, right, y + 19), fill, 'painted-selection', parent, selected=active)
    p.text(identity + '-label', label, (left + 5, y + 1, label_stop, y + 17), editor.BLACK, identity,
           alternates={'THE COMMAND NEXUS': ('THE GOMMAND NEXUS',), 'IRONHOLM': ('LRONHOLM',)}.get(label, ()))
    return choice


def project_picker(image, ocr, focus):
    p = Paint(image, ocr)
    p.frame('chooser', 'Original Secret Project chooser', (187, 225, 840, 535), colors={editor.OUTLINE})
    p.text('title', 'SELECT A PROJECT', (425, 239, 600, 261), parent='chooser')
    tooltip = 'edit-base-tooltip'
    p.add(tooltip, 'tooltip', 'Edit Base tooltip', (654, 281, 906, 297), {(255, 255, 255)}, 'painted-frame')
    p.text('tooltip-label', 'EDIT: EDIT THIS BASE WHEN CREATING A SCENARIO', (657, 284, 903, 294),
           (255, 255, 255), tooltip, alternates=('EDIT: EDIT THIS BASE WHEN CREATINO A SCENARIC',))
    visible_status = ((701, 270, 801, 282), (701, 296, 801, 306))
    for index, label in enumerate(STOCK_PROJECTS):
        y = 269 + 19 * index
        identity = f'project-{index}'
        choice_row(p, identity, label, index == focus, 199, 803, y, 480, 'chooser')
        if index < len(visible_status):
            p.add(identity + '-status', 'text', 'Visible availability status', visible_status[index],
                  {editor.BLACK}, 'glyph-pixels', identity, clipped=True, clip_reason='Edit Base tooltip')
        else:
            status = 'AVAILABLE' if index == 2 else 'NOT AVAILABLE'
            p.text(identity + '-status', status, (701, y + 1, 801, y + 17), editor.BLACK, identity)
    scroll = {(53, 61, 115), (17, 50, 79), (11, 18, 24), (13, 28, 48)}
    for identity, region, clipped in (
        ('scroll-up', (800, 269, 824, 282), True), ('scroll-thumb', (800, 296, 824, 325), True),
        ('scroll-down', (800, 474, 824, 500), False),
    ):
        scope = {'clipped': True, 'clip_reason': 'Edit Base tooltip'} if clipped else {}
        p.add(identity, 'scrollbar', identity.replace('-', ' '), region, scroll, 'painted-control', 'chooser', **scope)
    p.button('ok', 'OK', (199, 506, 509, 534), 'chooser')
    p.button('cancel', 'CANCEL', (513, 506, 823, 534), 'chooser')
    return locations(p, {'focus': STOCK_PROJECTS[focus]})


def destination_picker(image, ocr, focus):
    p = Paint(image, ocr)
    p.frame('chooser', 'Original project location or status chooser', (120, 263, 905, 506), colors={editor.OUTLINE})
    p.text('title', f'SELECT LOC/STATUS OF PROJECT ({PROJECT})', (286, 274, 738, 299), parent='chooser')
    for index, (label, faction, tile) in enumerate(DESTINATIONS):
        y = 306 + 19 * index
        identity = f'destination-{index}'
        choice = choice_row(p, identity, label, index == focus, 135, 887, y, 399, 'chooser')
        if faction:
            p.text(identity + '-owner', faction, (775, y + 1, 885, y + 17), editor.BLACK, identity,
                   alternates=('PEACEKEEPER', 'PEACEKEEOERS') if faction == 'PEACEKEEPERS' else ())
            choice['tile_xy'] = list(tile)
    p.button('ok', 'OK', (135, 466, 512, 499), 'chooser')
    p.button('cancel', 'CANCEL', (514, 466, 890, 499), 'chooser')
    return locations(p, {'focus': DESTINATIONS[focus][0]})


def project_report(image, ocr, owner, focused):
    p = Paint(image, ocr)
    for identity, label, region in (
        ('report-title', 'Secret Project Reports heading pane', (188, 4, 836, 30)),
        ('report-main', 'Secret Project Reports list pane', (188, 29, 837, 505)),
        ('description', 'Project Description pane', (2, 566, 244, 763)),
        ('summary', 'Spartan project report summary pane', (261, 577, 765, 689)),
        ('locator', 'Base Locator pane', (778, 565, 1021, 723)),
    ):
        p.frame(identity, label, region, colors=reports.hq.FRAME)
    p.text('report-heading', TITLE, (381, 8, 644, 28), BLUE, 'report-title')
    p.text('summary-heading', TITLE + ', M.Y. 2169', (380, 581, 728, 603), BLUE, 'summary',
           alternates=(TITLE + ', N.Y. 2169',))
    area = (192, 30, 513, 87)
    selection = reports.layout.SELECTED_GREEN in set(image.crop(area).getdata())
    if selection != focused:
        raise VisionError('Original project report row focus differs')
    p.add('project-row', 'option', PROJECT, area,
          {reports.layout.SELECTED_GREEN if selection else reports.layout.ROW_EDGE}, 'painted-selection',
          'report-main', selected=focused)
    p.add('project-icon', 'image', PROJECT, (193, 31, 247, 85), {reports.ARTWORK}, 'painted-art', 'project-row')
    ink = conquer.FOREIGN_LABEL if owner == 'GAIANS' else conquer.OWNED_LABEL
    p.text('project-name', PROJECT, (250, 34, 446, 50), ink, 'project-row')
    p.text('base-name', TARGET, (250, 48, 427, 64), ink, 'project-row')
    p.text('project-owner', owner, (248, 64, 322, 77), ink, 'project-row')
    others = (514, 31, 831, 502), (193, 87, 514, 502)
    if any(not {conquer.OWNED_LABEL, conquer.FOREIGN_LABEL, reports.ARTWORK}.isdisjoint(image.crop(r).getdata())
           for r in others):
        raise VisionError('Original project report has an unexpected second card')
    p.text('description-label', 'PROJECT DESCRIPTION', (15, 571, 225, 595), BLUE, 'description')
    text_region = (10, 596, 242, 751)
    for index, bounds in enumerate(reports.text_lines(image, text_region, 6 if focused else 2), 1):
        p.put(f'description-line-{index}', 'text', 'Project description line', bounds, 'glyph-pixels', 'description')
    p.text('locator-label', 'BASE LOCATOR', (817, 571, 988, 595), BLUE, 'locator')
    p.button('datalinks', 'DATALINKS', (263, 506, 512, 535))
    p.button('close', 'CLOSE', (513, 506, 762, 535))
    return locations(p, {'owner': owner, 'base_slot': 1, 'tile_xy': list(conquer.DESTINATION),
                         'campaign': conquer.viewport(image, ocr), 'report_icons': reports.hq.report_icons(image, 3)})


def seize_notice(image, ocr):
    p = Paint(image, ocr)
    p.frame('notice', 'Original Security Chief project seizure', (170, 254, 854, 549), colors={editor.OUTLINE})
    p.text('title', 'SECURITY CHIEF', (442, 261, 592, 280), parent='notice')
    p.frame('body', 'Project-seizure statement pane', (380, 284, 849, 318), 'notice', {editor.OUTLINE})
    p.text('message', 'OUR FORCES HAVE SEIZED CONTROL OF THE WEATHER PARADIGM!', (386, 289, 829, 315),
           editor.BLUE, 'body')
    art = reports.spatial.measure_bounds(image, (175, 285, 377, 408), lambda rgb: max(rgb) >= 32)
    p.put('portrait', 'image', 'Original Security Chief illustration', art, 'painted-art', 'notice')
    p.button('ok', 'OK', (179, 417, 843, 447), 'notice')
    return locations(p, {'campaign': conquer.viewport(image, ocr)})


def captured_city(image, ocr, tab):
    p = Paint(image, ocr)
    p.text('project-entry', 'THE WEATHER', (718, 124, 837, 139), FACILITIES, 'facilities')
    current = conquer.city(image, ocr, tab)
    return locations(p, {'city': current, 'selected_tab': tab, 'project_installed': True, 'faction_slot': 5})


def click(driver, layout, identity):
    bounds, = (entry['bounds'] for entry in layout['elements'] if entry['id'] == identity)
    left, top, right, bottom = bounds
    conquer.press(driver, [[(left + right) // 2, (top + bottom) // 2]])


def settle(driver, ocr, folder, phase, reader, *args):
    return stock.landing.settled(driver, ocr, folder / f'{phase}.png', lambda image: reader(image, ocr, *args))


def reproduce_prefix(driver, ocr, folder, steps, frozen, boundary):
    driver.start()
    title = stock.classic.settled(driver, ocr, folder / 'title.png', stock.classic.MAIN_CENTERS, 'START GAME', 0)
    if title != frozen['title']['locations']:
        raise ProtocolError('Original title differs from the frozen Conquer capture')
    for index, row in enumerate(steps, 2):
        identity = row['id']
        conquer.press(driver, row['actions'])
        view = settle(driver, ocr, folder, identity, conquer.observe, row)
        observed = {'id': identity, 'view': row['view'], 'locations': view}
        if row.get('world'):
            observed['world'] = conquer.read_world(driver)
        if observed != frozen[identity]:
            raise ProtocolError(f'Original Conquer capture prefix differs at {identity}')
        if identity == boundary:
            return index
    raise ProtocolError('Original Conquer has no declared pre-combat boundary')


def route(driver, ocr, folder, frozen, declared):
    trace = []
    before = frozen['before-attack']['world']
    defeated = frozen['defender-defeated']['world']
    seized = deepcopy(frozen['ordinary-entry-captures-base']['world'])
    seized['bases'][1]['owner'] = before['bases'][1]['owner']
    seized['players'] = defeated['players']
    captured = frozen['ordinary-entry-captures-base']['world']
    returned = frozen['captured-map']['world']

    def observe(identity, reader, *args, world=before):
        view = settle(driver, ocr, folder, identity, reader, *args)
        actual = conquer.read_world(driver)
        point = {'id': identity, 'locations': view, 'world': actual, 'camera': camera_state(driver)}
        (folder / f'{identity}-private-state.json').write_text(canonical(point) + '\n')
        if actual != world:
            raise ProtocolError(f'Original project capture world differs at {identity}')
        trace.append(point)
        return view

    def open_report(identity, owner, expected):
        conquer.press(driver, [[63, 538], [27, 376], [278, 590]])
        return observe(identity, project_report, owner, False, world=expected)

    def open_city(map_layout):
        l, t, r, b = next(row['bounds'] for row in map_layout['elements'] if row['id'] == 'target-map-anchor')
        conquer.press(driver, [{'double': [(l + r) // 2, (t + b) // 2]}])

    conquer.press(driver, ['ctrl+k'])
    editing = observe('editor-active', map_view, 'editor-active')
    open_city(editing)
    city = observe('foreign-city-before-project', editor_city, False)
    click(driver, city, 'edit-base')
    subprocess.run(['xdotool', 'mousemove', '100', '180'], env=driver.env, check=True, timeout=10)
    choices = observe('foreign-city-edit-base', edit_menu)
    click(driver, choices, 'edit-secret-projects')
    subprocess.run(['xdotool', 'mousemove', '100', '180'], env=driver.env, check=True, timeout=10)
    inventory = observe('project-picker', project_picker, 0)
    click(driver, inventory, 'project-2')
    focused = observe('weather-paradigm-focused', project_picker, 2)
    click(driver, focused, 'ok')
    destinations = observe('project-location-picker', destination_picker, 0)
    click(driver, destinations, 'destination-2')
    target = observe('high-garden-focused', destination_picker, 2)
    click(driver, target, 'ok')
    installed = observe('gaian-city-project-installed', editor_city, True)
    click(driver, installed, 'city-ok')
    conquer.press(driver, ['ctrl+k'])
    observe('editor-deactivated', map_view, 'editor-off')
    report = open_report('gaian-project-before-combat', 'GAIANS', before)
    click(driver, report, 'project-row')
    selected = observe('gaian-project-focused', project_report, 'GAIANS', True)
    click(driver, selected, 'close')
    observe('restored-combat-ready', map_view, 'ready')
    seed = conquer.seed(driver, folder, declared['seed'])
    conquer.press(driver, ['KP_Up'])
    guide = observe('defender-defeated', conquer.guide, True, world=defeated)
    l, t, r, b = guide['close']['bounds']
    conquer.press(driver, [[(l + r) // 2, (t + b) // 2]])
    observe('rover-still-outside', map_view, 'damaged', world=defeated)
    retained = open_report('gaian-project-after-defeat', 'GAIANS', defeated)
    click(driver, retained, 'close')
    conquer.press(driver, ['KP_Up'])
    transfer = observe('project-seizure-notice', seize_notice, world=seized)
    click(driver, transfer, 'ok')
    capture = observe('city-seizure-notice', conquer.observe, {'view': 'capture'}, world=captured)
    l, t, r, b = capture['ok']['bounds']
    conquer.press(driver, [[(l + r) // 2, (t + b) // 2], 'Return'])
    map_after = observe('spartan-captured-map', map_view, 'captured', world=returned)
    report = open_report('spartan-project-after-capture', 'SPARTANS', returned)
    click(driver, report, 'project-row')
    selected = observe('spartan-project-focused', project_report, 'SPARTANS', True, world=returned)
    click(driver, selected, 'close')
    open_city(map_after)
    conquer.press(driver, [[380, 309]])
    observe('captured-resource-project', captured_city, 'resource', world=returned)
    conquer.press(driver, [[511, 309]])
    observe('captured-support-project', captured_city, 'support', world=returned)
    conquer.press(driver, [[650, 524]])
    observe('captured-city-closed', map_view, 'closed', world=returned)
    return trace, seed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    cases = read_json(CASES)
    if load_request() != probe_request(cases):
        raise ProtocolError('Expected the declared Classic original Secret Project capture case')
    case, = cases['cases']
    source, = read_json(conquer.CASES)['cases']
    spec = case['input']
    declared = source['input']
    if (spec['source_case'], spec['target_city'], spec['target_tile'], spec['project']) != (
        source['id'], conquer.TARGET, conquer.DESTINATION, PROJECT.title(),
    ):
        raise ProtocolError('Original project fixture does not match the declared Conquer target')
    prior, = validate_observations(read_json(PREFIX), read_json(conquer.CASES)).values()
    frozen = {point['id']: point for point in prior['trace']}
    before = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-project-capture-', dir=args.artifacts))
    with ExitStack() as context:
        ocr = context.enter_context(closing(stock.MenuVision()))
        driver = context.enter_context(closing(stock.classic.ClassicDriver(args.assets, args.wine, folder)))
        scenario = driver.executable.parent / 'scenarios' / declared['asset']
        if sha256(scenario.read_bytes()).hexdigest() != declared['asset_sha256']:
            raise ProtocolError('Original shipped Conquer scenario differs')
        steps = reproduce_prefix(driver, ocr, folder, declared['steps'], frozen, spec['source_boundary'])
        trace, seeds = route(driver, ocr, folder, frozen, declared)
        if sha256(scenario.read_bytes()).hexdigest() != declared['asset_sha256']:
            raise ProtocolError('Original research changed the private scenario bytes')
        reference = dict(driver.metadata, contract=case['algorithm'], adapter_sha256=before,
                         ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    if fingerprint() != before:
        raise ProtocolError('Original project capture recorder changed during recording')
    output = {'space': conquer.spatial.VIEWPORT_SPACE, 'size': spec['viewport'],
              'source': {'case': source['id'], 'checkpoints': steps, 'boundary': spec['source_boundary'],
                         'observation_sha256': sha256(PREFIX.read_bytes()).hexdigest(),
                         'shipped_scenario_sha256': declared['asset_sha256'], 'scenario_bytes_preserved': True},
              'rng_fixture': {'seed': declared['seed'], 'checkpoint': 'restored-combat-ready', 'readback': seeds},
              'trace': trace}
    (folder / 'normalized-observations.json').write_text(canonical(output) + '\n')
    write_response(reference, [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
