#!/usr/bin/env python3
"""Capture a live, ordinary original Alien Crossfire campaign in private storage."""

import argparse
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
import time

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from protocol import ProtocolError
from state_trace import ai_opening_original as opening
from state_trace import ai_original_unit_design_original as designs
from state_trace import ai_rival_pods_original as pods
from state_trace import diplomacy_live_original as diplomacy
from state_trace import original, save_load_original as persistence
from state_trace import world_locations_original as locations
from ui import save_load_locations_original as persistence_paint
from ui import workshop_research_auto_design_original as workshop
from ui.vision import VisionError


SITES = {(1, 3), (9, 13), (12, 8), (14, 60), (19, 67), (32, 20), (37, 53)}
YEAR_ORIGIN = 2100
START_TURN = 1


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, entry):
    scratch = path.with_suffix(path.suffix + '.tmp')
    scratch.write_text(json.dumps(entry, indent=2) + '\n')
    scratch.replace(path)


class DecisionRequired(RuntimeError):
    pass


class CampaignVision(pods.ColonyVision):
    def close_known_prompt(self, driver, image):
        for top in (24, 176, 12, 194):
            try:
                self.require_text(image, (375, top + 1, 650, top + 27), 'SELECT RESEARCH GOAL')
            except VisionError:
                continue
            raise DecisionRequired('original directed research chooser')
        try:
            self.require_text(image, (275, 94, 753, 126), 'OUR RESEARCHERS HAVE MADE A BREAKTHROUGH')
        except VisionError:
            return super().close_known_prompt(driver, image)
        raise DecisionRequired('original human research breakthrough')


class Campaign:
    def __init__(self, driver, vision, path, save_dir):
        self.driver, self.vision, self.path, self.save_dir = driver, vision, path, save_dir
        self.current = None
        self.pending = None
        self.action_index = 0
        self.completed = 0
        self.history = path / 'actions.private.jsonl'
        self.last_world = None

    def log(self, kind, **fields):
        with self.history.open('a') as stream:
            row = dict(index=self.action_index, action=kind, **fields)
            stream.write(json.dumps(row) + '\n')
        self.action_index += 1

    def screen(self, label):
        name = self.path / f'{label}.png'
        self.driver.snapshot(name)
        return name

    def raw(self):
        return original.native(self.driver)

    def context(self):
        memory = original.NativeMemory(self.driver)
        try:
            return {'mode': memory.image_word(0x00939288),
                    'selected_native_slot': memory.image_word(0x0093928C, signed=True)}
        finally:
            memory.close()

    def world(self, raw):
        memory = original.NativeMemory(self.driver)
        try:
            queues = designs.read_queues(memory, raw)
            prototypes = designs.read_registry(memory)
        finally:
            memory.close()
        relations = diplomacy.native_diplomacy(self.driver)
        grid = locations.tiles_at_checkpoint(self.driver, raw['map'])
        by_xy = {tuple(row[1:3]): row for row in grid['tiles']}
        actors = {key: [{'native_slot': row['runtime_id'], 'owner': row['owner'], 'tile': [row['x'], row['y']],
                        'tile_visibility_mask': by_xy[row['x'], row['y']][6]} for row in raw[key]]
                  for key in ('units', 'bases')}
        return dict(native=raw, all_faction_diplomacy=relations, queues=queues, prototype_registry=prototypes,
                    world_tiles=grid, entity_locations=actors, active_selection=self.context())

    def hud(self, frame, year):
        with self.vision.Image.open(frame) as shot:
            image = shot.convert('RGB')
        ocr = self.vision.vision
        rows = []
        for identifier, box, color, expected in (
            ('mission-year', (784, 726, 900, 741), (71, 144, 161), f'MISSION YEAR {year}'),
            ('turn-complete', (835, 576, 966, 592), (228, 104, 24), 'TURN COMPLETE'),
        ):
            try:
                label = persistence_paint.text(image, box, color, ocr)
                if label == expected:
                    rows.append({'id': identifier, 'label': label, 'bounds': persistence_paint.bounds(image, box, {color})})
            except VisionError:
                pass
        return {'size': list(image.size), 'space': 'viewport-pixels-top-left', 'elements': rows}

    def turn_receipt(self, raw, start=False):
        year = YEAR_ORIGIN + raw['turn']
        if self.current is not None and (raw['turn'] != self.current + 1 or start):
            raise ProtocolError('Original campaign did not advance exactly one turn')
        if self.current is None and (not start or raw['turn'] != START_TURN):
            raise ProtocolError('Original campaign did not start at the expected native year')
        if {p['id'] for p in raw['players']} != set(range(1, 8)) or [p['id'] for p in raw['players'] if p['is_human']] != [1]:
            raise ProtocolError('Original campaign lost the declared seven faction slots or human seat')
        frame = self.screen(f'my{year}-map')
        state = self.world(raw)
        if self.raw() != raw:
            raise ProtocolError('Original campaign world changed during a settled checkpoint')
        changes = {}
        if self.last_world is not None:
            for previous, player in zip(self.last_world['native']['players'], raw['players'], strict=True):
                changes[str(player['id'])] = {'acquired': sorted(set(player['owned_tech_ids']) - set(previous['owned_tech_ids'])),
                                               'target_before': previous['research_target'], 'target_after': player['research_target']}
        self.current = raw['turn']
        self.completed = self.current - START_TURN
        self.last_world = state
        write_json(self.path / f'my{year}.private.json', dict(native_turn=raw['turn'], year=year, completed_turns=self.completed,
                                                            state=state, research_changes=changes, hud=self.hud(frame, year)))
        self.log('settled', year=year, completed=self.completed)
        print('SETTLED', year, 'completed', self.completed, 'bases', len(raw['bases']), 'actors', len(raw['units']),
              'research', {owner: changes[owner]['acquired'] for owner in changes if changes[owner]['acquired']}, flush=True)
        if self.completed % 10 == 0:
            self.save()

    def save(self):
        if self.pending is not None or self.current is None or self.completed % 10:
            raise ProtocolError('Original campaign saves are taken at settled ten-turn milestones')
        name = 'TRACE.SAV' if self.completed == 0 else f'TRACE{self.completed:03d}.SAV'
        retained = self.save_dir / name
        if retained.exists():
            raise ProtocolError('Original campaign save filename is already in use')
        expected = self.raw()
        prefix = f'save-{self.completed:03d}'
        self.screen(prefix + '-before')
        original.base.raw_key(self.driver, 'ctrl+s')
        frame = self.path / f'{prefix}-opened.png'
        persistence.wait_text(self.driver, self.vision, frame, persistence.TITLE_BOX, 'SAVE')
        subprocess.run(['xdotool', 'type', '--clearmodifiers', '--delay', '90', name], env=self.driver.env, check=True, timeout=10)
        time.sleep(.5)
        frame = self.screen(prefix + '-named')
        with self.vision.Image.open(frame) as shot:
            image = shot.convert('RGB')
            controls = persistence_paint.buttons(image, self.vision.vision, False)
            ink = persistence_paint.bounds(image, (365, 481, 665, 492), {persistence_paint.BLUE})
            field = persistence_paint.bounds(image, (359, 473, 666, 498), {persistence_paint.BLUE})
        ok, = [row['bounds'] for row in controls if row['id'] == 'ok']
        self.driver.click((ok[0] + ok[2]) // 2, (ok[1] + ok[3]) // 2)
        source = self.driver.work / 'game/saves' / name
        deadline = time.monotonic() + 30
        previous = None
        while time.monotonic() < deadline:
            if source.is_file() and source.stat().st_size > 0:
                observed = (source.stat().st_size, digest(source))
                if previous == observed and self.raw() == expected:
                    break
                previous = observed
            time.sleep(.35)
        else:
            raise ProtocolError('Original campaign save did not produce reversible native bytes in the known path')
        shutil.copyfile(source, retained)
        retained.chmod(0o600)
        if digest(retained) != previous[1]:
            raise ProtocolError('Saved original campaign bytes changed during the private copy')
        self.screen(prefix + '-confirmed')
        receipt = dict(native_turn=self.current, year=YEAR_ORIGIN + self.current, completed_turns=self.completed,
                       path=str(retained), byte_count=previous[0], sha256=previous[1], viewport_controls=controls,
                       filename_field_bounds=field, painted_filename_ink_bounds=ink)
        write_json(self.path / f'{prefix}.private.json', receipt)
        self.log('saved', **receipt)
        print('SAVED', receipt['year'], retained, receipt['sha256'], flush=True)

    def wait_pending(self):
        if self.pending is None:
            raise ProtocolError('There is no original turn awaiting settlement')
        frame = self.path / f'my{YEAR_ORIGIN + self.pending}-advance.png'
        previous = None
        deadline = time.monotonic() + 75
        while time.monotonic() < deadline:
            self.driver.snapshot(frame)
            with self.vision.Image.open(frame) as shot:
                if self.vision.close_known_prompt(self.driver, shot):
                    self.log('original-known-acknowledgment', frame=str(frame))
                    previous = None
                    continue
            raw = self.raw()
            if raw['turn'] > self.pending:
                raise ProtocolError('The original passed the expected turn boundary')
            if raw['turn'] == self.pending and not diplomacy.native_diplomacy(self.driver)['modal']:
                if raw == previous:
                    self.pending = None
                    self.turn_receipt(raw)
                    return
                previous = raw
            time.sleep(.4)
        raise DecisionRequired(f'original turn {self.pending} has an unrecognized pending screen')

    def advance_one(self):
        if self.pending is not None:
            self.wait_pending()
            return
        if self.completed % 10 == 0 and not (self.path / f'save-{self.completed:03d}.private.json').is_file():
            raise ProtocolError('The current original save milestone still needs its verified save')
        frame = self.path / f'my{YEAR_ORIGIN + self.current}-preturn.png'
        pods.stock.prepare_round(self.driver, self.vision, self.path, f'my{YEAR_ORIGIN + self.current}-review')
        original.timing.hold_units(self.driver)
        opening.wait_turn_complete(self.driver, self.vision, frame)
        self.log('turn-complete', year=YEAR_ORIGIN + self.current, point=[890, 584], frame=str(frame))
        self.pending = self.current + 1
        self.driver.click(890, 584)
        self.wait_pending()

    def command(self, words):
        if words[0] == 'advance' and len(words) == 2:
            count = int(words[1])
            if not 1 <= count <= 20:
                raise ValueError('Run at most 20 original rounds per segment')
            for _ in range(count):
                self.advance_one()
        elif words[0] == 'key' and len(words) == 2:
            stem = f'action-{self.action_index:04d}'
            self.screen(stem + '-before')
            original.base.raw_key(self.driver, words[1])
            self.log('key', key=words[1], screen=stem, native_year=YEAR_ORIGIN + self.raw()['turn'])
            time.sleep(.4)
            self.screen(stem + '-after')
        elif words[0] in ('click', 'double-click') and len(words) == 3:
            x, y = map(int, words[1:])
            if not 0 <= x < 1024 or not 0 <= y < 768:
                raise ValueError('Original action is outside the viewport')
            stem = f'action-{self.action_index:04d}'
            self.screen(stem + '-before')
            if words[0] == 'click':
                self.driver.click(x, y)
            else:
                subprocess.run(['xdotool', 'mousemove', str(x), str(y), 'click', '--repeat', '2', '--delay', '120', '1'],
                               env=self.driver.env, check=True, timeout=10)
            self.log(words[0], point=[x, y], screen=stem, native_year=YEAR_ORIGIN + self.raw()['turn'])
            time.sleep(.4)
            self.screen(stem + '-after')
        elif words == ['status']:
            raw = self.raw()
            print('STATUS', 'current', self.current, 'pending', self.pending, 'raw', raw['turn'], self.context(),
                  'human', [p['owned_tech_ids'] for p in raw['players'] if p['is_human']], flush=True)
        elif words[0] == 'inspect' and len(words) == 2 and words[1].replace('-', '').isalnum():
            frame = self.screen(words[1])
            write_json(self.path / f'{words[1]}.private.json', self.world(self.raw()))
            print('SCREEN', frame, flush=True)
        elif words == ['save']:
            self.save()
        else:
            raise ValueError('Unknown campaign input')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    parser.add_argument('--saves', type=Path, required=True)
    args = parser.parse_args()
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private original campaign runtime space')
    for path in (args.artifacts, args.saves):
        if path.stat().st_mode & 0o077:
            raise ProtocolError('Original campaign capture directory must be owner-only')
    with ExitStack() as cleanup:
        observer, vision = original.base.FactionVision(), CampaignVision()
        cleanup.callback(observer.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, args.artifacts)
        cleanup.callback(driver.close)
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = maps / 'PLANET.MP'
        terrain.write_bytes(pods.farm_resource_map(SITES))
        write_json(args.artifacts / 'session.private.json', dict(driver.metadata, source_sha256=digest(SOURCE),
                                                               map_sha256=digest(terrain), seed=1, custom_rules=['directed-research'],
                                                               viewport=[1024, 768], runtime=str(driver.work), stock_factions=True))
        workshop.setup(driver, observer, vision, args.artifacts, 1)
        campaign = Campaign(driver, vision, args.artifacts, args.saves)
        raw = original.stable(driver, vision, args.artifacts / 'opening-map.png', 45, 1)
        pods.read_initial_census(driver, raw, SITES)
        try:
            campaign.turn_receipt(raw, start=True)
        except (OSError, ValueError, ProtocolError, VisionError, subprocess.SubprocessError) as error:
            print('INITIAL CAMPAIGN SAVE INTERRUPTED', error, flush=True)
        while True:
            try:
                words = shlex.split(input('ORIGINAL CAMPAIGN> '))
                if words == ['quit']:
                    break
                if words:
                    campaign.command(words)
            except DecisionRequired as reason:
                capture = campaign.screen(f'pending-{campaign.action_index:04d}')
                campaign.log('decision-required', detail=str(reason), frame=str(capture))
                print('DECISION', reason, capture, flush=True)
            except (OSError, ValueError, ProtocolError, VisionError, subprocess.SubprocessError) as error:
                print('CAMPAIGN INTERRUPTED', error, flush=True)


if __name__ == '__main__':
    main()
