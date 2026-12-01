"""Validate the original Pirates' postbattle Commlink refusal and retry."""

from pathlib import Path

from protocol import ProtocolError
from state_trace import ai_spartan_expansion_contract as census


SOURCE = Path(__file__).resolve()
DIRECTORY = SOURCE.parent
CASES = DIRECTORY / 'cases/ai-pirate-parley.json'
DOCUMENT = DIRECTORY / 'ai-pirate-parley-contract.md'
PREFIX_RECORD = DIRECTORY / 'observations/smacx-gog-2.0-ai-pirate-combat.json'
PROFILE = 'ai-pirate-parley-v1'
CASE = 'gaian-original-pirate-postbattle-transmissions-refused'
POST_BATTLE = 'year-2103'
STEPS = (
    ('commlink', 'open-original-commlink', (957, 540)),
    ('first-refusal', 'hail-original-svensgaard', (924, 373)),
    ('first-acknowledged', 'acknowledge-original-refusal', (510, 469)),
    ('second-refusal', 'hail-original-svensgaard', (924, 373)),
    ('second-acknowledged', 'acknowledge-original-refusal', (510, 469)),
    ('returned', 'close-original-commlink', (957, 540)),
)
CHECKPOINTS = (POST_BATTLE, *(step[0] for step in STEPS))
LIST = {'commlink', 'first-acknowledged', 'second-acknowledged'}
REFUSALS = {'first-refusal', 'second-refusal'}
LIST_VISIBLE = LIST | REFUSALS
PAIR = [3355475992, 3355476248]
ROSTER = {f'player:{i}' for i in range(1, 8)}
NOTICE_BOUNDS = {'notice-frame': [172, 255, 852, 546], 'headline': [414, 266, 610, 276],
                 'message': [319, 293, 713, 308], 'ok': [182, 459, 840, 479], 'ok-label': [501, 463, 520, 475]}
LIST_BOUNDS = {'contact': [897, 369, 962, 378], 'relation-glyphs': [979, 369, 1016, 376],
               'council-label': [936, 479, 976, 488]}


def pair(state):
    words = state['diplomacy']['relationships']
    return [words['player:1']['status'][7], words['player:7']['status'][1]]


def normalize(points, archived_battle):
    if [point['id'] for point in points] != list(CHECKPOINTS) or len(archived_battle) != 18:
        raise ProtocolError('Original Pirates parley changed its phase plan or archived combat')
    before = points[0]['state']
    stable = ('turn', 'map', 'players', 'research', 'units', 'bases', 'naval_designs',
              'encounter_tiles', 'native_entity_locations', 'native_camera', 'treasuries')
    if (before['turn'], len(before['units']), len(before['bases'])) != (3, 8, 8) or pair(before) != PAIR:
        raise ProtocolError('Original Pirates parley did not begin at the settled postbattle world')
    for point in points[1:]:
        label, world = point['id'], point['state']
        tiles = before['terrain']['tiles']
        if (any(world[key] != before[key] for key in stable)
                or census.recover_terrain(tiles, world['terrain']) != tiles
                or world['diplomacy']['relationships'] != before['diplomacy']['relationships']
                or set(world['research']) != ROSTER):
            raise ProtocolError('Original Pirates parley changed the settled actor world or native diplomatic fields')
        native = world['diplomacy']
        if (native['modal'], native['session'], native['peer_slot'], native['commlink']) != (
                int(label in REFUSALS), int(label in REFUSALS), 7, 0):
            raise ProtocolError('Original Pirates parley changed the modal or native peer lifecycle')
        observed = world['parley_ui']
        if observed['contact_list_visible'] != (label in LIST_VISIBLE) or observed['native_geometry']['portrait_popup_visible']:
            raise ProtocolError('Original Pirates parley changed registered contacts or introduced a choice list')
        boxes = {key: item['bounds'] for key, item in observed['paint']['elements'].items()}
        if label in REFUSALS and boxes != NOTICE_BOUNDS | LIST_BOUNDS:
            raise ProtocolError('Original Pirates refusal geometry differed from the observed dialog')
        if label in LIST and boxes != LIST_BOUNDS:
            raise ProtocolError('Original Pirates Commlink geometry differed from the observed contact list')
    return {'peer_slot': 7, 'denials': ['first-refusal', 'second-refusal'], 'settled_relationship_words': PAIR,
            'archived_battle_events': len(archived_battle)}
