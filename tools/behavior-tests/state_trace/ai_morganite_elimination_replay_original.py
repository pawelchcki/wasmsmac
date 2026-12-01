#!/usr/bin/env python3
"""Observe the original AI Morganite eradication after a fresh MY2561 Load."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_morganite_elimination_replay_contract as contract
from state_trace import ai_project_chain_replay_original as chain
from ui.vision import VisionError


original, prior, campaign, paint, shared = chain.original, chain.prior, chain.campaign, chain.paint, chain.shared

NOTICES = (
    ('hive-genome-nearing', 'SECURITY CHIEF', (420, 259, 610, 283), (384, 291, 843, 311),
     'THE HIVE SECRET PROJECT', ((384, 311, 843, 332),), 419),
    ('hive-genome-completed', 'OPERATIONS DIRECTOR', (420, 225, 610, 248), (384, 453, 843, 478),
     'BUILDS THE HUMAN GENOME PROJECT', (), 485),
    ('defiance-freehold-epidemic', 'OPERATIONS DIRECTOR', (420, 259, 610, 283), (384, 291, 843, 311),
     'EPIDEMIC BREAKS OUT AT DEFIANCE FREEHOLD', ((384, 311, 843, 332), (384, 331, 843, 352), (384, 351, 843, 372)), 419),
    ('morganites-eliminated', 'SECURITY CHIEF', (420, 259, 610, 283), (384, 291, 843, 311),
     'THE PEACEKEEPERS HAVE ERADICATED THE MORGANITES!', ((384, 311, 843, 332),), 419),
)



def adapter_sha256():
    value = sha256(chain.adapter_sha256().encode())
    for path in (SOURCE, Path(contract.__file__), contract.CASES):
        value.update(path.read_bytes())
    return value.hexdigest()


def load_inputs(folder, fixture):
    save, source = fixture['save'], fixture['campaign']
    private = prior.private_source
    path = private(folder / save['name'], save['sha256'])
    receipt = read_json(private(folder / 'save-460.private.json', save['receipt_sha256']))
    session = read_json(private(folder / 'session.private.json', source['session_sha256']))
    if (path.stat().st_size != save['byte_count'] or Path(receipt['path']).name != path.name or
            any(receipt[key] != save[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            receipt['year'] != fixture['years'][0] or
            any(session[key] != source[key] for key in ('source_sha256', 'map_sha256', 'seed', 'viewport')) or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__))):
        raise ProtocolError('Original Morganite elimination replay source differs from its sealed receipt')
    worlds = {year: read_json(private(folder / f'my{year}.private.json', fixture['primary_world_sha256'][str(year)]))['state']
              for year in fixture['years']}
    modals = {name: read_json(private(folder / name, digest))
              for name, digest in fixture['primary_modal_receipts'].items()}
    return path, session, worlds, modals


class EliminationVision(campaign.CampaignVision):
    def __init__(self, path, fixture):
        super().__init__()
        self.path, self.fixture = path, fixture
        self.pending_toward = None
        self.trace = []

    def record(self, driver, raw, identity, locations, input_control=None):
        controller = campaign.Campaign(driver, self, self.path, self.path)
        state = controller.world(raw)
        if controller.raw() != raw:
            raise ProtocolError('Original world changed while sampled')
        year = 2100 + raw['turn']
        focus = contract.native_focus(state, year, self.fixture)
        with closing(original.NativeMemory(driver)) as memory:
            for city in focus['cities']:
                base_record = memory.address(0x0097D040) + 308 * city['native_slot']
                city['name'] = memory.text(base_record + 19)
        point = {'id': identity, 'pending_toward': self.pending_toward, **focus, 'locations': locations}
        if input_control:
            left, top, right, bottom = input_control['bounds']
            point['acknowledgment'] = {'control': input_control['id'], 'click_viewport_point': [(left + right) // 2, (top + bottom) // 2]}
        campaign.write_json(self.path / f'{identity}.private.json', {'state': state, 'observation': point})
        self.trace.append(point)
        return state

    def close_known_prompt(self, driver, image):
        rgb = image.convert('RGB')
        for identity, caption, heading, body, text, more_lines, button in NOTICES:
            try:
                self.require_text(rgb, heading, caption)
                content = paint.text(rgb, body, paint.BLUE, self.vision)
                if text not in content:
                    continue
            except VisionError:
                continue
            elements = [prior.glyph(rgb, self, 'caption', heading, paint.BLUE, caption)]
            lines = (body, *more_lines)
            if identity == 'hive-genome-nearing':
                # The original inserts a painted project icon into the first line.
                elements.append(paint.element('context', 'text', 'THE HIVE SECRET PROJECT',
                                              paint.bounds(rgb, body, {paint.BLUE}), 'glyph-pixels'))
                lines = more_lines
            for number, line in enumerate(lines, 1):
                label = paint.text(rgb, line, paint.BLUE, self.vision)
                elements.append(prior.glyph(rgb, self, f'message-{number}', line, paint.BLUE, label))
            if identity == 'hive-genome-completed':
                elements.append(paint.element('description', 'text', 'Project description',
                                              paint.bounds(rgb, (384, 249, 843, 411), {paint.BLUE}), 'glyph-pixels'))
            control = paint.element('ok', 'button', 'OK', paint.bounds(rgb, (181, button, 841, button + 29),
                                                                       paint.spatial.CONTROL_FILL), 'painted-control')
            elements.extend((control, prior.glyph(rgb, self, 'ok-label', (493, button + 7, 530, button + 20), paint.BLACK, 'OK')))
            rgb.save(self.path / f'{identity}.png')
            self.record(driver, original.native(driver), identity, {'elements': elements}, control)
            prior.click(driver, elements, 'ok')
            return True
        return super().close_known_prompt(driver, rgb)


def capture(args, fixture, folder):
    save, session, references, modals = load_inputs(args.inputs, fixture)
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), EliminationVision(folder, fixture)
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original Morganite elimination runtime differs from its source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original private save directory already has an unrelated save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original Morganite elimination replay map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, menu, vision, folder, fixture['campaign']['seed'])
        raw, loaded = chain.load(driver, vision, folder, save, fixture)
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
                raise ProtocolError('Original loaded native campaign differs from its sealed source')
            comparisons[year] = {'comparison': comparison,
                                 'changed_tiles': shared.changed_tiles(references[year]['world_tiles'], state['world_tiles'])}
        campaign.write_json(folder / 'comparison.private.json', {'years': comparisons, 'primary_modals': modals})
        for path in (copied, save):
            prior.private_source(path, fixture['save']['sha256'])
        output = {'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'], 'load': loaded, 'trace': vision.trace}
        metadata = dict(driver.metadata, ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)) or args.inputs.stat().st_mode & 0o077:
        raise ProtocolError('Original Morganite elimination replay requires declared owner-only inputs')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original Morganite elimination replay')
    case, = request['cases']
    digest = adapter_sha256()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original replay artifacts must be owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original Morganite elimination replay: {folder}', file=sys.stderr, flush=True)
    metadata, full = capture(args, case['input'], folder)
    if adapter_sha256() != digest:
        raise ProtocolError('Original Morganite elimination replay source changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    uninterrupted_source=case['input']['campaign'])
    campaign.write_json(folder / 'full-elimination-trace.private.json', full)
    output = contract.validate(full, case['input'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    write_response(metadata, [{'id': case['id'], 'output': output, 'status': 'ok'}])


if __name__ == '__main__':
    main()
