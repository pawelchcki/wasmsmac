"""Normalize the owner-typed original Crossfire T1270–T1280 continuation."""

import argparse
from collections import Counter
import json
from hashlib import sha256
from pathlib import Path

from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, world_hash
from state_trace.original_campaign_verify import require
from state_trace.post_retirement_t510_extract import row
from state_trace.post_retirement_t1250_extract import normalized_world, oak_queue
from state_trace.post_retirement_t1260_extract import digest_fields, frame_match
from state_trace.post_retirement_t1210_extract import (
    DIPLOMACY, VIEWS, checked_click_inside, checked_ref, controls, pinned_json, position,
)

TYPED_SHA = '8b116886e5e492d6e0ae77a8a8faa208c16b3c25a4d970e82069410d1a8037da'
TYPED_BYTES = 4080792
PRIOR_SHA = '762794f6ae0b062714687d8721dda08e42f9b892149b56d610b59397427fef00'
ARCHIVES = Path(__file__).with_name('recovered-campaign-observations')
PRIOR_SAVE = '31750cdfaef13dc474cacddca3d0aca545a7778f0e243958d922561b797f0d61'
SAVE_SHA = 'fab715af82198d2da4ddf7610e9e024b2c6ff0fba83298958ad40c563fa3cce1'
SAVE_RECEIPT_SHA = 'b5e98d5d78df11f53fd47999c33017454d55bb81183c5481a188f5ddf58c36c0'
FINAL_SHA = '81167770b9d1d4c7e74072ad51eff8f15505efc290d831dff48ef6c0ddd894ba'
EPOCH = 'recovery'
YEARS = tuple(range(3371, 3382))
OK = [182, 422, 840, 442]
ORDINARY = {'click': {'point', 'native_year', 'actual_frame'}, 'turn-complete': {'point', 'year'},
            'settled': {'year', 'completed'}, 'decision-required': set(), 'key': {'native_year', 'key'}}
PROOF = {'exact_prior_seal': 'b4e38c36bd5d7a32961306fd0824784125ab08f222d0ec5dbb5acd5adf78881a',
 'same_recovery_runtime_epoch': True,
 'sealed_sources': 721,
 'strict_settled_worlds': 11,
 'ordinary_turns': 10,
 'last_year': 3381,
 'last_native_turn': 1281,
 'prior_files_unchanged': 133,
 'confirmed_original_action': 619,
 'save_sha256': 'fab715af82198d2da4ddf7610e9e024b2c6ff0fba83298958ad40c563fa3cce1',
 'strict_world_sha256': '81167770b9d1d4c7e74072ad51eff8f15505efc290d831dff48ef6c0ddd894ba',
 'sunspot_original_ack': 566,
 'prior_hive_reserve': 53089,
 'later_hive_reserve_samples': [57352, 57352, 57352, 57352, 57352],
 'recovered_cadence_saves': 8,
 'recovered_ordinary_turns': 74}
SOURCE = {'archive_sha': 'bcded88930c1edbe9fbee4be4b6c68768e867ffa48e856781aa421833de8378b',
 'manifest_sha': '32f8aa2eb66757d0eb9e24709b21f91cacd812602938a9e12a93b226321add8a',
 'timeline_sha': '4e342ce785d196c57065f2e2891abd49eb100080501050b5c913432304ba0bbd'}


def checked_journal(entries):
    require([e['index'] for e in entries] == list(range(541, 620))
            and Counter(e['action'] for e in entries) ==
                {'click': 34, 'decision-required': 24, 'turn-complete': 10, 'settled': 10, 'key': 1},
            'Original continuation journal inventory differs')
    for entry in entries:
        require(set(entry) == ORDINARY[entry['action']] | {'index', 'action'}, 'Unexpected typed action field')
        if 'point' in entry:
            position(entry['point'])
        if entry['action'] == 'click':
            checked_ref(entry['actual_frame'])
    require([(r['year'], r['point']) for r in entries if r['action'] == 'turn-complete'] ==
                [(year, [890, 584]) for year in YEARS[:-1]]
            and [(r['year'], r['completed']) for r in entries if r['action'] == 'settled'] ==
                [(year, year - 2101) for year in YEARS[1:]]
            and [(r['index'], r['key'], r['native_year']) for r in entries if r['action'] == 'key'] ==
                [(617, 'ctrl+s', 3381)],
            'Original ordinary or save-dialog chronology differs')
    return [entry | {'epoch': EPOCH} for entry in entries]


def project(typed, prior):
    require((typed['version'], typed['epoch'], typed['source_verification'], typed['sources']) ==
            (1, EPOCH, PROOF, SOURCE), 'Typed original continuation provenance differs')
    journal = checked_journal(typed['actual_journal'])
    require(checked_ref(typed['journal_source'])['sha256'] ==
            '03171a2b4a663f20ac0a2a423b22f4afe0272675ff165357eebc5878121ff786',
            'Original continuation journal source differs')
    anchor = prior['route'][-1]
    require(anchor['id'] == 'recovery:MY3371' and prior['audit']['save_game']['settled_stage'] == anchor['id']
            and prior['audit']['save_game']['sha256'] == PRIOR_SAVE
            and prior['audit']['save_game']['actual_original_confirm_action_index'] == 540
            and prior['original_journal'][-1]['index'] == 540
            and typed['previous_anchor']['archive']['sha256'] == prior['audit']['source']['archive_sha']
            and typed['previous_anchor']['manifest']['sha256'] == prior['audit']['source']['manifest_sha']
            and typed['previous_anchor']['timeline']['sha256'] == prior['audit']['source']['timeline_sha']
            and typed['previous_anchor']['exact_save'] == {'bytes': 333600, 'sha256': PRIOR_SAVE}
            and typed['previous_anchor']['exact_save_receipt'] == prior['audit']['save_game']['receipt'],
            'Original frozen T1270 save seam differs')
    for ref in typed['previous_anchor'].values():
        checked_ref(ref)
    route, worlds = [], {}
    previous = None
    for year, w in zip(YEARS, typed['worlds'], strict=True):
        require((w['epoch'], w['year'], w['native_turn'], w['completed_turns'], w['native']['turn']) ==
                (EPOCH, year, year - 2100, year - 2101, year - 2100)
                and w['hud']['size'] == VIEWS['viewport_size'] and w['hud']['space'] == VIEWS['paint']
                and [w['diplomacy'][k] for k in DIPLOMACY] == [0, 0, 0, 2],
                'Original strict native calendar, diplomacy, or viewport differs')
        world = normalized_world(w)
        digest = world_hash(world)
        worlds.setdefault(digest, world)
        source, frame = checked_ref(w['source']), checked_ref(w['frame'])
        stage = {'id': f'{EPOCH}:MY{year}', 'epoch': EPOCH, 'year': year, 'world': digest,
                 'source': {'checkpoint_sha256': source['sha256'], 'frame_sha256': frame['sha256']},
                 'source_receipt': source, 'frame_receipt': frame,
                 'native': {'turn': w['native_turn'], 'modal': 0, 'base_count': 37, 'unit_count': 2048},
                 'paint': controls(w['hud']['elements']), 'native_diplomacy': {k: w['diplomacy'][k] for k in DIPLOMACY},
                 'active_selection': w['active_selection'], 'research_changes': w['research_changes']}
        route.append(stage)
        players = world['native']['players']
        if previous is None:
            require(stage == {k: v for k, v in anchor.items() if k != 'market_witness'}
                    and prior['worlds'][anchor['world']] == world,
                    'Original overlapped MY3371 world, frame or epoch differs')
        else:
            changes = {str(n['id']): {'acquired': sorted(set(n['owned_tech_ids']) - set(o['owned_tech_ids'])),
                                       'target_before': o['research_target'], 'target_after': n['research_target']}
                       for o, n in zip(previous, players, strict=True)}
            require(w['research_changes'] == changes and [(k, e['acquired']) for k, e in changes.items() if e['acquired']] == [],
                    'Original observed research transition differs')
        previous = players
    require(route[-1]['source']['checkpoint_sha256'] == FINAL_SHA, 'Original last strict settlement digest differs')
    notices = project_measurements(typed['market_notice_measurements'], typed['riot_notice_measurements'], journal)
    market = project_market(typed['settled_market_native'], route, worlds)
    require(route[0] == anchor, 'Original overlapped Market witness differs')
    episodes = project_sunspot(typed['special_events'], journal, notices, market)
    scheduled = project_save(typed['save'], journal)
    doc = {'version': 1, 'mode': 'original campaign with authenticated restart',
           'coordinates': VIEWS, 'provenance': CAMPAIGN_PROVENANCE | {'typed_sha256': TYPED_SHA, 'prior_archive_sha256': PRIOR_SHA},
           'route': route, 'worlds': worlds, 'original_journal': journal,
           'original_inputs': [a for a in journal if a['action'] in ('click', 'turn-complete', 'key')],
           'audit': {'seam': {'stage': anchor['id'], 'prior_save_action': {'epoch': EPOCH, 'index': 540},
                             'prior_original_extraction': typed['previous_anchor']},
                     'source': SOURCE, 'journal_source': typed['journal_source'], 'source_verification': PROOF,
                     'ui_measurements': notices, 'settled_market': market, 'episodes': episodes, 'save_game': scheduled}}
    validate(doc)
    return doc


def project_measurements(markets, riots, journal):
    actions = {a['index']: a for a in journal}
    result = []
    riot_years = [year for year in YEARS[1:] if year != 3375]
    riot_by_year = dict(zip(riot_years, riots, strict=True))
    for year, market in zip(YEARS[1:], markets, strict=True):
        m = market['measurement']
        mid = m['original_pending_action']
        require(m['native_pending'] == year - 2100 and actions[mid]['action'] == 'decision-required'
                and m['measured_ok_bounds'] == OK and m['next_original_point'] == [511, 432],
                'Original Market notice scope differs')
        checked_ref(market['source'])
        for key in ('measured_paint', 'exact_calibration', 'world'):
            digest_fields(m[key], ('sha256',))
        glyph = m['painted_deadline']
        result.append(market | {'id': f'{EPOCH}:MY{year}:market', 'epoch': EPOCH, 'year': year,
                                'paint': [row('deadline', glyph['text'], glyph['bounds']), row('ok', 'OK', OK)],
                                'input': frame_match(actions, m['measured_paint'], [511, 432], year - (year >= 3380), mid + 1)})
        if year not in riot_by_year:
            continue
        riot = riot_by_year[year]
        r = riot['measurement']
        rid = r['original_pending_action']
        require(r['native_pending'] == year - 2100 and mid < rid
                and actions[rid]['action'] == 'decision-required'
                and r['controls'] == [[511, 452], [675, 482]]
                and r['exact_paint_region'] == [175, 255, 843, 497], 'Original routine riot scope differs')
        checked_ref(riot['source'])
        for key in ('before', 'before_world', 'selected_paint', 'selected_world',
                    'focus_calibration', 'expected_offer_calibration'):
            digest_fields(r[key], ('sha256',))
        region = row('dialog-region', 'Measured Civil Disorder region', r['exact_paint_region'])
        result.append(riot | {'id': f'{EPOCH}:MY{year}:civil-disorder', 'epoch': EPOCH, 'year': year, 'phases': [
            {'id': 'offer', 'paint': [region], 'input': frame_match(actions, r['before'], [511, 452], year, rid + 1)},
            {'id': 'proceed-focused', 'paint': [region],
             'input': frame_match(actions, r['selected_paint'], [675, 482], year, rid + 2)},
        ]})
    return result


def project_market(samples, route, worlds):
    result = []
    require(set(samples) == {str(y) for y in YEARS}, 'Original Market settlement inventory differs')
    for stage in route:
        year = stage['year']
        entry = samples[str(year)]
        measured = entry['measurement']
        checked_ref(entry['source'])
        world = worlds[stage['world']]
        require((measured['year'], measured['native_turn'], measured['checkpoint_sha256'], measured['frame_sha256']) ==
                (year, year - 2100, stage['source']['checkpoint_sha256'], stage['source']['frame_sha256'])
                and measured['actual_diplomacy_context'] == stage['native_diplomacy']
                and measured['original_executable_sha256'] == CAMPAIGN_PROVENANCE['executable_sha256']
                and measured['faction_energy'] == {k: v['energy'] for k, v in world['relationships'].items()}
                and measured['faction_market_native_fields'].keys() == world['relationships'].keys(),
                'Original independent Market receipt differs from settled world')
        for hq in measured['original_installed_headquarters']:
            require(hq['native_base'] in world['native']['bases']
                    and hq['tile'] == [hq['native_base']['x'], hq['native_base']['y']],
                    'Original headquarters location differs')
        stage['market_witness'] = {k: measured[k] for k in ('actual_diplomacy_context',
                                                           'faction_market_native_fields', 'faction_energy',
                                                           'original_installed_headquarters')}
        result.append({'stage': stage['id'], **entry})
    return result


def project_save(save, journal):
    action = journal[-1]
    require((save['native_turn'], save['year'], save['completed_turns'], save['byte_count'],
             save['actual_original_confirm_action_index'], save['number_of_preexisting_native_saves']) ==
            (1281, 3381, 1280, 333600, 619, 133)
            and save['sha256'] == SAVE_SHA and save['original_rendered_exact_filename'] == 'TRACE1280.SAV'
            and save['all_preexisting_native_saves_byte_exact'] is True
            and save['recovery_and_primary_baseline_members_unchanged'] is True
            and save['actual_destination_scope'] == 'former-original-runtime-save-directory'
            and checked_ref(save['receipt'])['sha256'] == SAVE_RECEIPT_SHA
            and checked_ref(save['original_transport'])['sha256'] == 'c1e43237cda1057209e4a328033b5452e5a396bbcc51e751b0d1e3ced78d55c1'
            and (action['epoch'], action['index'], action['point']) == (EPOCH, 619, [437, 512])
            and save['original_actual_point'] == action['point']
            and checked_ref(save['actual_before_frame']) == action['actual_frame']
            and checked_ref(save['observed_named_frame']) != save['actual_before_frame'],
            'Original actual or named Save Game provenance differs')
    paint = controls(save['original_controls'])
    rgb = save['region_rgb_sha256']
    require(set(rgb) == {e['id'] for e in paint} == {'ok', 'ok-label', 'cancel', 'cancel-label'},
            'Original Save RGB region inventory differs')
    digest_fields(rgb, rgb.keys())
    button, = [e for e in paint if e['id'] == 'ok']
    checked_click_inside(action['point'], button['bounds'])
    paint.extend([row('filename-field', 'Save filename field', save['original_filename_field']),
                  row('filename-glyphs', 'TRACE1280.SAV', save['original_filename_glyphs'])])
    return save | {'epoch': EPOCH, 'settled_stage': 'recovery:MY3381', 'paint': paint}


def validate(doc):
    route, worlds, journal, audit = (doc[k] for k in ('route', 'worlds', 'original_journal', 'audit'))
    require(doc['version'] == 1 and doc['coordinates'] == VIEWS
            and doc['mode'] == 'original campaign with authenticated restart'
            and doc['provenance'] == CAMPAIGN_PROVENANCE | {'typed_sha256': TYPED_SHA, 'prior_archive_sha256': PRIOR_SHA}
            and audit['source'] == SOURCE and audit['source_verification'] == PROOF
            and [s['id'] for s in route] == [f'{EPOCH}:MY{y}' for y in YEARS]
            and {s['world'] for s in route} == worlds.keys(), 'Original normalized continuation scope differs')
    for year, stage in zip(YEARS, route, strict=True):
        world = worlds[stage['world']]
        native = world['native']
        require(stage['epoch'] == EPOCH and stage['year'] == year
                and stage['native'] == {'turn': year - 2100, 'modal': 0, 'base_count': 37, 'unit_count': 2048}
                and native['turn'] == stage['native']['turn']
                and stage['source'] == {'checkpoint_sha256': checked_ref(stage['source_receipt'])['sha256'],
                                        'frame_sha256': checked_ref(stage['frame_receipt'])['sha256']}
                and controls(stage['paint']) == stage['paint']
                and normalized_world({'native': native, 'queues': world['queues'],
                                      'prototype_registry': world['prototype_registry'],
                                      'diplomacy': {'relationships': world['relationships']},
                                      'native_world_tile_count': 1600,
                                      'native_world_tiles_typed_sha256': world['tile_grid_sha256']}) == world
                and world_hash(world) == stage['world'], 'Original normalized settled world differs')
    stripped = [{k: v for k, v in e.items() if k != 'epoch'} for e in journal]
    require(checked_journal(stripped) == journal
            and doc['original_inputs'] == [a for a in journal if a['action'] in ('click', 'turn-complete', 'key')],
            'Original normalized journal differs')
    measurements = audit['ui_measurements']
    def raw_notices(kind):
        return [{k: e[k] for k in ('source', 'measurement')} for e in measurements
                if e['id'].endswith(kind)]
    require(project_measurements(raw_notices(':market'), raw_notices(':civil-disorder'), journal)
            == measurements, 'Original measurement links differ')
    market = audit['settled_market']
    reconstructed = {str(e['measurement']['year']): {k: e[k] for k in ('source', 'measurement')} for e in market}
    # Revalidate witnesses without changing the caller's archive.
    route_copy = [s.copy() for s in route]
    require(project_market(reconstructed, route_copy, worlds) == market and route_copy == route,
            'Original Market witness differs')
    episodes = audit['episodes']
    raw_events = {e['source_id']: {k: e[k] for k in ('measurement', 'source')} for e in episodes}
    require(project_sunspot(raw_events, journal, measurements, market) == episodes,
            'Original Sunspot episode projection differs')
    check_progress(route, worlds, market)
    save = audit['save_game']
    body = {k: v for k, v in save.items() if k not in ('epoch', 'settled_stage', 'paint')}
    require(project_save(body, journal) == save and save['settled_stage'] == route[-1]['id']
            and route[-1]['source']['checkpoint_sha256'] == FINAL_SHA, 'Original normalized Save Game differs')


def serialize(typed_path, prior_path):
    typed = pinned_json(typed_path, TYPED_SHA, TYPED_BYTES)
    prior = pinned_json(prior_path, PRIOR_SHA)
    result = (json.dumps(project(typed, prior), ensure_ascii=True,
                         separators=(',', ':'), sort_keys=True) + '\n').encode()
    require(len(result) < 24_000_000, 'Normalized original tranche exceeds 24 MB')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--typed', type=Path, required=True)
    parser.add_argument('--prior-archive', type=Path, default=ARCHIVES / 'citizen-gaian-my3371.json')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = serialize(args.typed, args.prior_archive)
    with args.out.open('xb') as stream:
        stream.write(result)
    stored = args.out.read_bytes()
    require(stored == result, 'Stored normalized output differs')
    validate(json.loads(stored))
    print(sha256(stored).hexdigest())


def check_progress(route, worlds, markets):
    for offset, (stage, stock) in enumerate(zip(route, (1, 3, 5, 7, 9, 11, 13, 15, 1, 3, 5), strict=True)):
        world = worlds[stage['world']]
        gaia = world['native']['players'][0]
        queue = oak_queue(world)
        require((queue['project'], queue['minerals'], gaia['research_target'], gaia['research_accumulated'])
                == (74, stock, 50, 110 + 11 * offset), 'Original settled Oak or Gaian science differs')
    hive = markets[-1]['measurement']
    require(hive['faction_energy']['player:2'] == 73280
            and hive['faction_market_native_fields']['player:2'] == {'stake': 1701, 'deadline_turn': 1300},
            'Original terminal Hive Market readback differs')


SPECIAL_PINS = {'campaign-my3375-recovered-sunspot-disruption.measured-control': 'd1991021843ba886d850debc967423baccf9a52bb07eca2f5585fd7cf0c7d547',
 'campaign-my3375-recovered-sunspot-and-reserve-stable-phases': 'bd422b3b39ac92929107539f5edcd148c3bd688f369231e0d7a715194182d3dd',
 'campaign-my3375-recovered-sunspot-relevant-riot-offer.measured-control': '23c723a075810f4ceee158da7cbaf6919819769e885c70062b0d93d55f26f78c',
 'campaign-my3375-recovered-sunspot-relevant-riot-selected.measured-control': 'd07ffc4276bcc7b42afe9bbaaa857f1cdbb89778b5186409434a320154b28132'}

def project_sunspot(raw, journal, notices, markets):
    """Retain the six reserve observations and the separate original inputs."""
    require(raw.keys() == SPECIAL_PINS.keys(), 'Original Sunspot source inventory differs')
    episodes = []
    for name, pin in SPECIAL_PINS.items():
        event = raw[name]
        checked_ref(event['source'])
        canonical = json.dumps(event, sort_keys=True, separators=(',', ':')).encode()
        require(sha256(canonical).hexdigest() == pin, 'Original typed Sunspot evidence differs')
        episodes.append(event | {'source_id': name, 'epoch': EPOCH, 'year': 3375})
    sunspot, bracket, offer, selected = episodes
    actions = {a['index']: a for a in journal}
    before, after = [e for e in markets if e['measurement']['year'] in (3374, 3375)]
    market = next(e for e in notices if e['year'] == 3375 and e['id'].endswith(':market'))
    sm = sunspot['measurement']
    pending_market = market['measurement']['native_market_before_ack']
    require(pending_market['source_captured_world'] == market['measurement']['world']
            and market['input'] is not None and market['input']['index'] == 564,
            'Original Chief Economist frame or native source differs')

    phases = bracket['measurement']['world_readbacks']
    pending = [pending_market] + [e['measurement']['sampled_native_all_faction_reserves']
                                  for e in (sunspot, offer, selected)]
    sources = (before, market, sunspot, offer, selected, after)
    for phase, source in zip(phases, sources, strict=True):
        require(phase['source_sha256'] == source['source']['sha256'],
                'Original reserve phase receipt differs')
    for phase, entry in zip((phases[0], phases[-1]), (before, after), strict=True):
        m = entry['measurement']
        require((phase['observed_native_turn'], phase['actual_hive_reserve'], phase['actual_market']) ==
                (m['native_turn'], m['faction_energy']['player:2'], m['faction_market_native_fields']['player:2']),
                'Original settled reserve phase differs')
    for phase, sample in zip(phases[1:-1], pending, strict=True):
        require((phase['observed_native_turn'], phase['actual_hive_reserve'], phase['actual_market']) ==
                (sample['observed_raw_native_turn'], sample['all_faction_reserves']['player:2'],
                 sample['observed_market_fields']['player:2'])
                and sample['captured_before_original_notice_ack'] is True
                and sample['all_faction_reserves'].keys() == after['measurement']['faction_energy'].keys()
                and sample['observed_market_fields'].keys() == after['measurement']['faction_market_native_fields'].keys(),
                'Original pending reserve phase differs')

    for receipt, index in zip(bracket['measurement']['actual_original_acknowledgment_inputs'],
                              (564, 566, 568, 569), strict=True):
        require(all(receipt[k] == actions[index][k] for k in ('index', 'action', 'point', 'native_year')),
                'Original Sunspot interval input differs')
    sunspot['paint'] = [row(f'notice-line-{i}', glyph['text'], glyph['bounds'])
                       for i, glyph in enumerate(sm['observed_notice_glyphs'])]
    sunspot['paint'].append(row('ok', 'OK', sm['original_ok_bounds']))
    sunspot['input'] = frame_match(actions, {'sha256': sm['original_pending_frame_sha256']},
                                   sm['next_actual_ok_point'], 3375, 566)
    for event, index in ((offer, 568), (selected, 569)):
        m = event['measurement']
        event['paint'] = [row('dialog-region', 'Measured Civil Disorder region',
                              m['exact_prior_original_notice_region'])]
        event['input'] = frame_match(actions, {'sha256': m['frame_sha256']},
                                     m['next_known_original_input'], 3375, index)
        require(event['input'] is not None
                and m['original_full_native_sha256'] == m['sampled_native_all_faction_reserves']['source_captured_world']['sha256'],
                'Original special Civil Disorder frame or native source differs')
    return episodes


if __name__ == '__main__':
    main()
