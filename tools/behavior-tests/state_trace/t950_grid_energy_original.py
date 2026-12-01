#!/usr/bin/env python3
"""Read original TRACE950 city Energy and the Planetary Energy Grid Datalinks entry."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import re
import shutil
import sys
import tempfile

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_city_growth_contract as resources
from state_trace import t940_labs_allocation_original as labs
from state_trace import t950_hive_energy_grid_original as grid
from state_trace import t950_grid_energy_contract as contract
from ui import datalinks_crossrefs_original as datalinks
from ui.vision import VisionError

original, prior, campaign = grid.original, grid.prior, grid.campaign
orbital, paint, city, rover = grid.orbital, grid.paint, grid.city, grid.rover
links = datalinks.prior
GRID_RECORD = SOURCE.with_name('observations') / 'smacx-gog-2.0-t950-hive-energy-grid.json'
ENERGY = ('energy_intake', 'energy_intake_2', 'energy_surplus', 'economy_total', 'psych_total', 'labs_total')
ENERGY_CHECKPOINTS = {'MY3051', 'MY3054', 'notice-955-1', 'notice-955-2', 'MY3055', 'MY3056'}


def fingerprint():
    result = sha256((grid.fingerprint() + datalinks.fingerprint()).encode())
    for path in (SOURCE, contract.CASES, Path(contract.__file__)):
        result.update(path.read_bytes())
    return result.hexdigest()


def read_energy(driver, raw, energy_bank):
    rows = []
    with closing(original.NativeMemory(driver)) as memory:
        if prior.opening.project_name(memory, -energy_bank) != original.token('Energy Bank'):
            raise ProtocolError('Original Energy Bank facility identity differs')
        for base in raw['bases']:
            slot = base['runtime_id']
            address = memory.address(rover.production.BASE_TABLE + slot * rover.production.BASE_STRIDE)
            observed = resources.decode_base(memory.read(address, rover.production.BASE_STRIDE))
            name = memory.text(address + city.naval.map_anchors.BASE_NAME_OFFSET)
            bits = memory.read(address + city.facility.FACILITY_OFFSET, city.facility.FACILITY_LENGTH)
            installed = [i for i in range(1, 70) if bits[i // 8] & (1 << (i % 8))]
            if any(observed[k] != base[k] for k in ('x', 'y', 'owner', 'population')):
                raise VisionError('Original city energy rows changed during the observer read')
            rows.append({'native_slot': slot, 'owner_slot': observed['owner'], 'name': name,
                         'tile_xy': [observed['x'], observed['y']], 'facilities': installed,
                         'energy_bank_flag': energy_bank in installed, **{key: observed[key] for key in ENERGY}})
    return rows


def panel_view(driver, image, vision, category=None, expected_article=None):
    native = datalinks.native_panel(driver)
    if (not native['visible'] or native.get('list_updating') or
            (expected_article is not None and native['article'] != expected_article)):
        raise VisionError('Original Datalinks has not settled')
    measured = links.read_screen(image, vision.vision)
    library, article = (measured[k] for k in ('library', 'article'))
    if category and library['title'] != category:
        raise VisionError('Original Datalinks list category has not settled')
    items = []
    for control in measured['category_controls']:
        identity = control['label'].lower().replace(' ', '-')
        items.extend((paint.element(identity, 'tab', control['label'], control['bounds'], 'painted-control',
                                    selected=control['selected']),
                      paint.element(identity + '-caption', 'text', control['label'], control['glyph_bounds'],
                                    'glyph-pixels', identity)))
    for key, pane in (('library', library), ('article', article)):
        items.extend((paint.element(key, 'pane', pane['title'], pane['bounds'], 'painted-frame'),
                      paint.element(key + '-heading', 'text', pane['title'], pane['title_bounds'], 'glyph-pixels', key)))
    for role in ('scroll_up', 'scroll_down', 'scroll_thumb'):
        items.append(paint.element(role, 'button', role.replace('_', ' '), library[role], 'painted-control', 'library'))
    for key, control in measured['footer'].items():
        items.append(paint.element(key, 'button', control['label'], control['bounds'], 'painted-control'))
    # The unselected project is located by its actually rendered row label.
    project_glyphs = []
    if library['title'] == 'SECRET PROJECTS' and native['article'] != 106:
        for bounds in library['unselected_glyph_lines']:
            if bounds[2] - bounds[0] < 105:
                continue
            try:
                text, glyphs = links.lab.text_from_palette(image, vision.vision, bounds, links.BLUE_TITLE, (3, 5, 6))
            except VisionError:
                continue
            if 'PLANETARY ENERGY' in text:
                project_glyphs.append(glyphs)
                items.append(paint.element('grid-row', 'option', text, glyphs, 'glyph-pixels', 'library'))
        if len(project_glyphs) > 1:
            raise VisionError('Original Secret Projects list has ambiguous Planetary Energy Grid paint')
    if native['category'] == 11 and native['article'] == 106:
        for index, box in enumerate(article['text_lines']):
            items.append(paint.element(f'article-line-{index}', 'text', 'Project article', box, 'glyph-pixels', 'article'))
        for index, box in enumerate(article['quote_lines']):
            items.append(paint.element(f'quote-line-{index}', 'text', 'Project quotation', box, 'glyph-pixels', 'article'))
        if article['title'] != 'THE PLANETARY ENERGY GRID':
            raise VisionError('Original Grid article’s native ID and painted title disagree')
        chosen, = library['selected_rows']
        glyphs, = library['selected_glyphs']
        items.extend((paint.element('grid-selected-row', 'option', 'Planetary Energy Grid', chosen,
                                    'painted-control', 'library', selected=True),
                      paint.element('grid-selected-caption', 'text', 'Planetary Energy Grid', glyphs,
                                    'glyph-pixels', 'grid-selected-row')))
        ink = {(116, 156, 56), (184, 192, 96)}
        longer, tail = [links.lab.text_from_palette(image, vision.vision, box, ink, (3, 5, 6))
                        for box in ((353, 281, 880, 299), (353, 300, 880, 315))]
        effects = re.fullmatch(r'FREE ?ENERGY BANK IN EVERY BASE\. ?STOCKPILE ENERGY PRODUCES (\d+)% HIGHER RETURNS\.',
                               f'{longer[0]} {tail[0]}')
        if effects is None:
            raise VisionError('Original Planetary Energy Grid description is not fully legible')
        summary = {'energy_bank_at_every_base': True, 'stockpile_energy_higher_returns_percent': int(effects[1]),
                   'description_bounds': [longer[1], tail[1]]}
    else:
        summary = None
    return items, {'datalinks': native, 'datalinks_category': library['title'],
                   'datalinks_article': article['title'], 'project_description': summary}


class Trace(grid.Trace):
    open_hq = labs.Trace.open_hq

    def record(self, driver, key, elements, details):
        controller = campaign.Campaign(driver, self, self.path, self.path)
        raw = controller.raw()
        rows = read_energy(driver, raw, self.fixture['energy_bank_id'])
        point = super().record(driver, key, elements, details)
        if (raw != self.worlds[-1]['native'] or
                rows != read_energy(driver, raw, self.fixture['energy_bank_id'])):
            self.trace.pop()
            self.worlds.pop()
            raise VisionError('Original native world and city energy were sampled during a transition')
        owners = sorted({row['owner_slot'] for row in rows})
        point['energy_by_owner'] = [dict(owner_slot=owner, cities=sum(row['owner_slot'] == owner for row in rows),
                                        energy_bank_flags=sum(row['owner_slot'] == owner and row['energy_bank_flag'] for row in rows),
                                        **{field: sum(row[field] for row in rows if row['owner_slot'] == owner)
                                           for field in ENERGY}) for owner in owners]
        if key in ENERGY_CHECKPOINTS:
            point['city_energy'] = rows
        campaign.write_json(self.path / f'{key}.energy.private.json', {'city_energy': rows})
        return point

    def open_article(self, driver, map_point):
        year = 2100 + map_point['native_turn']
        self.open_hq(driver, map_point, 'datalinks', 'DATALINKS...')
        current = self.measured(driver, 'datalinks-open', lambda im: panel_view(driver, im, self))
        orbital.pointer(driver, current, 'secret-projects', (900, 677))
        current = self.measured(driver, 'secret-projects', lambda im: panel_view(driver, im, self, 'SECRET PROJECTS'))
        found = [e for e in current['locations']['elements'] if e['id'] == 'grid-row']
        if len(found) != 1:
            raise ProtocolError('Original Planetary Energy Grid row is absent from the measured library page')
        left, top, right, bottom = found[0]['bounds']
        orbital.pointer(driver, current, 'grid-row', ((left + right) // 2, (top + bottom) // 2))
        article = self.measured(driver, 'planetary-energy-grid',
                                lambda im: panel_view(driver, im, self, 'SECRET PROJECTS', 106))
        orbital.pointer(driver, article, 'exit', (636, 512))
        returned = self.ready_map(driver, 'datalinks-return', year)
        if returned['world_sha256'] != map_point['world_sha256']:
            raise ProtocolError('Original Datalinks navigation changed the sampled world')
        return 'article'



def capture(args, fixture, folder):
    save, session, source = grid.sources(args.inputs, fixture)
    if sha256(GRID_RECORD.read_bytes()).hexdigest() != fixture['grid_reference_sha256']:
        raise ProtocolError('Frozen Grid preview differs')
    accepted, = read_json(GRID_RECORD)['observations']
    with ExitStack() as cleanup:
        setup, reader = original.base.FactionVision(), rover.menus.glyphs.IngameMenuVision()
        trace = Trace(folder, fixture, reader)
        for observer in (setup, reader, trace):
            cleanup.callback(observer.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[k] != session[k] for k in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE950 runtime differs from its source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original private game copy already contains a save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original TRACE950 startup map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, trace, folder, fixture['campaign']['seed'])
        raw, loaded = orbital.load(driver, trace, folder, save, fixture)
        if raw != source['native']:
            raise ProtocolError('Original TRACE950 restored a different native world')
        point = trace.ready_map(driver, 'MY3051', 3051)
        for year in fixture['years'][1:]:
            point = trace.advance(driver, point, year - 2100)
            if point is None:
                break
        end = trace.open_article(driver, point) if point else 'unrelated-interruption'
        prior.private_source(copied, fixture['save']['sha256'])
        old = accepted['output']['trace']
        comparisons = [{'id': a['id'], 'world_identical': a['world_sha256'] == b['world_sha256']}
                       for a, b in zip(old, trace.trace) if a['id'] == b['id']]
        return dict(driver.metadata, ocr_version=trace.vision.version, ocr_model_sha256=trace.vision.model_sha256), {
            'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'], 'load': loaded,
            'trace': trace.trace, 'events': trace.events, 'frozen_grid': comparisons, 'end': end}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    suite = read_json(contract.CASES)
    if args.inputs.stat().st_mode & 0o077 or load_request() != probe_request(suite):
        raise ProtocolError('Original TRACE950 follow-through requires its owner-only fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original TRACE950 replay')
    case, = suite['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE950 captures must remain owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original TRACE950 Grid energy replay: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original TRACE950 observer changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    source_seal=case['input']['source_seal'], grid_reference_sha256=case['input']['grid_reference_sha256'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    contract.validate(output, case['input'])
    write_response(metadata, [{'id': case['id'], 'output': output, 'status': 'ok'}])


if __name__ == '__main__':
    main()
