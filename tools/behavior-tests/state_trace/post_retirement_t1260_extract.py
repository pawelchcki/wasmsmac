"""Normalize the owner-typed original Crossfire T1250–T1260 continuation."""

import argparse
from collections import Counter
import json
from hashlib import sha256
from pathlib import Path

from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, SHA256, world_hash
from state_trace.original_campaign_verify import require
from state_trace.post_retirement_t510_extract import row
from state_trace.post_retirement_t1250_extract import normalized_world, oak_queue
from state_trace.post_retirement_t1210_extract import (
    DIPLOMACY, VIEWS, checked_click_inside, checked_ref, controls, pinned_json, position,
)

TYPED_SHA = 'c5c4e1822f3483c9da9c679cfda8a200df0155d461d82d2defafa5d0ae0bf06b'
TYPED_BYTES = 4084880
PRIOR_SHA = '56f8d9f0775f6b43391cd23dd039e55ee2a57ea8ea40aa27077bfa39fe421201'
ARCHIVES = Path(__file__).with_name('recovered-campaign-observations')
PRIOR_SAVE = '746300de3ed76e12358e6403cbb7c37d77eaa5e5f6f82dcbe4ede1ca4ded75ff'
SAVE_SHA = '4e5028d925b0fcb30a9ee40d6298b33aacb8bf9bb6b4d287d67d263ac2f1d5d7'
SAVE_RECEIPT_SHA = '7f568494592aeec725aa571a3a42aa014b12a28b10abd013b824ff9ea4be9ece'
FINAL_SHA = '9928c84956280b8ce91ff216b955f514dc04ac709fc1a06b493d46f2f96cc0f5'
EPOCH = 'recovery'
YEARS = tuple(range(3351, 3362))
OK = [182, 422, 840, 442]
ORDINARY = {'click': {'point', 'native_year', 'actual_frame'}, 'turn-complete': {'point', 'year'},
            'settled': {'year', 'completed'}, 'decision-required': set(), 'key': {'native_year', 'key'}}
PROOF = {'bio_engineering_selection_action': 453,
 'confirmed_original_action': 457,
 'exact_prior_seal': '3f583e60fcc54ae30115a526ad61ebe69f5cf789ad6aca36acefcd2e88499398',
 'field_modulation_award_year': 3361,
 'last_native_turn': 1261,
 'last_year': 3361,
 'ordinary_turns': 10,
 'prior_files_unchanged': 131,
 'same_recovery_runtime_epoch': True,
 'save_sha256': '4e5028d925b0fcb30a9ee40d6298b33aacb8bf9bb6b4d287d67d263ac2f1d5d7',
 'sealed_sources': 634,
 'strict_settled_worlds': 11,
 'strict_world_sha256': '9928c84956280b8ce91ff216b955f514dc04ac709fc1a06b493d46f2f96cc0f5'}
SOURCE = {'archive_sha': 'e4e8f440ca69e3c8d1ac49e721c85fb91d8c38a9e32d48b28c532dbe06b3e6cc',
 'manifest_sha': 'f16d708fc10397cdc8c44e6ccd1c63d71a91969aab915191e0d088e6adecb6fd',
 'timeline_sha': '918d0a9c3d118c6d3ac62d4d7da1d3518964bb93f200c020c8febd954440540d'}


def checked_journal(entries):
    require([e['index'] for e in entries] == list(range(375, 458))
            and Counter(e['action'] for e in entries) ==
                {'click': 36, 'decision-required': 26, 'turn-complete': 10, 'settled': 10, 'key': 1},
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
                [(455, 'ctrl+s', 3361)],
            'Original ordinary or save-dialog chronology differs')
    return [entry | {'epoch': EPOCH} for entry in entries]


def digest_fields(record, fields):
    require(all(SHA256.fullmatch(record[k]) for k in fields), 'Invalid original source digest')


def frame_match(actions, pin, point, year, expected):
    digest_fields(pin, ('sha256',))
    action = actions.get(expected)
    if action is None or action.get('actual_frame', {}).get('sha256') != pin['sha256']:
        return None
    require(action['action'] == 'click' and action['native_year'] == year and action['point'] == point,
            'Original matching frame has inconsistent click metadata')
    return {'epoch': EPOCH, 'index': action['index'], 'before_frame': action['actual_frame']}


def project(typed, prior):
    require((typed['version'], typed['epoch'], typed['source_verification'], typed['sources']) ==
            (1, EPOCH, PROOF, SOURCE), 'Typed original continuation provenance differs')
    journal = checked_journal(typed['actual_journal'])
    require(checked_ref(typed['journal_source'])['sha256'] ==
            '8f9ad73a4ac542486ccf4cbd5f3281b08803058fdd900e9992383fbb5d4d3205',
            'Original continuation journal source differs')
    anchor = prior['route'][-1]
    require(anchor['id'] == 'recovery:MY3351' and prior['audit']['save_game']['settled_stage'] == anchor['id']
            and prior['audit']['save_game']['sha256'] == PRIOR_SAVE
            and prior['audit']['save_game']['actual_original_confirm_action_index'] == 374
            and prior['original_journal'][-1]['index'] == 374
            and typed['previous_anchor']['archive']['sha256'] == prior['audit']['source']['archive_sha']
            and typed['previous_anchor']['manifest']['sha256'] == prior['audit']['source']['manifest_sha']
            and typed['previous_anchor']['timeline']['sha256'] == prior['audit']['source']['timeline_sha']
            and typed['previous_anchor']['exact_save'] == {'bytes': 333600, 'sha256': PRIOR_SAVE}
            and typed['previous_anchor']['exact_save_receipt'] == prior['audit']['save_game']['receipt'],
            'Original frozen T1250 save seam differs')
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
                    'Original overlapped MY3351 world, frame or epoch differs')
        else:
            changes = {str(n['id']): {'acquired': sorted(set(n['owned_tech_ids']) - set(o['owned_tech_ids'])),
                                       'target_before': o['research_target'], 'target_after': n['research_target']}
                       for o, n in zip(previous, players, strict=True)}
            require(w['research_changes'] == changes and [(k, e['acquired']) for k, e in changes.items() if e['acquired']] == ([('1', [79])] if year == 3361 else []),
                    'Original observed research transition differs')
        previous = players
    require(route[-1]['source']['checkpoint_sha256'] == FINAL_SHA, 'Original last strict settlement digest differs')
    notices = project_measurements(typed['market_notice_measurements'], typed['riot_notice_measurements'], journal)
    market = project_market(typed['settled_market_native'], route, worlds)
    events = project_special(typed['special_events'], journal, route, worlds, notices, market)
    early = events[0]['measurement']['earlier_native_trace']
    frozen_rollover = prior['audit']['oak_rollover']['measurement']
    require([(r['original_world']['sha256'], r['original_frame']['sha256'], r['observed_queue'])
             for r in early['stages']] ==
            [(r['sha256'], r['frame_sha256'], r['observed_city']) for r in frozen_rollover['actual_stages']]
            and early['last_original_ack'] == frozen_rollover['last_original_input']
            and early['native_settlement'] == frozen_rollover['subsequent_settlement'],
            'Original prior Oak episode differs from frozen T1250')
    scheduled = project_save(typed['save'], journal)
    doc = {'version': 1, 'mode': 'original campaign with authenticated restart',
           'coordinates': VIEWS, 'provenance': CAMPAIGN_PROVENANCE | {'typed_sha256': TYPED_SHA, 'prior_archive_sha256': PRIOR_SHA},
           'route': route, 'worlds': worlds, 'original_journal': journal,
           'original_inputs': [a for a in journal if a['action'] in ('click', 'turn-complete', 'key')],
           'audit': {'seam': {'stage': anchor['id'], 'prior_save_action': {'epoch': EPOCH, 'index': 374},
                             'prior_original_extraction': typed['previous_anchor']},
                     'source': SOURCE, 'journal_source': typed['journal_source'], 'source_verification': PROOF,
                     'ui_measurements': notices, 'settled_market': market, 'episodes': events, 'save_game': scheduled}}
    validate(doc)
    return doc


def project_measurements(markets, riots, journal):
    actions = {a['index']: a for a in journal}
    result = []
    for year, market, riot in zip(YEARS[1:], markets, riots, strict=True):
        m, r = market['measurement'], riot['measurement']
        mid, rid = m['original_pending_action'], r['original_pending_action']
        require(m['native_pending'] == r['native_pending'] == year - 2100 and mid < rid
                and all(actions[idx]['action'] == 'decision-required' for idx in (mid, rid))
                and m['measured_ok_bounds'] == OK and m['next_original_point'] == [511, 432]
                and r['controls'] == [[511, 452], [675, 482]]
                and r['exact_paint_region'] == [175, 255, 843, 497], 'Original notice scope differs')
        for receipt, keys in ((market, ('measured_paint', 'exact_calibration', 'world')),
                              (riot, ('before', 'before_world', 'selected_paint', 'selected_world',
                                      'focus_calibration', 'expected_offer_calibration'))):
            checked_ref(receipt['source'])
            for k in keys:
                digest_fields(receipt['measurement'][k], ('sha256',))
        glyph = m['painted_deadline']
        paint = [row('deadline', glyph['text'], glyph['bounds']), row('ok', 'OK', OK)]
        region = row('dialog-region', 'Measured Civil Disorder region', r['exact_paint_region'])
        result.extend([
            market | {'id': f'{EPOCH}:MY{year}:market', 'epoch': EPOCH, 'year': year, 'paint': paint,
                      'input': frame_match(actions, m['measured_paint'], [511, 432], year - (year == 3358), mid + 1)},
            riot | {'id': f'{EPOCH}:MY{year}:civil-disorder', 'epoch': EPOCH, 'year': year, 'phases': [
                {'id': 'offer', 'paint': [region], 'input': frame_match(actions, r['before'], [511, 452], year, rid + 1)},
                {'id': 'proceed-focused', 'paint': [region],
                 'input': frame_match(actions, r['selected_paint'], [675, 482], year, rid + 2)},
            ]},
        ])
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
            (1261, 3361, 1260, 333600, 457, 131)
            and save['sha256'] == SAVE_SHA and save['original_rendered_exact_filename'] == 'TRACE1260.SAV'
            and save['all_preexisting_native_saves_byte_exact'] is True
            and save['recovery_and_primary_baseline_members_unchanged'] is True
            and save['actual_destination_scope'] == 'former-original-runtime-save-directory'
            and checked_ref(save['receipt'])['sha256'] == SAVE_RECEIPT_SHA
            and checked_ref(save['original_transport'])['sha256'] == 'c1e43237cda1057209e4a328033b5452e5a396bbcc51e751b0d1e3ced78d55c1'
            and (action['epoch'], action['index'], action['point']) == (EPOCH, 457, [437, 512])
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
                  row('filename-glyphs', 'TRACE1260.SAV', save['original_filename_glyphs'])])
    return save | {'epoch': EPOCH, 'settled_stage': 'recovery:MY3361', 'paint': paint}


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
    raw = [{k: e[k] for k in ('source', 'measurement')} for e in measurements]
    require(project_measurements(raw[::2], raw[1::2], journal) == measurements, 'Original measurement links differ')
    market = audit['settled_market']
    reconstructed = {str(e['measurement']['year']): {k: e[k] for k in ('source', 'measurement')} for e in market}
    # Revalidate witnesses without changing the caller's archive.
    route_copy = [s.copy() for s in route]
    require(project_market(reconstructed, route_copy, worlds) == market and route_copy == route,
            'Original Market witness differs')
    episodes = audit['episodes']
    raw_events = {e['source_id']: {k: e[k] for k in ('source', 'measurement')} for e in episodes}
    require(project_special(raw_events, journal, route, worlds, measurements, market) == episodes, 'Original special event provenance differs')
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
    parser.add_argument('--prior-archive', type=Path, default=ARCHIVES / 'citizen-gaian-my3351.json')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = serialize(args.typed, args.prior_archive)
    with args.out.open('xb') as stream:
        stream.write(result)
    stored = args.out.read_bytes()
    require(stored == result, 'Stored normalized output differs')
    validate(json.loads(stored))
    print(sha256(stored).hexdigest())


EVENT_IDS = (
    'campaign-my3355-recovered-dual-oak-two-mineral-rollovers',
    'campaign-my3358-recovered-two-original-pending-reserve-quarter-matches',
    'campaign-my3361-recovered-field-modulation-award.elements',
    'campaign-my3361-recovered-field-modulation-award.native-and-unlock',
    'campaign-my3361-recovered-bio-engineering-chosen.receipt',
)
STOCKS = (9, 11, 13, 15, 1, 3, 5, 7, 9, 11, 13)


def project_special(raw, journal, route, worlds, notices, market):
    require(set(raw) == set(EVENT_IDS), 'Original special event inventory differs')
    episodes = [{'source_id': name, 'epoch': EPOCH, **raw[name]} for name in EVENT_IDS]
    for event in episodes:
        checked_ref(event['source'])
    oak, reserve, panel, award, choice = [e['measurement'] for e in episodes]
    stages = {s['year']: s for s in route}
    actions = {a['index']: a for a in journal}

    def world(year):
        return worlds[stages[year]['world']]

    for year, stock in zip(YEARS, STOCKS, strict=True):
        native = world(year)
        q = oak_queue(native)
        require((q['project'], q['minerals']) == (74, stock)
                and all((a['owner'], a['prototype_id']) != (1, 74) for a in native['native']['units']),
                'Original strict queue or design census differs')
    early, late = oak['earlier_native_trace'], oak['later_native_trace']
    require((early['year'], late['year']) == (3347, 3355), 'Original two Oak observation years differ')
    market_notice, riot = [e['measurement'] for e in notices if e['year'] == 3355]

    def settled_refs(year):
        source = stages[year]['source']
        return ({'name': f'my{year}.private.json', 'sha256': source['checkpoint_sha256']},
                {'name': f'my{year}-map.png', 'sha256': source['frame_sha256']})

    refs = [settled_refs(3354), (market_notice['world'], market_notice['measured_paint']),
            (riot['before_world'], riot['before']), (riot['selected_world'], riot['selected_paint']), settled_refs(3355)]
    for phase, (world_ref, frame), clock, modal, stock in zip(
            late['stages'], refs, (1254, 1254, 1255, 1255, 1255), (0, 1, 1, 1, 0), (15, 15, 15, 15, 1), strict=True):
        require((phase['original_world'], phase['original_frame'], phase['native_turn'], phase['modal']) ==
                (world_ref, frame, clock, modal)
                and phase['observed_queue'] == {'base_slot': 36, 'owner': 1, 'tile': [4, 38], 'project': 74,
                                                'waiting': [], 'minerals': stock}
                and phase['owner_counts'] == {'1': 13, '2': 2035}
                and phase['observed_gaian_slot74_actors'] == 0, 'Original Oak rollover phase differs')
    click = late['last_original_ack']
    require(all(click[k] == actions[401][k] for k in ('index', 'action', 'point', 'native_year'))
            and late['native_settlement'] == {k: v for k, v in actions[402].items() if k != 'epoch'}
            and actions[401]['actual_frame']['sha256'] == late['stages'][3]['original_frame']['sha256'],
            'Original Oak acknowledgment or strict settlement differs')
    episodes[0]['input'] = frame_match(actions, late['stages'][3]['original_frame'], [675, 482], 3355, 401)

    earlier, bracket = reserve['observed_brackets']
    require(reserve['same_original_epoch'] is True and reserve['owner'] == 2
            and earlier['actual_notice_year'] == 3341
            and (bracket['actual_notice_year'], bracket['native_turns'], bracket['reserves'], bracket['market_fields']) ==
                (3358, [1257, 1257, 1258], [77143, 81378, 20344],
                 [{'deadline_turn': 1276, 'stake': 1701}, {'deadline_turn': 1277, 'stake': 1701},
                  {'deadline_turn': 1277, 'stake': 1701}]), 'Original reserve bracket differs')
    settled_markets = {s['measurement']['year']: s for s in market}
    for ref, year, value, market_fields, clock in zip(
            (bracket['sources'][0], bracket['sources'][2]), (3357, 3358), (77143, 20344),
            (bracket['market_fields'][0], bracket['market_fields'][2]), (1257, 1258), strict=True):
        entry = settled_markets[year]
        measurement = entry['measurement']
        require(ref == {'name': f'my{year}.market-campaign.private.json', 'sha256': entry['source']['sha256']}
                and measurement['native_turn'] == clock
                and measurement['faction_energy']['player:2'] == value
                and measurement['faction_market_native_fields']['player:2'] == market_fields,
                'Original external reserve bracket settlement differs')
    notice = next(e for e in notices if e['year'] == 3358 and e['id'].endswith(':market'))
    require(bracket['sources'][1]['sha256'] == notice['source']['sha256']
            and bracket['painted_deadline'] == notice['measurement']['painted_deadline']
            and all(bracket['actual_notice_ack'][k] == actions[425][k]
                    for k in ('index', 'action', 'point', 'native_year')), 'Original pending Market source differs')
    if notice['input'] is not None:
        episodes[1]['input'] = notice['input']

    previous = world(3360)['native']['players'][0]
    settled = world(3361)['native']['players'][0]
    require((award['actual_year'], award['native_turn'], award['native_awarded_id'], award['gaian_labs_before'],
             award['original_labs_at_award'], award['actual_technology_target_after_award']) ==
            (3361, 1261, 79, 297, 308, -1)
            and previous['research_target'] == 79 and previous['research_accumulated'] == 297
            and 79 not in previous['owned_tech_ids'] and 79 in settled['owned_tech_ids']
            and award['previous_world_sha256'] == stages[3360]['source']['checkpoint_sha256']
            and award['actual_announcement_sha256'] == panel['frame_sha256']
            and award['measured_controls_sha256'] == episodes[2]['source']['sha256']
            and award['unresolved_armor_digits_read_using_raw_frame_only'] is True
            and panel['size'] == VIEWS['viewport_size'] and panel['space'] == VIEWS['paint']
            and panel['title']['painted_label'] == 'FIELD MODULATION'
            and panel['ok']['control_bounds'] == [252, 649, 772, 669]
            and award['next_original_ok_point'] == [512, 658], 'Original Field Modulation award differs')
    episodes[2]['paint'] = [row(k, panel[k]['painted_label'], panel[k]['bounds']) for k in ('headline', 'title', 'ok')]
    episodes[2]['paint'].append(row('ok-control', 'OK', panel['ok']['control_bounds']))
    episodes[2]['paint'] += [row(f'unlock-{i}', p['text'], p['bounds'])
                            for i, p in enumerate(award['original_actual_glyphs'])]
    episodes[2]['input'] = frame_match(actions, {'sha256': panel['frame_sha256']}, [512, 658], 3361, 451)
    raw_choice = choice['actual_original_action']
    actual = actions[453]
    require(all(raw_choice[k] == actual[k] for k in ('index', 'action', 'point', 'native_year'))
            and actual['point'] == [510, 200]
            and (choice['native_turn'], choice['original_native_target_before'], choice['original_native_target_after'],
                 choice['actual_labs_after_choice'], choice['original_painted_target']) == (1261, -1, 50, 0, 'BIO-ENGINEERING')
            and choice['actual_original_chooser_sha256'] == award['award_world_sha256']
            and choice['unchanged_all_six_other_faction_rows'] is True
            and choice['unchanged_world_actor_locations_and_queue_registry'] is True
            and (settled['research_target'], settled['research_accumulated']) == (50, 0)
            and 50 not in settled['owned_tech_ids'], 'Original observed Bio-Engineering choice differs')
    episodes[4]['input'] = {'epoch': EPOCH, 'index': 453, 'before_frame': actual['actual_frame']}
    hive = settled_markets[3361]['measurement']
    require(hive['faction_energy']['player:2'] == 25683
            and hive['faction_market_native_fields']['player:2'] == {'stake': 1701, 'deadline_turn': 1280},
            'Original terminal Hive Market readback differs')
    return episodes


if __name__ == '__main__':
    main()
