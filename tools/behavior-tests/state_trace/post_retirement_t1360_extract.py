"""Normalize the owner-typed original Crossfire T1350–T1360 continuation."""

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

TYPED_SHA = 'e447492490a501bb0d6caaa84503a32be1aa6a950af602a31e14bc683b8b9775'
TYPED_BYTES = 4075740
PRIOR_SHA = '80e0f7a9d0b2772dc62f61b8485c0256a270af7a438f7ba3d0a9ce8a251130b8'
ARCHIVES = Path(__file__).with_name('recovered-campaign-observations')
PRIOR_SAVE = 'e14daa1e2b6e4ae04704f3a3e52ff02da585d2264ddbf5c72c1dd1fac837f614'
SAVE_SHA = '203ac20eb9f91a4b4dab5df8500d7540145e8a1defe6728fd96f1ac1128f4e4b'
SAVE_RECEIPT_SHA = '3aa85fcfd9040857555c320ba7548c57e889d18c8847ce9b9285f4cad17113f4'
FINAL_SHA = '5732062f1b2fb5bc02f581bd2fbcb8fe4399c69847c510f92468987162a73444'
EPOCH = 'recovery'
YEARS = tuple(range(3451, 3462))
OK = [182, 422, 840, 442]
ORDINARY = {'click': {'point', 'native_year', 'actual_frame'}, 'turn-complete': {'point', 'year'},
            'settled': {'year', 'completed'}, 'decision-required': set(), 'key': {'native_year', 'key'}}
PROOF = {'exact_prior_seal': '2d2e08772190a1c0d26bb7c899ebb2777cb072da22df644fa9f3ec9aebc81b36',
 'same_recovery_runtime_epoch': True,
 'sealed_sources': 1165,
 'strict_settled_worlds': 11,
 'ordinary_turns': 10,
 'last_year': 3461,
 'last_native_turn': 1361,
 'prior_files_unchanged': 141,
 'confirmed_original_action': 1285,
 'save_sha256': '203ac20eb9f91a4b4dab5df8500d7540145e8a1defe6728fd96f1ac1128f4e4b',
 'strict_world_sha256': '5732062f1b2fb5bc02f581bd2fbcb8fe4399c69847c510f92468987162a73444',
 'recovered_cadence_saves': 16,
 'recovered_ordinary_turns': 154}
SOURCE = {'archive_sha': 'f81e9d5e7a308796ea2db1a22ed22cc0a8a7adac4650c1187894f0a2b3901eb2',
 'manifest_sha': '55afbbcf93eed416a57fe5fef318d74a3bae6b8f279daecaa14a0cf5b22b4bbf',
 'timeline_sha': 'f6ac86b43746041ccb9d213d40b5af51e48c46da376023ab42f0e0dc92442593'}


def checked_journal(entries):
    require([e['index'] for e in entries] == list(range(1209, 1286))
            and Counter(e['action'] for e in entries) ==
                {'click': 33, 'decision-required': 23, 'turn-complete': 10, 'settled': 10, 'key': 1},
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
                [(1283, 'ctrl+s', 3461)],
            'Original ordinary or save-dialog chronology differs')
    return [entry | {'epoch': EPOCH} for entry in entries]


def project(typed, prior):
    require((typed['version'], typed['epoch'], typed['source_verification'], typed['sources']) ==
            (1, EPOCH, PROOF, SOURCE), 'Typed original continuation provenance differs')
    journal = checked_journal(typed['actual_journal'])
    require(checked_ref(typed['journal_source'])['sha256'] ==
            '90f8f7bbb77ddae73ec1cbbd44dc7fa514c93e0fa54a3fa61353bd810edf4003',
            'Original continuation journal source differs')
    anchor = prior['route'][-1]
    require(anchor['id'] == 'recovery:MY3451' and prior['audit']['save_game']['settled_stage'] == anchor['id']
            and prior['audit']['save_game']['sha256'] == PRIOR_SAVE
            and prior['audit']['save_game']['actual_original_confirm_action_index'] == 1208
            and prior['original_journal'][-1]['index'] == 1208
            and typed['previous_anchor']['archive']['sha256'] == prior['audit']['source']['archive_sha']
            and typed['previous_anchor']['manifest']['sha256'] == prior['audit']['source']['manifest_sha']
            and typed['previous_anchor']['timeline']['sha256'] == prior['audit']['source']['timeline_sha']
            and typed['previous_anchor']['exact_save'] == {'bytes': 333600, 'sha256': PRIOR_SAVE}
            and typed['previous_anchor']['exact_save_receipt'] == prior['audit']['save_game']['receipt'],
            'Original frozen T1350 save seam differs')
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
                    'Original overlapped MY3451 world, frame or epoch differs')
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
    episodes = project_events(typed['special_events'], journal, route, worlds)
    oak_clearance = project_clearance(route, worlds)
    scheduled = project_save(typed['save'], journal)
    doc = {'version': 1, 'mode': 'original campaign with authenticated restart',
           'coordinates': VIEWS, 'provenance': CAMPAIGN_PROVENANCE | {'typed_sha256': TYPED_SHA, 'prior_archive_sha256': PRIOR_SHA},
           'route': route, 'worlds': worlds, 'original_journal': journal,
           'original_inputs': [a for a in journal if a['action'] in ('click', 'turn-complete', 'key')],
           'audit': {'seam': {'stage': anchor['id'], 'prior_save_action': {'epoch': EPOCH, 'index': 1208},
                             'prior_original_extraction': typed['previous_anchor']},
                     'source': SOURCE, 'journal_source': typed['journal_source'], 'source_verification': PROOF,
                     'ui_measurements': notices, 'settled_market': market, 'episodes': episodes, 'oak_stock_clearance': oak_clearance, 'save_game': scheduled}}
    validate(doc)
    return doc


def project_measurements(markets, riots, journal):
    actions = {a['index']: a for a in journal}
    result = []
    riot_years = YEARS[1:]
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
                                'input': frame_match(actions, m['measured_paint'], [511, 432], year - (year == 3453), mid + 1)})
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
            (1361, 3461, 1360, 333600, 1285, 141)
            and save['sha256'] == SAVE_SHA and save['original_rendered_exact_filename'] == 'TRACE1360.SAV'
            and save['all_preexisting_native_saves_byte_exact'] is True
            and save['recovery_and_primary_baseline_members_unchanged'] is True
            and save['actual_destination_scope'] == 'former-original-runtime-save-directory'
            and checked_ref(save['receipt'])['sha256'] == SAVE_RECEIPT_SHA
            and checked_ref(save['original_transport'])['sha256'] == 'c1e43237cda1057209e4a328033b5452e5a396bbcc51e751b0d1e3ced78d55c1'
            and (action['epoch'], action['index'], action['point']) == (EPOCH, 1285, [437, 512])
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
                  row('filename-glyphs', 'TRACE1360.SAV', save['original_filename_glyphs'])])
    return save | {'epoch': EPOCH, 'settled_stage': 'recovery:MY3461', 'paint': paint}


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
    require(project_events(raw_events, journal, route, worlds) == episodes,
            'Original special event projection differs')
    require(project_clearance(route, worlds) == audit['oak_stock_clearance'],
            'Original Oak stock clearance projection differs')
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
    parser.add_argument('--prior-archive', type=Path, default=ARCHIVES / 'citizen-gaian-my3451.json')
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
    for offset, (stage, stock) in enumerate(zip(route, (12, 14, 0, 2, 4, 6, 8, 10, 12, 14, 0), strict=True)):
        world = worlds[stage['world']]
        gaia = world['native']['players'][0]
        queue = oak_queue(world)
        science = (33, 160 + 11 * offset)
        require((queue['project'], queue['minerals'], gaia['research_target'], gaia['research_accumulated'])
                == (74, stock, *science), 'Original settled Oak or Gaian science differs')
    hive = markets[-1]['measurement']
    require(hive['faction_energy']['player:1'] == 0
            and hive['faction_market_native_fields']['player:1'] == {'stake': 0, 'deadline_turn': 0}
            and hive['faction_energy']['player:2'] == 178779
            and hive['faction_market_native_fields']['player:2'] == {'stake': 1701, 'deadline_turn': 1380},
            'Original terminal Hive Market readback differs')


SPECIAL_PINS = {'campaign-my3452-recovered-orbital-build-1210.measured-control': 'cd06306523e1cf4cde0c43482cc5b2db774a5cc806f1e273ee8f691859d4ee92',
 'campaign-my3453-recovered-orbital-build-1219.measured-control': '4740fba12ab51e6e14285cd975dc872eb1c283ee1b421d51e0c947954d819d05'}


def project_events(raw, journal, route, worlds):
    require(raw.keys() == SPECIAL_PINS.keys(), 'Original orbital notice inventory differs')
    actions = {a['index']: a for a in journal}
    stages = {s['year']: s for s in route}
    episodes = []
    for (name, pin), year, index, project in zip(SPECIAL_PINS.items(), (3452, 3453), (1211, 1220),
                                                 (-66, -67), strict=True):
        event = raw[name]
        checked_ref(event['source'])
        canonical = json.dumps(event, sort_keys=True, separators=(',', ':')).encode()
        require(sha256(canonical).hexdigest() == pin, 'Original typed orbital evidence differs')
        m = event['measurement']
        prior = stages[year - 1]
        q = m['pending_queue']
        require(m['year'] == year and m['actual_original_native_turn'] == prior['native']['turn']
                and m['previous_sha256'] == prior['source']['checkpoint_sha256']
                and m['prior_queue'] == worlds[prior['world']]['queues'][8]
                and (q['owner'], q['base_slot'], q['tile'], q['project']) == (2, 8, [1, 53], project)
                and m['project'] == project, 'Original Morgan Collections queue or phase differs')
        action = actions[index]
        require(actions[index - 1]['action'] == 'decision-required'
                and (action['native_year'], action['point']) == (year - 1, m['next_measured_point']),
                'Original orbital acknowledgment differs')
        checked_click_inside(action['point'], m['original_ok_bounds'])
        paint = [row(key, m[key]['text'], m[key]['bounds']) for key in ('original_title', 'original_notice')]
        paint.append(row('ok', 'OK', m['original_ok_bounds']))
        episodes.append(event | {'source_id': name, 'epoch': EPOCH, 'year': year,
                                 'paint': paint, 'acknowledgment': action,
                                 'input': frame_match(actions, {'sha256': m['original_frame_sha256']},
                                                      action['point'], year - 1, index)})
    return episodes


def project_clearance(route, worlds):
    """Report only the observed queue and roster at neighboring strict maps."""
    samples = []
    for stage in route:
        world = worlds[stage['world']]
        actors = [a for a in world['native']['units'] if (a['owner'], a['prototype_id']) == (1, 74)]
        require(not actors, 'Original settled Gaian design-74 census differs')
        samples.append({'stage': stage['id'], 'year': stage['year'], 'native_turn': stage['native']['turn'],
                        'source': stage['source_receipt'], 'queue': oak_queue(world),
                        'observed_gaian_design74_actor_count': len(actors)})
    boundaries = [{'before': before, 'after': after}
                  for before, after in zip(samples, samples[1:])
                  if (before['queue']['minerals'], after['queue']['minerals']) == (14, 0)]
    require([b['after']['year'] for b in boundaries] == [3453, 3461],
            'Original Oak stock clearance boundaries differ')
    return {'scope': 'strict settlements in the T1350–T1360 tranche', 'boundaries': boundaries}


if __name__ == '__main__':
    main()
