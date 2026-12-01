#!/usr/bin/env python3
"""Measure the original compact Classic Human Genome Project citizen changes."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_city_cycle_viewport_original as cycle
from ui import classic_city_citizen_viewport_original as citizens
from ui import classic_secret_project_completion_viewport_original as completion
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-genome-citizen-effect-viewport.json'
PREFIX = UI / 'observations/smac-gog-classic-secret-project-completion-viewport.json'
CLASSIC, startup, first = completion.CLASSIC, completion.startup, completion.first
Paint, editor, paint = completion.Paint, first.editor, completion.paint
project, native = completion.project, completion.native
GAIA, BUNKER, SPARTA, IRONHOLM = 1, 3, 0, 2
GAIAN_INK = (16, 228, 0)
OWNED_INK = (137, 166, 166)
WORKER = (224, 192, 96)
TALENT = (202, 220, 211)
MOODS = {WORKER: 'Content', TALENT: 'Talent'}
FLOWS = {
    SPARTA: ((6, 4, 2), (3, 0, 3), (3, 0, 3)),
    IRONHOLM: ((4, 2, 2), (2, 1, 1), (1, 0, 1)),
    BUNKER: ((3, 2, 1), (1, 0, 1), (1, 0, 1)),
}


def fingerprint():
    digest = sha256((completion.fingerprint() + cycle.fingerprint() + citizens.fingerprint()).encode())
    for path in (Path(__file__), CASES, PREFIX):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def city_context(p, base, tab, completed):
    rival = base['slot'] == GAIA
    name = "GAIA'S HIGH GARDEN (GAIANS)" if rival else base['name'].upper()
    ink = GAIAN_INK if rival else OWNED_INK
    for identity, label, region in (
        ('city-title', 'City title pane', (255, 400, 543, 454)),
        ('facilities', 'Base Facilities pane', (598, 29, 737, 258)),
        ('resources', 'Resource flows', (203, 257, 737, 328)),
        ('production', 'Production pane', (3, 398, 138, 594)),
        ('inhabitants', 'Inhabitants pane', (255, 452, 539, 516)),
        ('support', 'Forces Supported pane', (551, 396, 799, 596)),
        ('queue', 'Production queue', (138, 401, 241, 594)),
    ):
        p.frame(identity, label, region)
    p.text('city-name', name, (290, 417, 511, 450), ink, 'city-title',
           alternates=('LRONHOLM',) if base['slot'] == IRONHOLM else ())
    for label, x in zip(cycle.CITY.TAB_LABELS, (204, 334, 464), strict=True):
        active = p.image.getpixel((x + 6, 244)) in cycle.CITY.original_city.city.SELECTED_TAB
        if active != (label == tab):
            raise VisionError(f'Original city tab focus differs at {label}')
        key = label.lower() + '-tab'
        p.add(key, 'tab', label, (x, 232, x + 130, 256), editor.SELECTED if active else editor.NORMAL,
              'painted-selection', selected=active)
        p.text(key + '-label', label, (x + 14, 235, x + 115, 252), editor.BLACK, key)
    for identity, label, region in cycle.ARROWS:
        p.add(identity, 'button', label, region, cycle.CITY.PLATE, 'painted-control', 'city-title')
    p.button('rename', 'RENAME', (225, 351, 408, 377))
    p.button('close-city', 'OK', (408, 351, 590, 377))
    if rival:
        p.button('edit-base', 'EDIT BASE', (605, 228, 732, 254), 'facilities')
    year, energy = (2170, 83 if rival else 91) if completed else (2169, 87 if rival else 91)
    p.text('year', f'M.Y. {year}', (68, 301, 135, 317), (120, 164, 212), alternates=(str(year),))
    p.text('energy', f'ENERGY: {energy}', (68, 315, 145, 329), (120, 164, 212),
           alternates=(str(energy),))


def portraits(p, population, top, large, first_talent, parent):
    start, stride, width, height, point_x, point_y = (267, 48, 40, 50, 1, 5) if large else (204, 31, 31, 38, 1, 5)
    labels = []
    for index in range(population):
        left = start + stride * index
        ink = p.image.getpixel((left + point_x, top + point_y))
        expected = 'Talent' if index == 0 and first_talent else 'Content'
        if MOODS.get(ink) != expected:
            raise VisionError(f'Original citizen portrait differs in {parent} at slot {index}')
        p.add(f'{parent}-portrait-{index}', 'image', expected, (left, top, left + width, top + height), {ink},
              'painted-portrait-frame', parent)
        labels.append(expected)
    return labels


def city_view(image, ocr, base, tab, completed):
    p = Paint(image, ocr)
    city_context(p, base, tab, completed)
    slot, population = base['slot'], base['population']
    affected = completed and slot != GAIA
    inhabitants = portraits(p, population, 459, True, affected, 'inhabitants')
    modifiers = []
    if tab == 'PSYCH':
        p.frame('psych-pane', 'Psych pane', (198, 29, 603, 258))
        p.text('unmodified', 'UNMODIFIED', (460, 41, 557, 63), (235, 235, 235), 'psych-pane')
        unmodified = portraits(p, population, 35, False, False, 'unmodified')
        modifiers.append({'label': 'Unmodified', 'portraits': unmodified})
        if affected:
            p.text('secret-projects', 'SECRET PROJECTS', (450, 82, 554, 103), (235, 235, 235), 'psych-pane')
            adjusted = portraits(p, population, 74, False, True, 'secret-projects')
            modifiers.append({'label': 'Secret Projects', 'portraits': adjusted})
        elif (235, 235, 235) in set(image.crop((448, 79, 555, 105)).getdata()):
            raise VisionError('Original unmodified Psych pane shows a second modifier')
    values = FLOWS[slot] if slot in FLOWS else ((5 if completed else 4, 4, 1 if completed else 0), (1, 0, 1), (1, 0, 1))
    flows = {}
    for index, (key, ink, surplus_ink, numbers) in enumerate(zip(
        ('nutrients', 'minerals', 'energy'), ((116, 156, 56), (144, 184, 228), (224, 156, 28)),
        ((184, 192, 96), (176, 212, 235), (232, 212, 140)), values, strict=True,
    )):
        intake, used, surplus = numbers
        top = 263 + 21 * index
        p.text(key + '-flow', f'{intake:03}-{used:03}', (340, top, 399, top + 18), ink, 'resources')
        sign = f'+{surplus:03}' if surplus else '+000'
        p.text(key + '-surplus', sign, (610, top, 653, top + 18), surplus_ink, 'resources')
        flows[key] = list(numbers)
    if slot == BUNKER and completed:
        p.text('built-project', 'THE HUMAN GENOME', (599, 70, 721, 83), (59, 111, 128), 'facilities')
    return {**p.location(), 'city_slot': slot, 'faction_slot': base['owner'], 'selected_tab': tab,
            'mission_year': 2170 if completed else 2169, 'population': population,
            'inhabitants': inhabitants, 'psych': modifiers, 'flows': flows}


def foreign_map(image, ocr, phase):
    p = Paint(image, ocr)
    year = 2170 if phase == 'after' else 2169
    p.text('year', f'MISSION YEAR {year}', (560, 558, 675, 573), completion.hud.TEAL_TEXT)
    p.text('editor-state', 'SCENARIO EDITOR ACTIVATED.', (300, 357, 497, 375), completion.editor_view.STATUS_INK)
    gaia = p.text('gaian-label', "GAIA'S HIGH GARDEN", (254, 35, 610, 56), GAIAN_INK)
    glyph_x, _, right, _ = gaia['bounds']
    middle = (glyph_x + right) // 2
    p.add('gaian-base', 'image', "Gaia's High Garden map marker", (middle - 19, 3, middle + 30, 37),
          {(113, 103, 15), (220, 172, 52), (92, 89, 31)}, 'painted-map-anchor')
    return p.location()


def locator(image, ocr):
    p = Paint(image, ocr)
    p.frame('locator', 'Base Locator', (152, 89, 648, 184))
    p.text('title', 'SELECT BASE TO FIND', (307, 96, 488, 111), parent='locator')
    names = {name.replace(' ', ''): name for name in ('BUNKER 118', 'IRONHOLM', 'SPARTA COMMAND')}
    found = set()
    for index in range(3):
        y = 124 + index * 19
        label_area = (164, y + 2, 316, y + 16)
        raw = paint.text(image, label_area, editor.BLACK, ocr, compact=True).replace(' ', '')
        raw = 'IRONHOLM' if raw == 'LRONHOLM' else raw
        if raw not in names or raw in found:
            raise VisionError(f'Original Base Locator row reads {raw!r}')
        found.add(raw)
        key = 'bunker' if raw.startswith('BUNKER') else f'row-{index}'
        selected = image.getpixel((535, y + 6)) in editor.SELECTED
        p.add(key, 'option', names[raw], (158, y, 640, y + 18), editor.SELECTED if selected else editor.NORMAL,
              'painted-selection', 'locator', selected=selected)
        p.text(key + '-label', names[raw], label_area, editor.BLACK, key, verify=False)
        area = (561, y + 2, 637, y + 16)
        distance = paint.text(image, area, editor.BLACK, ocr).strip()
        p.text(key + '-distance', distance, area, editor.BLACK, key, verify=False)
    for index, (key, _, label) in enumerate(cycle.locator.CONTROLS):
        x = 162 + 80 * index
        p.button(key, label, (x, 189, x + 79, 214), 'locator')
    return p.location()


def camera_state(driver):
    with closing(native.ClassicMemory(driver)) as memory:
        return cycle.locator.camera.read_camera(memory)


def city_survey(driver, ocr, folder, frozen, starting_view, phase):
    completed = phase == 'after'
    trace = []
    expected = (frozen['world'], frozen['waypoints'], frozen['tiles'])
    masks = first.read_facilities(driver, frozen['world'])
    allocations = citizens.read_allocations(driver, frozen['world'])

    def observe(identity, reader, *args):
        stage = f'{phase}-{identity}'
        view = startup.settled(driver, ocr, folder, stage, reader, ocr, *args)
        world, waypoints, tiles = project.world(driver, frozen['world'])
        actual = (world, waypoints, tiles)
        if actual != expected or first.read_facilities(driver, world) != masks or citizens.read_allocations(driver, world) != allocations:
            raise ProtocolError(f'Original citizen observation changed guarded native state at {stage}')
        point = {'id': stage, 'locations': view, 'world': world, 'waypoints': waypoints, 'tiles': tiles,
                 'camera': camera_state(driver), 'allocations': allocations}
        (folder / f'{stage}-private-state.json').write_text(canonical(point) + '\n')
        trace.append(point)
        return view

    def click(view, key):
        selected, = (element for element in view['elements'] if element['id'] == key)
        startup.click(driver, selected['bounds'])

    def city(identity, slot, tab):
        return observe(identity, city_view, frozen['world']['bases'][slot], tab, completed)

    def visit_foreign(base_view):
        click(base_view, 'close-city')
        completion.editor_view.key(driver, 'ctrl+k')
        map_view = observe('editor-gaian-map', foreign_map, phase)
        marker, = (element for element in map_view['elements'] if element['id'] == 'gaian-base')
        left, top, right, bottom = marker['bounds']
        point = [(left + right) // 2, (top + bottom) // 2]
        CLASSIC.saved.first.press(driver, [{'double': point}])
        gaian = city('gaian-resource', GAIA, 'RESOURCE')
        click(gaian, 'psych-tab')
        gaian = city('gaian-psych', GAIA, 'PSYCH')
        click(gaian, 'close-city')
        completion.editor_view.key(driver, 'ctrl+k')
        completion.editor_view.key(driver, 'ctrl+b')
        choices = observe('base-locator', locator)
        if not any(row['id'] == 'bunker' and row.get('selected') for row in choices['elements']):
            click(choices, 'bunker')
            choices = observe('bunker-locator-focused', locator)
        click(choices, 'zoom')
        bunker = city('bunker-psych-return', BUNKER, 'PSYCH')
        click(bunker, 'resource-tab')
        return city('bunker-restored', BUNKER, 'RESOURCE')

    click(starting_view, 'psych-tab')
    view = city('bunker-psych', BUNKER, 'PSYCH')
    for slot, identity in ((SPARTA, 'sparta-psych'), (IRONHOLM, 'ironholm-psych'), (BUNKER, 'bunker-psych-cycle')):
        click(view, 'previous-base')
        view = city(identity, slot, 'PSYCH')
    click(view, 'resource-tab')
    view = city('bunker-resource', BUNKER, 'RESOURCE')
    visit_foreign(view)
    return trace


def capture(args, directory, spec):
    files = ('source', 'first-link', 'contribution', 'completion', 'before', 'after')
    source, compact, funded, follow, before, after = (directory / name for name in files)
    for folder in (source, compact, funded, follow, before, after):
        folder.mkdir()
    maps, = validate_observations(read_json(first.PREFIX), read_json(first.explore.CASES)).values()
    first_link, = validate_observations(read_json(project.PREFIX), read_json(first.CASES)).values()
    contribution, = validate_observations(read_json(completion.PREFIX), read_json(project.CASES)).values()
    frozen, = validate_observations(read_json(PREFIX), read_json(completion.CASES)).values()
    first_case, = read_json(first.CASES)['cases']
    fund_case, = read_json(project.CASES)['cases']
    completion_case, = read_json(completion.CASES)['cases']
    if (completion_case['id'], len(frozen['trace'])) != (spec['source_case'], spec['source_checkpoints']):
        raise ProtocolError('Original Genome citizen case requires the fixed project completion case')
    base = maps['trace'][0]
    menu, = (row['bounds'] for row in base['locations']['elements'] if row['id'] == 'menu')
    with ExitStack() as context:
        ocr = context.enter_context(closing(CLASSIC.controls.vision.MenuVision()))
        save, stages, title_steps, metadata = CLASSIC.source_save.source_capture(args, ocr, source, first_case['input'])
        driver = context.enter_context(closing(CLASSIC.viewport.classic_800(args.assets, args.wine, compact)))
        copy = driver.executable.parent / 'saves' / CLASSIC.original_map.FILE
        if copy.exists():
            raise ProtocolError('Original Genome fixture save destination already exists')
        copy.parent.mkdir(exist_ok=True)
        shutil.copyfile(save, copy)
        startup.load_conquer(driver, ocr, compact)
        link, rng = first.route(driver, ocr, compact, stages[-1]['world'], first_case['input'], base)
        if (link, rng, title_steps, len(stages), metadata['executable_sha256']) != (
            first_link['trace'], first_link['rng_fixture'], first_link['source']['launch_checkpoints'],
            first_link['source']['save_checkpoints'], first_link['source']['executable_sha256'],
        ):
            raise ProtocolError('Original Genome citizen first-link source differs')
        funding = project.route(driver, ocr, funded, link[-1], fund_case['input'], menu)
        if funding != contribution['trace']:
            raise ProtocolError('Original Genome citizen contribution source differs')
        prior = city_survey(driver, ocr, before, funding[-1], funding[-1]['locations'], 'before')
        completed, receipt = completion.route(driver, ocr, follow, funding[-1], completion_case['input'], menu)
        if (completed, receipt) != (frozen['trace'], frozen['rng_fixture']):
            raise ProtocolError('Original project completion differs after the read-only Psych surveys')
        later = city_survey(driver, ocr, after, completed[-1], completed[-1]['locations'], 'after')
        if copy.read_bytes() != save.read_bytes():
            raise ProtocolError('Original Genome citizen observations changed private source save bytes')
        reference = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return reference, {'space': project.picker.spatial.VIEWPORT_SPACE, 'size': spec['viewport'],
                       'source': {'case': completion_case['id'], 'checkpoints': len(completed),
                                  'title_steps': title_steps, 'save_steps': len(stages), 'first_link_steps': len(link),
                                  'contribution_steps': len(funding), 'bytes_preserved': True,
                                  'observation_sha256': sha256(PREFIX.read_bytes()).hexdigest()},
                       'rng_fixtures': {'first_link': rng, 'project_completion': receipt}, 'trace': prior + later}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    cases = read_json(CASES)
    if load_request() != probe_request(cases):
        raise ProtocolError('Expected the declared original compact Genome citizen case')
    case, = cases['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='classic-genome-citizens-800-', dir=args.artifacts))
    metadata, output = capture(args, directory, case['input'])
    if fingerprint() != before:
        raise ProtocolError('Original Genome citizen recorder changed during capture')
    (directory / 'normalized-observations.json').write_text(canonical(output) + '\n')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
