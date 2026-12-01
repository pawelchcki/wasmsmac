"""Extract the sealed original T770–T780 Workshop and research episode."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, SHA256, world_hash
from state_trace.original_campaign_grid import TILE_COLUMNS
from state_trace.original_campaign_verify import require
from state_trace.post_retirement_t510_extract import native_tile, read, row, state_reference
from state_trace.post_retirement_t710_extract import SESSION_SHA
from state_trace.post_retirement_t730_extract import source_matches
from state_trace.post_retirement_t770_extract import validate_research_point

MANIFEST_SHA = '272a7cc39a7894cc49fe07d496a8c080ca73343a33839454fa9ea0def465e42a'
FOLLOW_ON_SHA = '9b9b3b4f68b53707514ff804f955e18919827de1b6815e020de5fddf768af53f'
START = 'campaign-my2871-t770-verified-map'
PREFIX = 'campaign-my2871-fusion-former-'
OPEN, WEAPON, TERRAFORM, ARMOR, UNARMORED, ABILITY, FOCUSED, PREVIEW, APPLIED, RETURNED = (
    PREFIX + suffix for suffix in ('workshop-opened', 'weapon-picker', 'terraforming-draft', 'armor-picker',
                                   'unarmored-draft', 'ability-picker', 'fungicide-focused', 'fungicide-preview',
                                   'fungicide-applied', 'workshop-returned-map'))
LOCATED, BEFORE, PICKER, HIGHLIGHT, QUEUED, QUOTE, CANCELLED, READY = (
    PREFIX + 'capital-' + suffix for suffix in ('located', 'before-change', 'production-picker',
                                                 'production-highlighted', 'project-selected', 'hurry-quote',
                                                 'hurry-cancelled', 'before-normal-production'))
WORKSHOP = (OPEN, WEAPON, TERRAFORM, ARMOR, UNARMORED, ABILITY, FOCUSED, PREVIEW, APPLIED, RETURNED,
            LOCATED, BEFORE, PICKER, HIGHLIGHT, QUEUED, QUOTE, CANCELLED, READY)
AWARD = 'campaign-my2878-organic-superlubricant-award'
CHOOSER = 'campaign-my2878-after-organic-superlubricant'
SELECTED = 'campaign-my2878-orbital-spaceflight-selected'
VERIFIED = 'campaign-my2881-t780-verified-map'
NAMED = (*WORKSHOP, AWARD, CHOOSER, SELECTED, VERIFIED)
ORDER = ('MY2871', *WORKSHOP, *(f'MY{y}' for y in range(2872, 2878)), AWARD, CHOOSER, SELECTED,
         *(f'MY{y}' for y in range(2878, 2882)), VERIFIED)
MODALS = {OPEN: 1, WEAPON: 2, TERRAFORM: 1, ARMOR: 2, UNARMORED: 1, ABILITY: 2, FOCUSED: 2,
          PREVIEW: 1, APPLIED: 1, PICKER: 1, HIGHLIGHT: 1, QUOTE: 1, AWARD: 1, CHOOSER: 1}
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
SAVES = (
    (770, 771, 2871, 236148, '96a900fd77ff7b6bac027a9753227aa3bf61209c3f47ee4b89446e3f7cb28125'),
    (780, 781, 2881, 236720, 'c34c859b8a03e2f55c74838bc8f3416d7f1b8212bf18fdb753ef5ab51ab42f5d'),
)
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
LABELS = {'68': 'Organic Superlubricant', '77': 'Orbital Spaceflight', '88': 'Transcendent Thought'}
INPUTS = (
    (2284, 'u'), (2285, [295, 315]), (2286, [618, 496]), (2287, [295, 402]), (2288, [295, 215]),
    (2289, [727, 313]), (2290, [390, 430]), (2291, [360, 463]), (2292, [295, 499]), (2293, [295, 525]),
    (2294, [800, 657]), (2295, [384, 288]), (2296, [187, 724]), (2297, [242, 120]), (2298, [561, 515]),
    (2299, [187, 743]), (2300, 'Escape'), (2301, 'Escape'), (2316, [512, 658]), (2317, [390, 278]),
)
HITS = {
    2285: (OPEN, 'weapon-slot'), 2286: (WEAPON, 'terraforming-card'), 2287: (TERRAFORM, 'armor'),
    2288: (ARMOR, 'armor-0'), 2289: (UNARMORED, 'ability-1'), 2290: (ABILITY, 'ability-2'),
    2291: (FOCUSED, 'ok'), 2292: (PREVIEW, 'apply'), 2293: (APPLIED, 'done'),
    2296: (BEFORE, 'change'), 2297: (PICKER, 'card'), 2298: (HIGHLIGHT, 'ok'), 2299: (QUEUED, 'hurry'),
    2316: (AWARD, 'ok'), 2317: (CHOOSER, 'card-1'),
}


def expected_inputs():
    return [{'index': index, 'action': 'key' if isinstance(value, str) else 'click',
             'native_year': 2871 if index < 2316 else 2878,
             ('key' if isinstance(value, str) else 'point'): value} for index, value in INPUTS]


def action_links(stages, actions):
    """Emit references only for clicks with a measured pre-input control."""
    links = []
    for action in actions:
        if action['index'] not in HITS:
            continue
        identity, element = HITS[action['index']]
        match, = [p for p in stages[identity]['paint'] if p['id'] == element]
        x, y = action['point']
        x0, y0, x1, y1 = match['bounds']
        require(x0 <= x < x1 and y0 <= y < y1, 'Original click misses measured pre-input control')
        links.append({'index': action['index'], 'stage': identity, 'element': element})
    return links


def project(root):
    mode = root.lstat()
    require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
            'Expected an owner-only T780 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(isinstance(files, dict) and len(files) == 115
            and all(Path(name).name == name and isinstance(entry, dict)
                    and type(entry.get('bytes')) is int and entry['bytes'] > 0
                    and isinstance(entry.get('sha256'), str) and SHA256.fullmatch(entry['sha256'])
                    for name, entry in files.items()), 'Invalid T780 sealed source inventory')

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-780.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T780 follow-on receipt')
    proof = sealed(proof_name)
    require(files['session.private.json']['sha256'] == SESSION_SHA, 'Original session digest differs')
    session = sealed('session.private.json')
    require(all(session[key] == value for key, value in CAMPAIGN_PROVENANCE.items()), 'Original session differs')
    worlds, stages, raw = {}, {}, {}

    def stage(identity, state_name, frame_name, state, paint):
        sealed(frame_name, binary=True)
        source = {'checkpoint_sha256': files[state_name]['sha256'], 'frame_sha256': files[frame_name]['sha256']}
        current = {'id': identity, 'year': 2100 + state['native']['turn'], 'source': source, 'paint': paint,
                   **state_reference(state, worlds)}
        raw[identity], stages[identity] = state, current
        return current

    def witness(identity, suffix, *, stem=None, checkpoint=True):
        name = f'{stem or identity}.{suffix}.private.json'
        data = sealed(name)
        current = stages[identity]
        require(data['frame_sha256'] == current['source']['frame_sha256'], f'Original {suffix} frame differs')
        if checkpoint:
            source_matches(data, current)
        current['source'][f'{suffix}_sha256'] = files[name]['sha256']
        return data

    for fact in proof['all_worlds']:
        year = fact['calendar']['year']
        native, frame = fact['native_world'], fact['map_frame']
        require(all(files[item['source']]['sha256'] == item['sha256'] for item in (native, frame)),
                'Sealed settled stage references differ')
        record = sealed(native['source'])
        identity = f'MY{year}'
        require(identity not in stages and (record['year'], record['native_turn'], record['completed_turns'])
                == (year, year - 2100, year - 2101), 'Duplicate or mismatched settled calendar')
        require(record['research_changes'] == fact['research_changes'], 'Sealed original research rows differ')
        paint = [row(obj['id'], obj['painted_label'], obj['bounds']) for obj in fact['original_hud']
                 if obj['agrees_with_expected']]
        current = stage(identity, native['source'], frame['source'], record['state'], paint)
        current['source']['paint_source_sha256'] = FOLLOW_ON_SHA
        current['research_changes'] = record['research_changes']
    require(stages.keys() == {f'MY{y}' for y in range(2871, 2882)}, 'Unexpected T780 settlement range')
    for stem in NAMED:
        name = stem + '.private.json'
        stage(stem, name, stem + '.png', sealed(name), [])

    for identity in (OPEN, TERRAFORM, UNARMORED, PREVIEW, APPLIED):
        data = witness(identity, 'workshop', checkpoint=False)
        require(data['native_source_sha256'] == stages[identity]['source']['checkpoint_sha256']
                and (data['native_turn'], data['year']) == (771, 2871), 'Original Workshop native source differs')
        stages[identity]['draft'] = data['draft']
        if identity != APPLIED:
            controls = data['measured_controls']
            keys = ('weapon-slot',) if identity == OPEN else ('armor',) if identity == TERRAFORM else (
                ('ability-1',) if identity == UNARMORED else ())
            stages[identity]['paint'] = [row(key, key.replace('-', ' '), controls[key]['painted_bounds']) for key in keys]

    data = witness(WEAPON, 'measured-weapon-picker')
    option = witness(WEAPON, 'terraforming-option', checkpoint=False)
    require(option['source_checkpoint_sha256'] == stages[WEAPON]['source']['checkpoint_sha256']
            and option['input_point'] == [618, 496]
            and option['painted_card'] in [item['bounds'] for item in data['elements']],
            'Original terraforming option source differs')
    stages[WEAPON]['paint'] = [row('terraforming-card', 'Terraforming Unit', option['painted_card'])]
    stages[WEAPON]['paint'].extend(row(f'terraforming-glyph-{i}', p['observed_glyph_ocr'], p['bounds'])
                                    for i, p in enumerate(option['observed_label_lines']))
    for identity, suffix in ((ARMOR, 'measured-armor-picker'), (ABILITY, 'measured-ability-picker')):
        data = witness(identity, suffix, checkpoint=False)
        require(data['source_checkpoint_sha256'] == stages[identity]['source']['checkpoint_sha256'],
                'Original picker checkpoint differs')
        if identity == ARMOR:
            stages[identity]['paint'] = [row(f'armor-{i}', p['observed_glyph_ocr'], p['painted_card'])
                                         for i, p in enumerate(data['elements'])]
        else:
            head = data['heading']
            stages[identity]['paint'] = [row('heading', head['label'], head['bounds'])]
            stages[identity]['paint'].extend(row(f'ability-{i}', p['observed_ocr'], p['painted_row'])
                                              for i, p in enumerate(data['elements']))

    focus = witness(FOCUSED, 'selected-row')
    ability = stages[ABILITY]
    fungicide = next(p for p in ability['paint'] if p['id'] == 'ability-2')
    require(focus['prior_frame_sha256'] == ability['source']['frame_sha256']
            and focus['same_row_original_painted_bounds'] == fungicide['bounds']
            and focus['changed_pixels_local_xyxy'] == [0, 0, 600, 16] and focus['click'] == [390, 430]
            and focus['native_modal'] == 2, 'Original Fungicide Tanks focus receipt differs')
    stages[FOCUSED]['draft'] = focus['native_draft']
    stages[FOCUSED]['paint'] = [fungicide | {'focused': True}, row('ok', 'OK', focus['ok_bounds'])]
    preview = witness(PREVIEW, 'preview-elements', checkpoint=False)
    require(preview['draft_source_sha256'] == stages[PREVIEW]['source']['workshop_sha256']
            and preview['native_draft'] == stages[PREVIEW]['draft'], 'Original draft preview source differs')
    name = witness(PREVIEW, 'ocr-lines', checkpoint=False)
    lines = {tuple(p['bounds']): p['label'] for p in name['lines']}
    glyphs = preview['painted_glyphs']
    stages[PREVIEW]['paint'] = [row(key, lines[tuple(glyphs[key])], glyphs[key])
                                for key in ('name-line-1', 'name-line-2')]
    stages[PREVIEW]['paint'].extend((row('cost', 'COST: 32', glyphs['cost']),
                                     row('apply', 'APPLY', preview['apply_control'])))
    stages[PREVIEW]['cost_ocr_attempts'] = preview['price_attempts_actual_ocr']
    done = witness(APPLIED, 'done-control', checkpoint=False)
    require(done['draft_source_sha256'] == stages[APPLIED]['source']['workshop_sha256']
            and done['done']['input_point'] == [295, 525], 'Original applied draft Done source differs')
    stages[APPLIED]['paint'] = [row('done', done['done']['label'], done['done']['bounds'])]

    hit = witness(RETURNED, 'world-map-hit-area')
    require(hit['size'] == [1024, 768] and hit['measured_input_point'] == [800, 657], 'Original world map hit differs')
    stages[RETURNED]['world_map_hit_area'] = {'coordinate_space': COORDINATES['paint']} | {
        key: hit[key] for key in ('native_hit_area', 'measured_white_current_frame', 'measured_input_point')}
    stages[RETURNED]['paint'] = [row('world-map-current-frame', 'World map current frame',
                                      hit['measured_white_current_frame'])]
    data = witness(LOCATED, 'colony-route')
    require(data['original_executable_sha256'] == CAMPAIGN_PROVENANCE['executable_sha256']
            and data['session_sha256'] == SESSION_SHA and data['viewport_size'] == [1024, 768]
            and data['selection'] == raw[LOCATED]['active_selection'], 'Original capital map source differs')
    grid = {tuple(t[1:3]): dict(zip(TILE_COLUMNS, t, strict=True)) for t in raw[LOCATED]['world_tiles']['tiles']}
    require(all(t == grid[t['x'], t['y']] for t in data['native_tiles']), 'Scoped native map tile differs')
    glyph = witness(LOCATED, 'city-map-glyph', checkpoint=False)
    stages[LOCATED].update(native_camera={('top_left_tile' if key == 'origin_tile' else key): value
                                          for key, value in data['camera'].items()},
                           scoped_tiles=data['native_tiles'], native_selection=data['selection'],
                           city_projected_tile_center=glyph['projected_tile_center'],
                           paint=[*data['paint'], row('city-map-glyph', glyph['painted_ocr'], glyph['glyph_bounds'])])
    for identity, suffix, key, point in ((BEFORE, 'change-control', 'change', [187, 724]),
                                         (QUEUED, 'hurry-control', 'hurry', [187, 743])):
        data = witness(identity, suffix, checkpoint=False)
        control = data[key]
        require(control['input_point'] == point, 'Original capital control input differs')
        stages[identity]['paint'] = [row(key, control['label'], control['bounds'])]
        if identity == BEFORE:
            title = data['title']
            stages[identity]['paint'].insert(0, row('city-title', title['label'], title['glyph_bounds']))
    for identity in (PICKER, HIGHLIGHT):
        data = witness(identity, 'native-picker')
        require((data['native_turn'], data['city_slot'], data['owner'], data['city_tile'])
                == (771, 44, 1, [0, 38]), 'Original production city scope differs')
        stages[identity]['production_picker'] = {key: data[key] for key in (
            'selected_index', 'first_index', 'authored_index', 'authored_visible', 'authored', 'native_options')}
        controls = data['measured_controls']
        stages[identity]['paint'] = [
            row(key, label, controls[key]) for key, label in (
                ('card', data['authored']['label']), ('card_label', data['authored']['label']),
                ('ok', 'OK'), ('cancel', 'CANCEL'))]
    for identity in (BEFORE, QUEUED, QUOTE, CANCELLED):
        city = witness(identity, 'late-gaian-city')
        require((city['native_turn'], city['year']) == (771, 2871) and city['base'] in raw[identity]['native']['bases']
                and city['faction_energy'] == {key: rel['energy'] for key, rel in
                                              raw[identity]['all_faction_diplomacy']['relationships'].items()},
                'Original capital city witness differs')
        stages[identity]['city_witness'] = {key: city[key] for key in ('base', 'installed_facility_ids', 'labels')}
    hurry = witness(QUOTE, 'hurry-elements', checkpoint=False)
    stages[QUOTE]['paint'] = [row(f'hurry-{i}', p['observed'], p['painted Control'])
                               for i, p in enumerate(hurry['elements'])]
    stages[QUOTE]['proposed_input_centers'] = hurry['inputs']
    award = witness(AWARD, 'elements', checkpoint=False)
    require(award['source'] == AWARD + '.png' and award['size'] == [1024, 768], 'Original award frame differs')
    stages[AWARD]['paint'] = [row(key, award[field]['painted_label'], award[field][bounds])
                             for key, field, bounds in (('headline', 'headline', 'bounds'),
                                                        ('technology', 'title', 'bounds'),
                                                        ('ok', 'ok', 'control_bounds'),
                                                        ('ok-glyph', 'ok', 'bounds'))]
    chooser = witness(CHOOSER, 'elements', checkpoint=False)
    require(chooser['source'] == CHOOSER + '.png' and chooser['size'] == [1024, 768]
            and [(c['row'], c['column']) for c in chooser['cards']] == [(0, i) for i in range(4)],
            'Original four-card research chooser differs')
    caption = chooser['caption']
    stages[CHOOSER]['paint'] = [row('caption', caption['painted_label'], caption['bounds'])]
    for card in chooser['cards']:
        key = f"card-{card['column']}"
        title = card['title']
        stages[CHOOSER]['paint'].extend((row(key, title['painted_label'], card['card_bounds']),
                                         row(key + '-title', title['painted_label'], title['bounds'])))
        stages[CHOOSER]['paint'].extend(row(f'{key}-line-{i}', p['painted_label'], p['bounds'])
                                         for i, p in enumerate(title.get('lines', ())))

    research_name = 'research-observed-my2871-my2881.private.json'
    research = sealed(research_name)
    require((research['first_year'], research['last_year']) == (2871, 2881)
            and research['executable_sha256'] == CAMPAIGN_PROVENANCE['executable_sha256']
            and research['definitions_name_by_observed_id'] == LABELS
            and [p['year'] for p in research['points']] == list(range(2871, 2882)), 'Original annual research receipt differs')
    for point in research['points']:
        year = point['year']
        identity = f'MY{year}'
        require(point['checkpoint'] == f'my{year}.private.json'
                and files[point['checkpoint']]['sha256'] == point['sha256'], 'Annual research checkpoint differs')
        validate_research_point(point, stages[identity], raw[identity]['native'])

    terminal_name = VERIFIED + '.terminal.private.json'
    terminal = sealed(terminal_name)
    current = stages[VERIFIED]
    require('context' in terminal and terminal['world'] == raw[VERIFIED]
            and terminal['native_checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and terminal['frame_sha256'] == current['source']['frame_sha256']
            and terminal['original_executable_sha256'] == CAMPAIGN_PROVENANCE['executable_sha256'],
            'Direct verified T780 terminal differs')
    current['source']['terminal_source_sha256'] = files[terminal_name]['sha256']
    wanted = {index for index, _ in INPUTS}
    actions = [{key: entry[key] for key in ('index', 'action', 'native_year', 'point', 'key') if key in entry}
               for entry in proof['original_actions'] if entry['index'] in wanted]
    saves = []
    for turn, *_ in SAVES:
        edge = proof['sources_saves'][str(turn)]
        for kind in ('save', 'receipt'):
            ref = edge[kind]
            require(all(ref[key] == files[ref['source']][key] for key in ('sha256', 'bytes')),
                    'Save Game manifest reference differs')
        data = sealed(edge['save']['source'], binary=True)
        receipt = sealed(edge['receipt']['source'])
        require(sha256(data).hexdigest() == receipt['sha256'] and len(data) == receipt['byte_count'],
                'Sealed original Save Game differs')
        saves.append({key: receipt[key] for key in SAVE_FIELDS})
    doc = {'version': 1, 'mode': 'one consecutive original campaign', 'coordinates': COORDINATES,
           'provenance': CAMPAIGN_PROVENANCE | {'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA},
           'route': [stages[key] for key in ORDER], 'worlds': worlds, 'original_inputs': actions,
           'input_control_links': action_links(stages, actions), 'save_receipts': saves,
           'research_source': {'source_sha256': files[research_name]['sha256'], 'definition_labels': LABELS}}
    validate(doc)
    return doc


def validate(doc):
    """Check normalized T780 evidence without opening owner-private inputs."""
    require(doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA}, 'T780 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T780 route or world inventory')
    stages = {s['id']: s for s in route}
    require(doc['original_inputs'] == expected_inputs()
            and doc['input_control_links'] == action_links(stages, doc['original_inputs'])
            and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) for values in SAVES],
            'T780 input, measured control or save receipts differ')
    extras = {
        OPEN: {'workshop'}, WEAPON: {'measured-weapon-picker', 'terraforming-option'}, TERRAFORM: {'workshop'},
        ARMOR: {'measured-armor-picker'}, UNARMORED: {'workshop'}, ABILITY: {'measured-ability-picker'},
        FOCUSED: {'selected-row'}, PREVIEW: {'workshop', 'preview-elements', 'ocr-lines'},
        APPLIED: {'workshop', 'done-control'}, RETURNED: {'world-map-hit-area'},
        LOCATED: {'colony-route', 'city-map-glyph'}, BEFORE: {'change-control', 'late-gaian-city'},
        PICKER: {'native-picker'}, HIGHLIGHT: {'native-picker'}, QUEUED: {'hurry-control', 'late-gaian-city'},
        QUOTE: {'hurry-elements', 'late-gaian-city'}, CANCELLED: {'late-gaian-city'},
        AWARD: {'elements'}, CHOOSER: {'elements'},
    }
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        turn = int(identity[2:]) - 2100 if settled else (771 if identity in WORKSHOP else 781 if identity == VERIFIED else 778)
        modal = MODALS.get(identity, 0)
        keys = {'checkpoint_sha256', 'frame_sha256'} | {f'{key}_sha256' for key in extras.get(identity, ())}
        if settled:
            keys.add('paint_source_sha256')
        if identity == VERIFIED:
            keys.add('terminal_source_sha256')
        require(stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': 46, 'unit_count': len(native['units'])}
                and len(native['bases']) == 46 and [p['id'] for p in native['players'] if p['alive']] == [1, 2]
                and source.keys() == keys and all(SHA256.fullmatch(value) for value in source.values())
                and (not settled or source['paint_source_sha256'] == FOLLOW_ON_SHA),
                'Invalid T780 stage, native clock or source')
        require(not any(u['owner'] == 1 and u['prototype_id'] == 70 for u in native['units']),
                'Unobserved Gaian design 70 actor')
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T780 element')
        for p in paint:
            row(p['id'], p['label'], p['bounds'])
        if settled:
            require({(p['id'], p['label']) for p in paint} == {
                ('mission-year', f"MISSION YEAR {stage['year']}"), ('turn-complete', 'TURN COMPLETE')},
                'Original settled HUD differs')
            players = native['players']
            changes = stage['research_changes']
            require(changes.keys() == {str(p['id']) for p in players}, 'Incomplete settled research')
            if previous is not None:
                expected = {str(p['id']): {
                    'acquired': sorted(set(p['owned_tech_ids']) - set(prior['owned_tech_ids'])),
                    'target_before': prior['research_target'], 'target_after': p['research_target'],
                } for p, prior in zip(players, previous, strict=True)}
                require(changes == expected, 'Settled research differs from native player state')
            previous = players

    def at(identity):
        return worlds[stages[identity]['world']]

    def capital(identity):
        q, = [q for q in at(identity)['queues'] if q['owner'] == 1 and q['tile'] == [0, 38]]
        require(q['base_slot'] == 44, 'Observed capital slot differs')
        return q

    for identity, expected in ((BEFORE, (-69, 2)), (QUEUED, (70, 2)), (QUOTE, (70, 2)),
                               (CANCELLED, (70, 2)), (READY, (70, 2)), (VERIFIED, (70, 22))):
        q = capital(identity)
        require((q['project'], q['minerals']) == expected, 'Observed capital production queue differs')
    for year in range(2871, 2882):
        q = capital(f'MY{year}')
        require((q['project'], q['minerals']) == (-69 if year == 2871 else 70, 2 * (year - 2870)),
                'Settled capital stock differs')
    require(capital(QUOTE) == capital(CANCELLED)
            and all(at(identity)['relationships']['player:1']['energy'] == 841 for identity in (QUOTE, CANCELLED))
            and stages[QUOTE]['paint'][0]['label'] == 'SPEND 210 ENERGY CREDITS.'
            and stages[QUOTE]['proposed_input_centers'] == [[510, 408], [510, 460]],
            'Unpaid original hurry quote differs')
    draft = stages[PREVIEW]['draft']
    require(tuple(draft[k] for k in ('slot', 'chassis_id', 'weapon_id', 'armor_id', 'reactor_id', 'ability_flags'))
            == (70, 1, 18, 0, 2, 8192) and stages[APPLIED]['draft'] == draft
            and stages[FOCUSED]['draft']['ability_flags'] == 0
            and stages[FOCUSED]['paint'][0].get('focused') is True
            and 'COST: 32' in stages[PREVIEW]['cost_ocr_attempts'], 'Fungicide choice or preview differs')
    before = {p['slot']: p for p in at(PREVIEW)['prototype_registry']}
    after = {p['slot']: p for p in at(APPLIED)['prototype_registry']}
    require(70 not in before and (before[66]['obsolete'], after[66]['obsolete']) == (0, 2)
            and tuple(after[70][k] for k in ('name', 'chassis', 'weapon', 'armor', 'reactor', 'abilities'))
            == ('Fungicidal Fusion Formers', 1, 18, 0, 2, 8192), 'Applied design or obsolete word differs')
    for identity, index in ((PICKER, 21), (HIGHLIGHT, 5)):
        picker = stages[identity]['production_picker']
        require((picker['selected_index'], picker['authored_index'], picker['authored']['id'], picker['authored_visible'])
                == (index, 5, 70, True) and stages[identity]['paint'][0]['bounds'] == [176, 69, 308, 174],
                'Measured design 70 production choice differs')
    for identity, target, labs, owns in (
        ('MY2877', 68, 114, False), (AWARD, -1, 120, True), (CHOOSER, -1, 120, True),
        (SELECTED, 77, 0, True), ('MY2878', 77, 0, True), ('MY2881', 77, 18, True), (VERIFIED, 77, 18, True),
    ):
        player = at(identity)['native']['players'][0]
        require((player['research_target'], player['research_accumulated'], 68 in player['owned_tech_ids'])
                == (target, labs, owns), 'Organic Superlubricant or Orbital Spaceflight native readback differs')
    require(stages[AWARD]['paint'][1]['label'] == 'ORGANIC SUPERLUBRICANT'
            and any(p['label'] == 'RRAIN' for p in stages[CHOOSER]['paint'])
            and any(p['id'] == 'card-1' and p['label'] == 'ORBITAL SPACEFLIGHT' for p in stages[CHOOSER]['paint']),
            'Original research paint differs')
    final = at(VERIFIED)['native']
    require(len(final['units']) == 133 and (final['players'][1]['research_target'],
                                           final['players'][1]['research_accumulated']) == (88, 1624),
            'Final T780 census or Hive research differs')
    research = doc['research_source']
    require(research['definition_labels'] == LABELS and SHA256.fullmatch(research['source_sha256']),
            'Original annual research source differs')
    for identity, world in worlds.items():
        native = world['native']
        require(world_hash(world) == identity and SHA256.fullmatch(world['tile_grid_sha256'])
                and native['map'] == {'width': 40, 'height': 80}
                and [p['id'] for p in native['players']] == list(range(1, 8))
                and [p['id'] for p in native['players'] if p['is_human']] == [1]
                and world['relationships'].keys() == {f'player:{i}' for i in range(1, 8)},
                'Invalid native world, grid digest or faction roster')
        registry = {entry['slot'] for entry in world['prototype_registry']}
        require(len(registry) == len(world['prototype_registry'])
                and all(unit['prototype_id'] in registry for unit in native['units']), 'Invalid prototype references')
        for domain in ('bases', 'units'):
            actors, locations = native[domain], world['entity_locations'][domain]
            require(len(actors) == len(locations) == len({actor['runtime_id'] for actor in actors}),
                    f'Invalid native {domain} roster')
            for actor, location in zip(actors, locations, strict=True):
                x, y, owner = actor['x'], actor['y'], actor['owner']
                require(native_tile(x, y) and owner in range(8)
                        and (actor['runtime_id'], owner, [x, y])
                        == (location['native_slot'], location['owner'], location['tile'])
                        and 0 <= location['tile_visibility_mask'] <= 255, 'Native actor location differs')
        require(len(world['queues']) == len(native['bases']), 'Incomplete native city queues')
        for queue, city in zip(world['queues'], native['bases'], strict=True):
            require((queue['base_slot'], queue['owner'], queue['tile'], queue['project'], queue['minerals'])
                    == (city['runtime_id'], city['owner'], [city['x'], city['y']], city['project_id'],
                        city['raw_minerals']) and isinstance(queue['waiting'], list), 'Native city queue differs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T780 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T780 digest differs')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
