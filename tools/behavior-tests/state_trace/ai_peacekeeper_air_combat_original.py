#!/usr/bin/env python3
"""Replay the native Peacekeeper aircraft's damage episode from the sealed original save."""

import argparse
from contextlib import ExitStack
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_peacekeeper_air_sortie_original as sortie
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
HELPER = HERE / 'ai_peacekeeper_air_combat_win.py'
CASES = HERE / 'cases/ai-peacekeeper-air-combat.json'
DOCUMENT = HERE / 'ai-peacekeeper-air-combat-contract.md'
PREFIX = HERE / 'observations/smacx-gog-2.0-ai-peacekeeper-air-sortie.json'
original, prior, replay, campaign = sortie.original, sortie.prior, sortie.replay, sortie.campaign
paint = sortie.paint


def fingerprint():
    digest = hashlib.sha256(sortie.fingerprint().encode('ascii'))
    for path in (Path(__file__), HELPER, CASES, DOCUMENT, PREFIX):
        digest.update(path.read_bytes())
    return digest.hexdigest()


class CombatDriver(sortie.SortieDriver):
    def reset(self):
        game = self.work / 'game'
        (game / 'Alpha Centauri.Ini').write_text(
            '[Alpha Centauri]\nDirectDraw=0\nds3d=0\neax=0\nDisableOpeningMovie=1\nVideo Mode=1024\n'
            '[PREFERENCES]\nForceOldVoxelAlgorithm=1\n')
        command = [str(self.wine), str(original.transport.runtime / 'pythonw.exe')]
        command.extend(map(original.transport.winpath, (HELPER, game / 'terranx.exe', self.events, self.arm, self.stop)))
        self.process = subprocess.Popen(command, cwd=game, env=self.env, stdout=self.log, stderr=self.log)


def santiago_paint(image, vision):
    caption = prior.hive_trace.original_label(image, vision, 'contact-message', (315, 245, 843, 266),
                                                paint.BLUE, parent='contact')
    if 'COLONEL SANTIAGO OF THE SPARTANS ON CHANNEL 8' not in caption['label']:
        raise VisionError('Original incoming call is not the measured Spartan contact')
    items = [
        paint.element('contact', 'dialog', 'Communications Officer',
                      paint.bounds(image, (161, 210, 858, 552), {(73, 108, 61)}), 'painted-frame'),
        paint.element('portrait', 'image', 'Colonel Santiago',
                      paint.bounds(image, (176, 243, 310, 404), {(30, 53, 30)}), 'painted-frame', 'contact'),
        replay.glyph(image, vision, 'title', (401, 216, 622, 240), paint.BLUE, 'COMMUNICATIONS OFFICER', 'contact'),
        caption, replay.glyph(image, vision, 'contact-last-line', (315, 266, 843, 285), paint.BLUE, 'THROUGH?', 'contact'),
    ]
    for index, name in enumerate(('YES, SWITCH TO MAIN VIEWSCREEN.', 'NO, CLOSE THE CHANNEL.', 'DISPLAY FACTION LEADER PROFILE.')):
        y = 414 + 22 * index
        key = f'option-{index}'
        selected = image.getpixel((824, y + 9)) in paint.SELECTED_FILL
        label = replay.glyph(image, vision, key + '-label', (184, y + 2, 540, y + 18), paint.BLACK, name, key,
                             alternate='YOS, SWITCH TO MAIN VIEWSCREEN.' if index == 0 else None)
        items.extend((paint.element(key, 'option', name, paint.bounds(image, (180, y, 840, y + 20), paint.spatial.CONTROL_FILL),
                                    'painted-control', 'contact', selected=selected), label))
    items.extend((paint.element('ok', 'button', 'OK', paint.bounds(image, (180, 486, 840, 511), paint.spatial.CONTROL_FILL),
                                'painted-control', 'contact'),
                  replay.glyph(image, vision, 'ok-label', (487, 488, 535, 507), paint.BLACK, 'OK', 'ok')))
    return items


class CombatVision(sortie.SortieVision):
    def close_known_prompt(self, driver, image):
        rgb = image.convert('RGB')
        try:
            contact = santiago_paint(rgb, self)
        except VisionError:
            return super().close_known_prompt(driver, rgb)
        year = original.native(driver)['turn']
        if year not in (454, 455) or [item['id'] for item in contact if item.get('selected')] != ['option-0']:
            raise VisionError('Original Spartan incoming call appears outside its verified branch')
        self.events.append({'id': 'spartan-call', 'native_turn': year, 'locations': prior.location_set(contact)})
        driver.click(350, 446)

        def declined(frame):
            items = santiago_paint(frame.convert('RGB'), self)
            if [item['id'] for item in items if item.get('selected')] != ['option-1']:
                raise VisionError('Original Spartan Close the Channel focus has not settled')
            return items

        focused = self.wait(driver, declined, self.path / 'spartan-call-decline.png', 20)
        if original.native(driver)['turn'] != year:
            raise ProtocolError('Original Spartan call focus advanced the native year')
        self.events.append({'id': 'spartan-call-decline', 'native_turn': year, 'locations': prior.location_set(focused)})
        driver.key('Enter')
        return True


def inputs(folder, fixture):
    prior_case, = read_json(sortie.CASES)['cases']
    source, session, references = sortie.inputs(folder, prior_case['input'])
    archive = read_json(PREFIX)
    if (fixture['source_save_sha256'] != prior_case['input']['save']['sha256']
            or campaign.digest(PREFIX) != fixture['prefix_archive_sha256']
            or archive['repeat'] != 2 or archive['reference']['adapter_sha256'] != sortie.fingerprint()):
        raise ProtocolError('Original Peacekeeper combat lost the exact source save or verified sortie prefix')
    prefix = validate_observations(archive, read_json(sortie.CASES))[prior_case['id']]
    if fixture['prefix_years'] != list(references):
        raise ProtocolError('Original Peacekeeper combat prefix years differ')
    for year in fixture['watched_years']:
        name = f'my{year}.private.json'
        references[year] = read_json(replay.private_source(folder / name, fixture['source_files'][name]))['state']
    return source, session, references, prefix


def fight_calls(events):
    battles, pending = [], None
    for event in events:
        kind = event['kind']
        if kind == 'aircraft-fight-entry':
            if pending is not None:
                raise ProtocolError('Original Peacekeeper fight has an unpaired entry')
            pending = {'entry': event, 'inside': []}
        elif kind == 'aircraft-fight-return':
            if pending is None:
                raise ProtocolError('Original Peacekeeper fight has an unpaired return')
            pending['return'] = event
            battles.append(pending)
            pending = None
        elif pending is not None:
            pending['inside'].append(event)
    if pending is not None:
        raise ProtocolError('Original Peacekeeper fight is missing its return')
    return battles


def validate_combat(points, events):
    tail = points[-2:]
    for point, expected in zip(tail, ([46, [12, 48], 0, 0, 36], [44, [19, 57], 1, 1, 39]), strict=True):
        aircraft, = point['peacekeepers']['aircraft']
        primary, = point['primary_aircraft']
        if ([aircraft[key] for key in ('runtime_id', 'tile', 'damage', 'work', 'movement_spent')] != expected
                or (aircraft['owner'], aircraft['prototype_id'], aircraft['home_base_id']) != (7, 458, 6)
                or {key: value for key, value in aircraft.items() if key != 'home_base_id'} != dict(primary, damage=expected[2])):
            raise ProtocolError('Original Peacekeeper combat has an unverified settled aircraft outcome')
    if tail[-1]['primary_aircraft'][0]['damage'] != 2:
        raise ProtocolError('Original primary damage comparison differs from its sealed value')
    battles = fight_calls(events)
    if len(events) != 48 or [battle['entry']['option'] for battle in battles] != [0] * 9 + [1]:
        raise ProtocolError('Original Peacekeeper combat assessment/commit sequence has changed')
    for assessment in battles[:-1]:
        if (assessment['entry']['aircraft'] != assessment['return']['aircraft'] or
                not all(row['kind'] == 'aircraft-battle-compute' and row['inside_fight'] for row in assessment['inside'])):
            raise ProtocolError('Original Peacekeeper assessment has a write or an aircraft state change')
    committed = battles[-1]
    entry, returned = committed['entry'], committed['return']
    if (entry['turn'], entry['active'], entry['aircraft']['slot'], entry['aircraft']['tile'], entry['target_tile']) != (
            454, 7, 45, [19, 57], [19, 59]) or (returned['result'], returned['aircraft']['slot']) != (1, 44):
        raise ProtocolError('Original Peacekeeper commitment changed its actors, tiles, or returned result')
    first, second, damage, removal, copied_slot = committed['inside']
    if [row['kind'] for row in committed['inside']] != ['aircraft-battle-compute'] * 2 + [
            'aircraft-damage-write', 'removal-entry', 'removal-return']:
        raise ProtocolError('Original Peacekeeper commitment lost its compute or side effect')
    for call in (first, second):
        defender = call['defender']
        if ([defender[key] for key in ('slot', 'owner', 'prototype_id', 'tile', 'damage')] != [40, 4, 257, [19, 59], 12]
                or call['attacker'] != entry['attacker'] or not call['inside_fight']):
            raise ProtocolError('Original Peacekeeper computation changed the actual involved units')
    if (damage['previous_damage'], damage['aircraft']['damage'], damage['inside_fight']) != (0, 1, True):
        raise ProtocolError('Original Peacekeeper native damage change is outside the measured fight')
    if (removal['victim'] != dict(first['defender'], damage=26) or removal['aircraft_is_victim']
            or copied_slot['removed_slot'] != 40 or copied_slot['aircraft'] != dict(removal['aircraft'], slot=44)):
        raise ProtocolError('Original Peacekeeper combat did not preserve the damaged aircraft through target removal')
    if any((row['owner'], row['prototype_id']) == (4, 257)
           for row in points[-1]['world']['native']['units']):
        raise ProtocolError('Original Morgan Chaos Rover remains after its measured removal')
    return {'assessment_count': len(battles) - 1, 'commit_count': 1,
            'compute_count': sum(row['kind'] == 'aircraft-battle-compute' for row in events),
            'tracked_compactions': sum(row['kind'] == 'removal-return' for row in events)}


def capture(args, directory, fixture):
    source, session, references, prefix = inputs(args.inputs, fixture)
    save_sha = fixture['source_save_sha256']
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Original Peacekeeper combat requires 4 GiB of disposable scratch')
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), CombatVision(directory)
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = CombatDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('assets_sha256', 'executable_sha256', 'engine_version')):
            raise ProtocolError('Original Peacekeeper combat runtime differs from its campaign')
        game = driver.work / 'game'
        components = sortie.rules(game)
        saves = game / 'saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original Peacekeeper combat has an unrelated save in its selector')
        copied = saves / source.name
        shutil.copyfile(source, copied)
        copied.chmod(0o600)
        replay.private_source(copied, save_sha)
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if hashlib.sha256(terrain).hexdigest() != session['map_sha256']:
            raise ProtocolError('Original Peacekeeper combat preview map differs')
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, menu, vision, directory, 1)
        raw, loaded = prior.load(driver, vision, directory, copied, 2551)
        controller = campaign.Campaign(driver, vision, directory, saves)
        points = []
        for year in references:
            if year != 2551:
                raw, _ = replay.advance(driver, vision, directory, controller, year)
            observed = sortie.point(driver, vision, directory, controller, raw, year)
            observed['comparison_to_primary_campaign'] = sortie.launch.comparison(observed, references[year])
            if year <= 2553:
                if observed != prefix['trace'][year - 2551]:
                    raise ProtocolError('Original Peacekeeper fresh replay differs from its repeat-backed prefix')
            else:
                observed['primary_aircraft'] = sortie.focus(references[year])['aircraft']
            points.append(observed)
            campaign.write_json(directory / 'combat-progress.json', {'trace': points, 'notices': vision.events})
            if year == 2553:
                actor, = observed['peacekeepers']['aircraft']
                driver.arm_after_hold(actor['runtime_id'])
        events = driver.finish()
        outcome = validate_combat(points, events)
        for path in (copied, source):
            replay.private_source(path, save_sha)
        hidden_fields = ('instruction', 'caller_return', 'destroy_caller_return')
        measured = [{key: value for key, value in row.items() if key not in hidden_fields} for row in events]
        loaded['selector']['elements'] = [row for row in loaded['selector']['elements'] if row['id'] != 'filename-selection']
        if loaded != prefix['load'] or vision.events[:len(prefix['notices'])] != prefix['notices']:
            raise ProtocolError('Original Peacekeeper prefix Load or original notices differ')
        if [row['id'] for row in vision.events[len(prefix['notices']):]] != ['spartan-call', 'spartan-call-decline']:
            raise ProtocolError('Original Peacekeeper replay missed the measured Spartan incoming call or focus')
        output = {'load': loaded, 'trace': points, 'events': measured, 'notices': vision.events,
                  'rules': components, 'outcome': outcome}
        metadata = dict(driver.metadata, source_save_sha256=save_sha, map_sha256=session['map_sha256'],
                        original_rules_sha256=prior.hive_trace.RULES_SHA, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256, prefix_archive_sha256=fixture['prefix_archive_sha256'])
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
        raise ProtocolError('Undeclared original Peacekeeper combat request')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original Peacekeeper combat requires owner-only artifacts')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, directory, case['input'])
    if fingerprint() != before:
        raise ProtocolError('Original Peacekeeper combat adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError, subprocess.SubprocessError) as error:
        print(f'Original Peacekeeper combat failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
