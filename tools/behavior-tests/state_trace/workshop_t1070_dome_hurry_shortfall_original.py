#!/usr/bin/env python3
"""Measure the original zero-reserve Dome Hurry quote and its default decline."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import re
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import workshop_t1070_dome_overlap_original as overlap
from ui import first_city_hurry_original as hurry, workshop_tooltips_original as tooltips
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/workshop-t1070-dome-hurry-shortfall.json'
DOCUMENT = HERE / 'workshop-t1070-dome-hurry-shortfall-contract.md'
OVERLAP = HERE / 'observations/smacx-gog-2.0-workshop-t1070-dome-overlap.json'
TURN, CITY, SITE, DOME = overlap.TURN, overlap.CITY, overlap.SITE, -25
dome, workforce, original = overlap.dome, overlap.workforce, overlap.original
prior, replay, campaign, paint, require = overlap.prior, overlap.replay, overlap.campaign, overlap.paint, overlap.require
PHASES = ('dome-hurry-before', 'dome-hurry-quote', 'dome-hurry-declined')
TIP = (104, 722, 271, 736)


def fingerprint():
    digest = sha256(overlap.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, OVERLAP, Path(hurry.__file__), Path(tooltips.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, spec):
    suite = read_json(overlap.CASES)
    case, = suite['cases']
    require(spec == {'overlap_case': case['id'], 'overlap_archive_sha256': campaign.digest(OVERLAP),
                     'source_save_sha256': case['input']['source_save_sha256'], 'source_native_turn': TURN,
                     'capital_tile': SITE, 'native_project': DOME, 'minerals_stored': 0, 'mineral_surplus': 0,
                     'energy_reserve': 0, 'ordinary_turn_advances': 0}, 'Original Hurry case differs from the accepted protected source')
    archive = read_json(OVERLAP)
    require(archive['repeat'] == 2 and archive['reference']['adapter_sha256'] == overlap.fingerprint(),
            'Original Hurry requires the exact recorded overlap prefix')
    accepted = validate_observations(archive, suite)[case['id']]
    source, session, queue, prefix, _ = overlap.sources(folder, case['input'])
    return source, session, queue, prefix, accepted['trace'][0]


def city_view(image, vision, doctor_art):
    items, extra = workforce.city_view(image, vision, 'dome-hurry', doctor_art)
    items.extend((
        dome.glyph(image, vision, 'energy-reserve-label', (177, 470, 250, 485), (68, 100, 160), 'ENERGY:', alternate='ENEROY:'),
        dome.glyph(image, vision, 'energy-reserve', (177, 470, 250, 485), (120, 164, 212), '0'),
    ))
    return items, extra


def quote_view(image, vision, before):
    items = hurry.dialog_header(image, vision.vision, (192, 290, 832, 478), (204, 302, 820, 332), (396, 306, 635, 328))
    items.append(paint.element('quote-body', 'panel', 'Quote text',
                               paint.bounds(image, (204, 332, 820, 383), {hurry.special.OUTLINE}), 'painted-frame', 'dialog'))
    lines = []
    for index, box in enumerate(((209, 337, 812, 357), (209, 357, 812, 378)), 1):
        line = hurry.special.glyph(image, vision.vision, f'quote-line-{index}', box, paint.BLUE, 'quote-body')
        lines.append(line['label'])
        items.append(line)
    contents = re.fullmatch(r'CHILDREN OF EARTH CAN COMPLETE HABITATION DOME RAPIDLY AT AN ENERGY COST OF (\d+)\. WE HAVE (\d+) ENERGY CREDITS IN RESERVE\.',
                            ' '.join(lines))
    if not contents or items[2]['label'] != 'OPERATIONS DIRECTOR':
        raise VisionError('Original Habitation Dome Hurry quote has not settled')
    for identity, caption, area, ink, expected in (
        ('never-mind', 'NEVER MIND.', (208, 385, 813, 409), (213, 388, 415, 406), True),
        ('partial-payment', 'MAKE PARTIAL PAYMENT.', (208, 407, 813, 433), (213, 410, 429, 430), False),
    ):
        active = image.getpixel((800, area[1] + 8)) in hurry.CHOICE_SELECTED
        if active != expected:
            raise VisionError('Original Hurry selection has not settled on Never mind')
        items.extend(dome.city.control(image, vision, identity, caption, area, ink, parent='dialog', selected=active))
    items.extend(dome.city.control(image, vision, 'ok', 'OK', (208, 436, 813, 464), (482, 441, 538, 457), parent='dialog'))
    frames = list(tooltips.tooltip_frames(image, before))
    if frames != [TIP]:
        raise VisionError('Original Hurry tooltip has not settled')
    tips = tooltips.tooltip_elements(image, vision.vision, TIP, {}, 'hurry')
    if tips[0]['label'] not in ("HURRIES THIS BASE'S PRODUCTION", "HURRIES THIS BASE'S PRODUCTIOR"):
        raise VisionError('Original Hurry tooltip text differs')
    for row in tips:
        row['label'] = "HURRIES THIS BASE'S PRODUCTION"
    items.extend(tips)
    return items, {'quote': {'cost': int(contents[1]), 'reserve': int(contents[2]), 'default': 'never-mind',
                             'visible_choices': ['never-mind', 'partial-payment']}}


def click(driver, vision, current, control, xy):
    index = driver.message_sequence
    action = dome.click_object(driver, current['locations']['elements'], control, xy)
    receipt = read_json(vision.path / f'control-message-{index}.json')
    target = receipt['target']
    require((receipt['ok'], receipt['point'], receipt['messages'], target['origin'], target['title']) ==
            (True, xy, [512, 513, 514], [0, 0], "Sid Meier's Alpha Centauri"), 'Original Dome Hurry click receipt differs')
    current['input'] = {**action, 'messages': receipt['messages'], 'window_title': target['title']}


def branch_route(driver, vision, accepted, baseline):
    try:
        dome.route(driver, vision)
    except workforce.QueueReady:
        pass
    else:
        raise ProtocolError('Original queued Dome checkpoint did not open')
    established = accepted['trace'][:5]
    require(vision.trace[:-1] == established[:-1] and
            vision.trace[-1] == {key: value for key, value in established[-1].items() if key != 'input'} and
            all(vision.worlds[row['world']] == accepted['worlds'][row['world']] for row in vision.trace),
            'Original Hurry did not repeat the accepted Dome queue')
    queued = replay.screenshot(vision.path / 'dome-queued.png', vision)
    doctor_art = queued.crop((625, 636, 640, 658))

    def point(phase, painter, modal):
        row = vision.observe(driver, phase, painter, modal=modal)
        world = vision.worlds[row['world']]
        row['native_resources'], _ = workforce.native_tiles(driver, world, row['capital'])
        campaign.write_json(vision.path / f'{phase}.private.json', {'state': world, 'observation': row})
        require(row['native_resources'] == baseline['native_resources'] and row['all_faction_energy'] == baseline['all_faction_energy'],
                'Original Dome Hurry native resources or treasuries differ')
        return row

    def city(image):
        return city_view(image, vision, doctor_art)

    before = point(PHASES[0], city, 0)
    click(driver, vision, before, 'hurry', [187, 747])
    quote = point(PHASES[1], lambda image: quote_view(image, vision, queued), 1)
    require(quote['quote'] == {'cost': 512, 'reserve': 0, 'default': 'never-mind', 'visible_choices': ['never-mind', 'partial-payment']},
            'Original no-payment quote differs')
    click(driver, vision, quote, 'ok', [511, 449])
    declined = point(PHASES[2], city, 0)
    return [before, quote, declined]


def verify(trace, worlds, baseline):
    before, quote, declined = trace
    require(tuple(row['id'] for row in trace) == PHASES and tuple(row['modal'] for row in trace) == (0, 1, 0),
            'Original Hurry phases differ')
    require(before['world'] == baseline['world'] == declined['world'] and len(worlds) == 2,
            'Original Hurry decline did not restore the typed world')
    settled = worlds[before['world']]
    require(worlds[quote['world']] == {**settled, 'all_faction_diplomacy': {**settled['all_faction_diplomacy'], 'modal': 1}},
            'Original Hurry opening changed native fields outside modal state')
    for row in trace:
        require((row['queue'], row['all_faction_energy'], row['native_resources'], row['native_turn'], row['camera']) ==
                (before['queue'], before['all_faction_energy'], before['native_resources'], TURN, before['camera']),
                'Original Hurry changed capital stock, queues, treasuries or camera')
    return {'native_city_slot': CITY, 'tile_xy': SITE, 'native_project': DOME, 'quoted_cost': 512, 'available_energy': 0,
            'confirmed_choice': 'never-mind', 'paid_energy': 0, 'mineral_stock': 0, 'mineral_surplus': 0,
            'observed_turn': TURN, 'ordinary_turn_advances': 0}


def capture(args, spec, directory):
    source, session, accepted, prefix, baseline = sources(args.inputs, spec)
    require(shutil.disk_usage(tempfile.gettempdir()).free >= 4 * (2**30), 'Insufficient isolated original scratch')
    require(not Path('/tmp/wasmsmac-workshop-original-dec02-t1070-transfer-next').exists(),
            'The older original Dome checkout is visible')
    with ExitStack() as cleanup:
        setup, vision = original.base.FactionVision(), workforce.WorkforceVision(directory)
        cleanup.callback(setup.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        require(all(driver.metadata[key] == session[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')),
                'Actual installed original runtime differs from its source')
        isolation = dome.verify_wine_mapping(driver, source, prefix)
        local = dome.protect_saves(driver, source)
        game = driver.work / 'game'
        rules = next(path for path in game.iterdir() if path.name.casefold() == 'alphax.txt')
        require(campaign.digest(rules) == prior.hive_trace.RULES_SHA, 'Original stock rules differ')
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        require(sha256(terrain).hexdigest() == session['map_sha256'], 'Original start map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, vision, directory, 1)
        loaded = dome.load_read_only(driver, vision, directory, source)
        require(loaded == accepted['load'], 'Original protected Load route differs')
        vision.controller = campaign.Campaign(driver, vision, directory, local)
        trace = branch_route(driver, vision, accepted, baseline)
        worlds = {row['world']: vision.worlds[row['world']] for row in trace}
        outcome = verify(trace, worlds, baseline)
        require(isolation == accepted['isolation'] == dome.verify_wine_mapping(driver, source, prefix)
                and list(local.iterdir()) == [local / source.name]
                and campaign.digest(source) == spec['source_save_sha256'], 'Original protected save inventory changed')
        metadata = dict(driver.metadata, source_save_sha256=spec['source_save_sha256'], map_sha256=session['map_sha256'],
                        original_rules_sha256=prior.hive_trace.RULES_SHA, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256)
        output = {'load': loaded, 'isolation': isolation, 'replayed_queue_checkpoints': [row['id'] for row in accepted['trace'][:5]],
                  'trace': trace, 'worlds': worlds, 'outcome': outcome}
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
    require(request == probe_request(read_json(CASES)), 'Undeclared original TRACE1070 overlapping worker tile case')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    require(not args.artifacts.stat().st_mode & 0o077, 'Original TRACE1070 artifacts require owner-only permissions')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    require(fingerprint() == before, 'Original TRACE1070 Dome Hurry adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE1070 Dome Hurry failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
