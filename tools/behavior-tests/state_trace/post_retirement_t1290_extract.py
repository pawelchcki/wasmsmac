"""Normalize the owner-typed original Crossfire T1280–T1290 continuation."""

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

TYPED_SHA = '327d439e2d46f7ac7fe492bd7719b2ba890c57d8b58566f1708fb40ec4f7984e'
TYPED_BYTES = 4084015
PRIOR_SHA = 'c02bb7c9e867796277204848adb6eff7e7d9513dd00b190dcce04f62f5d36170'
ARCHIVES = Path(__file__).with_name('recovered-campaign-observations')
PRIOR_SAVE = 'fab715af82198d2da4ddf7610e9e024b2c6ff0fba83298958ad40c563fa3cce1'
SAVE_SHA = '8f18de1ccceab9854c585e9a51ee8dc6eb1ceba341778796d5c25489c44b0968'
SAVE_RECEIPT_SHA = 'eda284d143e8ed0614ecb1fca2fb4ae6ba53379fbb9048c2e335f62b0079d3c4'
FINAL_SHA = '8a091a6179304b70e1acee7947d3d273c23d73e20386cf62ddcedc5485113733'
EPOCH = 'recovery'
YEARS = tuple(range(3381, 3392))
OK = [182, 422, 840, 442]
ORDINARY = {'click': {'point', 'native_year', 'actual_frame'}, 'turn-complete': {'point', 'year'},
            'settled': {'year', 'completed'}, 'decision-required': set(), 'key': {'native_year', 'key'}}
PROOF = {'exact_prior_seal': 'bcded88930c1edbe9fbee4be4b6c68768e867ffa48e856781aa421833de8378b',
 'same_recovery_runtime_epoch': True,
 'sealed_sources': 807,
 'strict_settled_worlds': 11,
 'ordinary_turns': 10,
 'last_year': 3391,
 'last_native_turn': 1291,
 'prior_files_unchanged': 134,
 'confirmed_original_action': 704,
 'save_sha256': '8f18de1ccceab9854c585e9a51ee8dc6eb1ceba341778796d5c25489c44b0968',
 'strict_world_sha256': '8a091a6179304b70e1acee7947d3d273c23d73e20386cf62ddcedc5485113733',
 'sunspot_original_ack': 654,
 'bio_engineering_acquired': True,
 'observed_chooser_action': 691,
 'observed_hive_new_project_id': 84,
 'observed_hive_project_installed': False,
 'recovered_cadence_saves': 9,
 'recovered_ordinary_turns': 84}
SOURCE = {'archive_sha': 'cb2dd05891ec890558e00697776e8d869b81b2095e75daa96d5d76fbc3bd19f0',
 'manifest_sha': 'd521beada50353a0dd6669e31deed45de27d84f824f2f31e5fa68e508b799a87',
 'timeline_sha': '2f470ec1d0b3a68b2b24cc4cdb9d4b488da059f1654eb8de570905a919fec802'}


def checked_journal(entries):
    require([e['index'] for e in entries] == list(range(620, 705))
            and Counter(e['action'] for e in entries) ==
                {'click': 37, 'decision-required': 27, 'turn-complete': 10, 'settled': 10, 'key': 1},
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
                [(702, 'ctrl+s', 3391)],
            'Original ordinary or save-dialog chronology differs')
    return [entry | {'epoch': EPOCH} for entry in entries]


def project(typed, prior):
    require((typed['version'], typed['epoch'], typed['source_verification'], typed['sources']) ==
            (1, EPOCH, PROOF, SOURCE), 'Typed original continuation provenance differs')
    journal = checked_journal(typed['actual_journal'])
    require(checked_ref(typed['journal_source'])['sha256'] ==
            '34e3e0473081ddd61c56fa6bf04376a330bf0ad4a369859c74396f6803f0b956',
            'Original continuation journal source differs')
    anchor = prior['route'][-1]
    require(anchor['id'] == 'recovery:MY3381' and prior['audit']['save_game']['settled_stage'] == anchor['id']
            and prior['audit']['save_game']['sha256'] == PRIOR_SAVE
            and prior['audit']['save_game']['actual_original_confirm_action_index'] == 619
            and prior['original_journal'][-1]['index'] == 619
            and typed['previous_anchor']['archive']['sha256'] == prior['audit']['source']['archive_sha']
            and typed['previous_anchor']['manifest']['sha256'] == prior['audit']['source']['manifest_sha']
            and typed['previous_anchor']['timeline']['sha256'] == prior['audit']['source']['timeline_sha']
            and typed['previous_anchor']['exact_save'] == {'bytes': 333600, 'sha256': PRIOR_SAVE}
            and typed['previous_anchor']['exact_save_receipt'] == prior['audit']['save_game']['receipt'],
            'Original frozen T1280 save seam differs')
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
                    'Original overlapped MY3381 world, frame or epoch differs')
        else:
            changes = {str(n['id']): {'acquired': sorted(set(n['owned_tech_ids']) - set(o['owned_tech_ids'])),
                                       'target_before': o['research_target'], 'target_after': n['research_target']}
                       for o, n in zip(previous, players, strict=True)}
            require(w['research_changes'] == changes and [(k, e['acquired']) for k, e in changes.items() if e['acquired']] == ([('1', [50])] if year == 3390 else []),
                    'Original observed research transition differs')
        previous = players
    require(route[-1]['source']['checkpoint_sha256'] == FINAL_SHA, 'Original last strict settlement digest differs')
    notices = project_measurements(typed['market_notice_measurements'], typed['riot_notice_measurements'], journal)
    market = project_market(typed['settled_market_native'], route, worlds)
    require(route[0] == anchor, 'Original overlapped Market witness differs')
    prior_notice = next(e for e in prior['audit']['episodes']
                        if e['source_id'] == 'campaign-my3375-recovered-sunspot-disruption.measured-control')
    require(prior_notice['year'] == 3375
            and prior_notice['source']['sha256'] == DISRUPTION_RECEIPT,
            'Frozen original disruption receipt differs')
    episodes = project_events(typed['special_events'], journal, route, worlds)
    scheduled = project_save(typed['save'], journal)
    doc = {'version': 1, 'mode': 'original campaign with authenticated restart',
           'coordinates': VIEWS, 'provenance': CAMPAIGN_PROVENANCE | {'typed_sha256': TYPED_SHA, 'prior_archive_sha256': PRIOR_SHA},
           'route': route, 'worlds': worlds, 'original_journal': journal,
           'original_inputs': [a for a in journal if a['action'] in ('click', 'turn-complete', 'key')],
           'audit': {'seam': {'stage': anchor['id'], 'prior_save_action': {'epoch': EPOCH, 'index': 619},
                             'prior_original_extraction': typed['previous_anchor']},
                     'source': SOURCE, 'journal_source': typed['journal_source'], 'source_verification': PROOF,
                     'ui_measurements': notices, 'settled_market': market, 'episodes': episodes, 'save_game': scheduled}}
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
                                'input': frame_match(actions, m['measured_paint'], [511, 432], year - (year == 3382), mid + 1)})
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
            (1291, 3391, 1290, 333600, 704, 134)
            and save['sha256'] == SAVE_SHA and save['original_rendered_exact_filename'] == 'TRACE1290.SAV'
            and save['all_preexisting_native_saves_byte_exact'] is True
            and save['recovery_and_primary_baseline_members_unchanged'] is True
            and save['actual_destination_scope'] == 'former-original-runtime-save-directory'
            and checked_ref(save['receipt'])['sha256'] == SAVE_RECEIPT_SHA
            and checked_ref(save['original_transport'])['sha256'] == 'c1e43237cda1057209e4a328033b5452e5a396bbcc51e751b0d1e3ced78d55c1'
            and (action['epoch'], action['index'], action['point']) == (EPOCH, 704, [437, 512])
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
                  row('filename-glyphs', 'TRACE1290.SAV', save['original_filename_glyphs'])])
    return save | {'epoch': EPOCH, 'settled_stage': 'recovery:MY3391', 'paint': paint}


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
    parser.add_argument('--prior-archive', type=Path, default=ARCHIVES / 'citizen-gaian-my3381.json')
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
    for offset, (stage, stock) in enumerate(zip(route, (5, 7, 9, 11, 13, 15, 1, 3, 5, 7, 9), strict=True)):
        world = worlds[stage['world']]
        gaia = world['native']['players'][0]
        queue = oak_queue(world)
        science = (50, 220 + 11 * offset) if offset < 9 else (41, 11 * (offset - 9))
        require((queue['project'], queue['minerals'], gaia['research_target'], gaia['research_accumulated'])
                == (74, stock, *science), 'Original settled Oak or Gaian science differs')
    hive = markets[-1]['measurement']
    require(hive['faction_energy']['player:2'] == 96089
            and hive['faction_market_native_fields']['player:2'] == {'stake': 1701, 'deadline_turn': 1310},
            'Original terminal Hive Market readback differs')


SPECIAL_PINS = {'campaign-my3386-recovered-sunspot-restoration.measured-control': '3b627226ed1aa588d4662d5db1fa653f46d301e61bf08f4791ae3e28ff8b9799',
 'campaign-my3390-recovered-bio-engineering-award.elements': '1a0dc13d22933d3b3c7e671175cc87a17e26a1ef56a37835386f70759b56ecb6',
 'campaign-my3390-recovered-bio-engineering-award.native-and-unlock': '3691e356ca9edd0c205f2a13b4d725675afefc86b8cd8282212a190dce15e710',
 'campaign-my3390-recovered-post-bio-engineering-surface.actual-cards': '7e0444cf895a6157b4b3cbb500b59c825375fc4f2da3f13ae7e2180c733dda70',
 'campaign-my3390-recovered-post-bio-engineering-surface.actual-route': '86e41d1ac88cee340c5914f70f102b8a29da8c93f33950688a88d7bd30103829',
 'campaign-my3390-recovered-mind-machine-interface-chosen.receipt': '74df05eeecc802c88a8a5756cc30a2f3c5e4745d03fcf4d586f550aca9691ae9',
 'campaign-my3391-recovered-hive-longevity-vaccine-authorized.measured-control': 'df2554d71567ac7fd4234fad589de9c7e90b3b5e19ebf46c4fd1f0eae7b06d35',
 'campaign-my3391-recovered-hive-longevity-vaccine-authorized.native-secret-project': '80716c838e3ddc02fbeffc0636d767043a9bf0d5afab38a3cc7c85e3f767d503',
 'campaign-my3390-recovered-hercules-perihelion.measured-control': '0ddbfe5eac975c1a467d78b14c798543b4c86f22f5b88af61e3ac953989623ef'}
DISRUPTION_RECEIPT = '13e4765d3e720b902629505b371331455889fd57cb42d4cdd23eba55203454e8'


def project_events(raw, journal, route, worlds):
    require(raw.keys() == SPECIAL_PINS.keys(), 'Original special event inventory differs')
    episodes = []
    for name, pin in SPECIAL_PINS.items():
        event = raw[name]
        checked_ref(event['source'])
        canonical = json.dumps(event, sort_keys=True, separators=(',', ':')).encode()
        require(sha256(canonical).hexdigest() == pin, 'Original typed special event evidence differs')
        episodes.append(event | {'source_id': name, 'epoch': EPOCH})
    restoration, panel, award, cards, directed, chosen, authorization, project, hercules = episodes
    actions = {a['index']: a for a in journal}
    stages = {s['year']: s for s in route}

    def world(year):
        return worlds[stages[year]['world']]

    def notice(event, year, lines, bounds):
        event['year'] = year
        event['paint'] = [row(f'notice-line-{i}', glyph['text'], glyph['bounds'])
                          for i, glyph in enumerate(lines)] + [row('ok', 'OK', bounds)]

    restored = restoration['measurement']
    require(restored['paired_original_disruption_receipt_sha256'] == DISRUPTION_RECEIPT
            and restored['actual_notice_year'] - restored['same_original_disruption_notice_year']
            == restored['elapsed_between_actual_notice_years'] == 11
            and (actions[654]['native_year'], actions[654]['point']) == (3386, restored['next_actual_ok_point']),
            'Original disruption/restoration chronology differs')
    notice(restoration, 3386, restored['observed_notice_glyphs'], restored['original_ok_bounds'])
    restoration['acknowledgment'] = actions[654]
    restoration['input'] = frame_match(actions, {'sha256': restored['original_pending_frame_sha256']},
                                       restored['next_actual_ok_point'], 3386, 654)

    pm, am, cm, dm, rm = (e['measurement'] for e in (panel, award, cards, directed, chosen))
    for event in (panel, award, cards, directed, chosen):
        event['year'] = 3390
    before, after = [world(y)['native']['players'][0] for y in (3389, 3390)]
    require(am['previous_world_sha256'] == stages[3389]['source']['checkpoint_sha256']
            and (before['research_target'], before['research_accumulated']) == (50, am['gaian_labs_before'])
            and 50 not in before['owned_tech_ids'] and 50 in after['owned_tech_ids']
            and (after['research_target'], after['research_accumulated']) ==
                (rm['original_native_target_after'], rm['actual_labs_after_choice'])
            and am['actual_technology_target_after_award'] == rm['original_native_target_before'] == -1
            and am['actual_announcement_sha256'] == pm['frame_sha256']
            and am['measured_controls_sha256'] == panel['source']['sha256']
            and cm['checkpoint_sha256'] == dm['source_chooser_world_sha256'] ==
                rm['actual_original_chooser_sha256'] == am['award_world_sha256']
            and cm['frame_sha256'] == dm['source_frame_sha256']
            and dm['source_visible_options_sha256'] == cards['source']['sha256']
            and rm['original_route_sha256'] == directed['source']['sha256'],
            'Original award, chooser or selected research source differs')
    panel['paint'] = [row(k, pm[k]['painted_label'], pm[k]['bounds']) for k in ('headline', 'title', 'ok')]
    panel['paint'].append(row('ok-control', 'OK', pm['ok']['control_bounds']))
    panel['paint'].extend(row(f'unlock-{i}', glyph['text'], glyph['bounds'])
                          for i, glyph in enumerate(am['original_actual_glyphs']))
    checked_click_inside(am['next_original_ok_point'], pm['ok']['control_bounds'])
    panel['input'] = frame_match(actions, {'sha256': pm['frame_sha256']}, am['next_original_ok_point'], 3390, 689)
    cards['paint'] = [row('caption', cm['caption']['painted_label'], cm['caption']['bounds'])]
    for card in cm['first_card_row']:
        column = card['column']
        label = ' '.join(title['painted_label'] for title in card['title_rows'])
        cards['paint'].append(row(f'card-{column}', label, card['card_bounds']))
        cards['paint'].extend(row(f'card-{column}-title-{i}', title['painted_label'], title['bounds'])
                              for i, title in enumerate(card['title_rows']))
    require(dm['chosen_original_control_bounds'] == cm['first_card_row'][1]['card_bounds']
            and dm['labeled_original_options'][dm['chosen_original_label']] == after['research_target']
            and all(rm['actual_original_action'][k] == actions[691][k]
                    for k in ('index', 'action', 'point', 'native_year')),
            'Original research card action differs')
    checked_click_inside(dm['next_actual_point'], dm['chosen_original_control_bounds'])
    cards['input'] = frame_match(actions, {'sha256': cm['frame_sha256']}, dm['next_actual_point'], 3390, 691)
    require(cards['input'] is not None and panel['input'] is not None, 'Original research frames differ')

    auth, native = authorization['measurement'], project['measurement']
    require(auth['source_previous_settled_sha256'] == stages[3390]['source']['checkpoint_sha256']
            and auth['previous_queue'] == world(3390)['queues'][0]
            and auth['authorized_queue'] == world(3391)['queues'][0]
            and native['project_city_queues'] == [auth['authorized_queue']]
            and native['project_location_slot'] == auth['original_installed_registry'] == -1
            and auth['source_project_sha256'] == project['source']['sha256']
            and native['frame_sha256'] == auth['source_original_frame_sha256']
            and native['native_turn'] == auth['original_pending_native_turn'],
            'Original Hive authorization queue or source differs')
    notice(authorization, auth['notice_year'], auth['rendered_notice_lines'], auth['original_ok_bounds'])
    project['year'] = auth['notice_year']
    authorization['input'] = frame_match(actions, {'sha256': native['frame_sha256']},
                                         auth['next_measured_original_input'], native['year'], 695)
    require(authorization['input'] is not None, 'Original Hive authorization frame differs')

    hm = hercules['measurement']
    notice(hercules, hm['actual_pending_year'], hm['actual_rendered_notice_lines'], hm['observed_control'])
    hercules['input'] = frame_match(actions, {'sha256': hm['current_frame_sha256']}, hm['original_ack'], 3390, 684)
    return episodes


if __name__ == '__main__':
    main()
