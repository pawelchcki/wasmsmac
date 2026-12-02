#!/usr/bin/env python3
"""Measure the original zero-reserve Dome amount request and Cancel."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import workshop_t1070_dome_hurry_shortfall_original as short
from ui import transcendence_projects_original as payments
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/workshop-t1070-dome-hurry-partial-cancel.json'
DOCUMENT = HERE / 'workshop-t1070-dome-hurry-partial-cancel-contract.md'
DEFAULT = HERE / 'observations/smacx-gog-2.0-workshop-t1070-dome-hurry-shortfall.json'
TURN, CITY, SITE, DOME = short.TURN, short.CITY, short.SITE, short.DOME
dome, workforce, original = short.dome, short.workforce, short.original
prior, replay, campaign, paint, require = short.prior, short.replay, short.campaign, short.paint, short.require
PHASES = ('partial-dome-before', 'partial-dome-quote', 'partial-dome-focused', 'partial-dome-amount', 'partial-dome-cancelled')


def fingerprint():
    digest = sha256(short.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, DEFAULT, Path(payments.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, spec):
    suite = read_json(short.CASES)
    case, = suite['cases']
    require(spec == {'default_case': case['id'], 'default_archive_sha256': campaign.digest(DEFAULT),
                     'source_save_sha256': case['input']['source_save_sha256'], 'source_native_turn': TURN,
                     'capital_tile': SITE, 'native_project': DOME, 'quoted_full_cost': 512, 'energy_reserve': 0,
                     'ordinary_turn_advances': 0}, 'Original partial request differs from the accepted protected source')
    archive = read_json(DEFAULT)
    require(archive['repeat'] == 2 and archive['reference']['adapter_sha256'] == short.fingerprint(),
            'Original partial request needs the exact recorded default-decline reference')
    default = validate_observations(archive, suite)[case['id']]
    source, session, queue, prefix, _ = short.sources(folder, case['input'])
    return source, session, queue, prefix, default


def focused_quote(image, vision, before):
    helper = short.hurry
    rows = helper.dialog_header(image, vision.vision, (192, 290, 832, 478), (204, 302, 820, 332), (396, 306, 635, 328))
    rows.append(paint.element('quote-body', 'panel', 'Quote text',
                              paint.bounds(image, (204, 332, 820, 383), {helper.special.OUTLINE}), 'painted-frame', 'dialog'))
    lines = ('CHILDREN OF EARTH CAN COMPLETE HABITATION DOME RAPIDLY AT AN ENERGY COST OF 512. WE',
             'HAVE 0 ENERGY CREDITS IN RESERVE.')
    for i, (caption, area) in enumerate(zip(lines, ((209, 337, 812, 357), (209, 357, 812, 378)), strict=True), 1):
        rows.append(dome.glyph(image, vision, f'quote-line-{i}', area, paint.BLUE, caption, 'quote-body'))
    for identity, caption, area, ink, expected in (
        ('never-mind', 'NEVER MIND.', (208, 385, 813, 409), (213, 388, 415, 406), False),
        ('partial-payment', 'MAKE PARTIAL PAYMENT.', (208, 407, 813, 433), (213, 410, 429, 430), True),
    ):
        selected = image.getpixel((800, area[1] + 8)) in helper.CHOICE_SELECTED
        if selected != expected:
            raise VisionError('Original partial-payment focus has not settled')
        rows.extend(dome.city.control(image, vision, identity, caption, area, ink, parent='dialog', selected=selected))
    rows.extend(dome.city.control(image, vision, 'ok', 'OK', (208, 436, 813, 464), (482, 441, 538, 457), parent='dialog'))
    if list(short.tooltips.tooltip_frames(image, before)):
        raise VisionError('Original Hurry tooltip has not cleared')
    return rows, {'focus': 'partial-payment', 'available_energy': 0}


def amount_view(image, vision):
    measured = payments.payment_amount(image, vision.vision, 0, 0, True)
    return measured['elements'], {'payment': {'range': measured['range'], 'default_value': measured['value'], 'selected': True}}


def branch_route(driver, vision, accepted, default):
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
            'Original partial request did not repeat the accepted Dome queue')
    queued = replay.screenshot(vision.path / 'dome-queued.png', vision)
    doctor_art = queued.crop((625, 636, 640, 658))

    def point(index, painter, modal, prior_index):
        phase = PHASES[index]
        row = vision.observe(driver, phase, painter, modal=modal)
        world = vision.worlds[row['world']]
        row['native_resources'], _ = workforce.native_tiles(driver, world, row['capital'])
        campaign.write_json(vision.path / f'{phase}.private.json', {'state': world, 'observation': row})
        earlier = default['trace'][prior_index]
        require(all(row[key] == earlier[key] for key in ('world', 'queue', 'capital', 'native_resources', 'all_faction_energy', 'camera'))
                and row['all_faction_energy']['player:1'] == 0, 'Original partial request changed original world or credit reserve')
        if index in (0, 1, 4):
            require(set(row) == set(earlier) - {'input'} and
                    all(row[key] == earlier[key] for key in row if key != 'id'),
                    'Original partial request prefix or returned city differs from default-decline reference')
        return row

    def city(image):
        return short.city_view(image, vision, doctor_art)

    before = point(0, city, 0, 0)
    short.click(driver, vision, before, 'hurry', [187, 747])
    quote = point(1, lambda image: short.quote_view(image, vision, queued), 1, 1)
    require((quote['quote']['cost'], quote['quote']['reserve']) == (512, 0), 'Original quote did not show the 512-credit cost and zero reserve')
    short.click(driver, vision, quote, 'partial-payment', [320, 419])
    focused = point(2, lambda image: focused_quote(image, vision, queued), 1, 1)
    short.click(driver, vision, focused, 'ok', [511, 449])
    amount = point(3, lambda image: amount_view(image, vision), 1, 1)
    require(amount['payment'] == {'range': [0, 0], 'default_value': 0, 'selected': True}, 'Original partial amount does not show the expected zero range')
    short.click(driver, vision, amount, 'cancel', [665, 420])
    cancelled = point(4, city, 0, 2)
    return [before, quote, focused, amount, cancelled]


def verify(trace, worlds, default):
    require(tuple(row['id'] for row in trace) == PHASES and tuple(row['modal'] for row in trace) == (0, 1, 1, 1, 0)
            and worlds == default['worlds'], 'Original partial request changed more than the expected modal state')
    return {'native_city_slot': CITY, 'tile_xy': SITE, 'native_project': DOME, 'quoted_full_cost': 512, 'available_energy': 0,
            'amount_range': [0, 0], 'selected_default_amount': 0, 'result': 'cancelled', 'paid_energy': 0,
            'mineral_stock': 0, 'mineral_surplus': 0, 'observed_turn': TURN, 'ordinary_turn_advances': 0}


def capture(args, spec, directory):
    source, session, accepted, prefix, baseline = sources(args.inputs, spec)
    require(shutil.disk_usage(tempfile.gettempdir()).free >= 4 * (2**30), 'Insufficient isolated original scratch')
    require(not Path('/tmp/wasmsmac-workshop-original-dec02-t1070-dome-hurry-next').exists(),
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
    require(fingerprint() == before, 'Original TRACE1070 Dome partial-payment adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE1070 Dome partial-payment failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
