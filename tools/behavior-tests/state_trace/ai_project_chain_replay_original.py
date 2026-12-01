#!/usr/bin/env python3
"""Observe two consecutive opponent project notices after an original MY2471 Load."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import struct
import sys
import tempfile

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_believer_reload_original as prior
from state_trace import ai_hive_probe_hunter_seeker_original as registry
from state_trace import ai_project_chain_replay_contract as contract
from ui.vision import VisionError


original, paint, campaign, shared = prior.original, prior.paint, prior.campaign, contract.shared
NOTICES = (
    ('weather-nearing', 'SECURITY CHIEF', 259, (384, 311, 843, 332), 'NEARING A MAJOR BREAKTHROUGH!', 419),
    ('weather-completed', 'OPERATIONS DIRECTOR', 204, (385, 451, 843, 477), 'BUILDS THE WEATHER PARADIGM', 485),
    ('merchant-authorized', 'NETFLASH!', 259, (384, 311, 843, 332), 'THE MERCHANT EXCHANGE', 419),
)


def adapter_sha256():
    digest = sha256(prior.adapter_sha256().encode())
    for path in (SOURCE, Path(contract.__file__), contract.CASES, Path(registry.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def input_receipts(folder, fixture):
    save, source = fixture['save'], fixture['campaign']
    private = prior.private_source
    path = private(folder / save['name'], save['sha256'])
    receipt = read_json(private(folder / 'save-370.private.json', save['receipt_sha256']))
    session = read_json(private(folder / 'session.private.json', source['session_sha256']))
    if (path.stat().st_size != save['byte_count'] or Path(receipt['path']).name != path.name or
            any(receipt[key] != save[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            receipt['year'] != fixture['years'][0] or
            any(session[key] != source[key] for key in ('source_sha256', 'map_sha256', 'seed', 'viewport')) or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__))):
        raise ProtocolError('Original project replay source does not match the sealed receipt')
    worlds = {year: read_json(private(folder / f'my{year}.private.json', fixture['primary_world_sha256'][str(year)]))['state']
              for year in fixture['years']}
    return path, session, worlds


def load(driver, vision, folder, save, fixture):
    frame = folder / 'fresh-original-map.png'
    fresh = original.stable(driver, vision, frame, 45, 1)
    backdrop = prior.screenshot(frame, vision)
    original.base.raw_key(driver, 'ctrl+l')
    frame = folder / 'load-selector.png'
    prior.persistence.wait_text(driver, vision, frame, prior.persistence.TITLE_BOX, 'LOAD')
    driver.click(425, 240)
    driver.snapshot(frame)
    image = prior.screenshot(frame, vision)
    if (image.getpixel((650, 236)) not in paint.SELECTED_FILL or
            paint.text(image, (383, 232, 444, 245), paint.NAVY, vision.vision, compact=True) != save.stem):
        raise VisionError('Original Load does not visibly select TRACE370.SAV')
    selector = [
        paint.element('selector', 'dialog', 'Load', paint.shell(image, backdrop, (327, 131, 703, 565)),
                      'painted-composite-difference'),
        prior.glyph(image, vision, 'selector-title', (478, 162, 545, 178), paint.TEAL, 'LOAD'),
        paint.element('file-row', 'option', save.name, paint.bounds(image, (357, 228, 666, 248), paint.SELECTED_FILL),
                      'painted-highlight', 'selector', selected=True),
        paint.element('filename', 'text', save.name, paint.bounds(image, (382, 231, 485, 245), {paint.NAVY}),
                      'glyph-pixels', 'file-row'),
        *paint.buttons(image, vision.vision, False),
    ]
    prior.click(driver, selector, 'ok')
    frame = folder / 'load-summary.png'
    prior.persistence.wait_text(driver, vision, frame, (375, 260, 655, 282), 'DIFFICULTY LEVEL: CITIZEN')
    summary = paint.locate(prior.screenshot(frame, vision), backdrop, 'load-summary', vision.vision)['elements']
    year = fixture['years'][0]
    if next(item['label'] for item in summary if item['id'] == 'mission-year') != f'MISSION YEAR {year}':
        raise ProtocolError('Original Load Summary does not show the sealed save date')
    prior.click(driver, summary, 'ok')
    restored = original.stable(driver, vision, folder / 'reloaded-map.png', 45, fixture['save']['native_turn'])
    return restored, {'fresh_native_turn': fresh['turn'], 'requested_year': year,
                      'selector': {'id': 'load-selected', 'locations': {'elements': selector}},
                      'summary': {'id': 'load-summary', 'locations': {'elements': summary}}}


def project_registry(driver):
    with closing(original.NativeMemory(driver)) as memory:
        address = memory.address(registry.PROJECT_LOCATIONS)
        assignments = struct.unpack(f'<{registry.CAPACITY}i', memory.read(address, 4 * registry.CAPACITY))
        for project in contract.PROJECTS.values():
            if prior.opening.project_name(memory, project['id']) != original.token(project['name']):
                raise ProtocolError('Original native project definition differs')
    return assignments


class ProjectVision(campaign.CampaignVision):
    def __init__(self, path, fixture):
        super().__init__()
        self.path, self.fixture = path, fixture
        self.pending_toward = None
        self.trace = []

    def record(self, driver, raw, identity, locations):
        controller = campaign.Campaign(driver, self, self.path, self.path)
        state = controller.world(raw)
        assignments = project_registry(driver)
        if controller.raw() != raw or project_registry(driver) != assignments:
            raise ProtocolError('Original native world or project assignments changed while sampled')
        year = 2100 + raw['turn']
        point = {'id': identity, 'pending_toward': self.pending_toward,
                 **contract.native_focus(state, assignments, year, self.fixture), 'locations': locations}
        campaign.write_json(self.path / f'{identity}.private.json', {
            'state': state, 'project_assignments': assignments, 'observation': point,
        })
        self.trace.append(point)
        return state

    def close_known_prompt(self, driver, image):
        rgb = image.convert('RGB')
        for identity, title, top, region, text, button in NOTICES:
            title_area = (420, top, 610, top + 24)
            try:
                self.require_text(rgb, title_area, title)
                line = paint.text(rgb, region, paint.BLUE, self.vision)
                if text not in line:
                    continue
            except VisionError:
                continue
            elements = [prior.glyph(rgb, self, 'caption', title_area, paint.BLUE, title),
                        prior.glyph(rgb, self, 'message', region, paint.BLUE, line)]
            if identity == 'weather-completed':
                elements.append(paint.element('description', 'text', 'Project description',
                                              paint.bounds(rgb, (385, 242, 843, 450), {paint.BLUE}), 'glyph-pixels'))
            else:
                context = 'THE PEACEKEEPER SECRET PROJECT' if identity == 'weather-nearing' else 'BROTHER LAL OF THE PEACEKEEPERS'
                body = (384, 291, 843, 311)
                if context not in paint.text(rgb, body, paint.BLUE, self.vision):
                    raise VisionError('Original Peacekeeper notice is missing its first line')
                elements.append(paint.element('context', 'text', context, paint.bounds(rgb, body, {paint.BLUE}), 'glyph-pixels'))
            elements.extend((paint.element('ok', 'button', 'OK', paint.bounds(rgb, (181, button, 841, button + 29),
                                                                           paint.spatial.CONTROL_FILL), 'painted-control'),
                             prior.glyph(rgb, self, 'ok-label', (493, button + 7, 530, button + 20), paint.BLACK, 'OK')))
            rgb.save(self.path / f'{identity}.png')
            self.record(driver, original.native(driver), identity, {'elements': elements})
            prior.click(driver, elements, 'ok')
            return True
        return super().close_known_prompt(driver, rgb)


def capture(args, fixture, folder):
    save, session, references = input_receipts(args.inputs, fixture)
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), ProjectVision(folder, fixture)
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original project replay runtime differs from its source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original fresh save directory has an unrelated save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original initial map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, menu, vision, folder, fixture['campaign']['seed'])
        raw, loaded = load(driver, vision, folder, save, fixture)
        controller = campaign.Campaign(driver, vision, folder, saves)
        comparisons = {}
        for index, year in enumerate(fixture['years']):
            if index:
                vision.pending_toward = year
                raw, _ = prior.advance(driver, vision, folder, controller, year)
                vision.pending_toward = None
            hud = prior.map_hud(controller.screen(f'my{year}-map'), vision, year)
            state = vision.record(driver, raw, f'MY{year}', hud)
            comparison = shared.comparison(shared.comparable_world(references[year]), shared.comparable_world(state))
            if index == 0 and not all(comparison['native_exact'].values()):
                raise ProtocolError('Original Load differs from its sealed native source world')
            comparisons[year] = {'comparison': comparison,
                                 'changed_tiles': shared.changed_tiles(references[year]['world_tiles'], state['world_tiles'])}
        campaign.write_json(folder / 'world-comparison.private.json', comparisons)
        for path in (copied, save):
            prior.private_source(path, fixture['save']['sha256'])
        output = {'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'],
                  'load': loaded, 'projects': contract.PROJECTS, 'trace': vision.trace}
        metadata = dict(driver.metadata, ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        return metadata, contract.validate(output, fixture)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)) or args.inputs.stat().st_mode & 0o077:
        raise ProtocolError('Original project replay needs the declared request and owner-only inputs')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * 2**30:
        raise ProtocolError('Insufficient private space for a fresh original project replay')
    case, = request['cases']
    digest = adapter_sha256()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original project replay artifacts must be owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original project replay: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if adapter_sha256() != digest:
        raise ProtocolError('Original project replay source changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    uninterrupted_source=case['input']['campaign'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    write_response(metadata, [{'id': case['id'], 'output': output, 'status': 'ok'}])


if __name__ == '__main__':
    main()
