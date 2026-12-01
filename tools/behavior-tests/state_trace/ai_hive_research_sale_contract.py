"""Validate the original cash quote, purchase and refusal of Doctrine: Loyalty."""

from copy import deepcopy
from pathlib import Path

from protocol import ProtocolError
from state_trace import ai_hive_energy_gift_contract as gift
from state_trace import ai_hive_loan_followup_contract as world
from state_trace import ai_hive_pact_counteroffer_contract as prefix
from state_trace import ai_spartan_expansion_contract as census
from ui import hive_diplomacy_locations_contract as hud, spatial


SOURCE = Path(__file__).resolve()
DIRECTORY = SOURCE.parent
CASES = DIRECTORY / 'cases/ai-hive-research-sale.json'
DOCUMENT = DIRECTORY / 'ai-hive-research-sale-contract.md'
PREFIX_RECORD = world.PREFIX_RECORD
PROFILE = 'ai-hive-research-sale-v1'
GRANT = gift.GRANT
PRICE = 100
TECHNOLOGY = {'id': 43, 'name': 'Doctrine: Loyalty'}
DECISIONS = ('pay', 'refuse', 'stock-treasury')
EXTENSIONS = {'sale_view', 'research_ownership', 'terrain', 'native_entity_locations', 'native_camera', 'research_sale'}
COMMON = ('treaty-further-business', 'funds-readback', 'proposal-menu', 'research-selected',
          'consideration-menu', 'energy-selected')
BRANCHES = {'pay': ('sale-offered', 'payment-selected', 'acquisition', 'further-business', 'returned-to-map'),
            'refuse': ('sale-offered', 'further-business', 'returned-to-map'),
            'stock-treasury': ('funds-refused', 'further-business', 'returned-to-map')}
ROSTER = world.ROSTER
COUNTERS = gift.prefix_choices(prefix.COUNTEROFFERS)
REPLIES = [('refuse-sale', 'WHAT ARE YOU TRYING TO PULL'), ('pay-sale', 'PAY 100 ENERGY CREDITS')]
TERMS = [(138, 'DOCTRINE: LOYALTY'), (158, 'CREDITS')]
PRESENTATION = {
    'treaty-further-business': gift.dialog(gift.FURTHER, 0, prefix.FURTHER_TOPIC),
    'funds-readback': gift.dialog(gift.FURTHER, 0, prefix.FURTHER_TOPIC),
    'proposal-menu': gift.dialog(gift.PROPOSALS, 0, prefix.PROPOSAL_TOPIC),
    'research-selected': gift.dialog(gift.PROPOSALS, 3, prefix.PROPOSAL_TOPIC),
    'consideration-menu': gift.dialog(COUNTERS, 0, prefix.COUNTEROFFER_TOPIC),
    'energy-selected': gift.dialog(COUNTERS, 5, prefix.COUNTEROFFER_TOPIC),
    'sale-offered': gift.dialog(REPLIES, 0, TERMS),
    'payment-selected': gift.dialog(REPLIES, 1, TERMS),
    'funds-refused': gift.dialog([], None, [(138, 'SAD STATE OF YOUR ENERGY RESERVES'),
                                            (158, 'DOCTRINE: LOYALTY'),
                                            (178, 'LESS THAN 100 ENERGY CREDITS')]),
    'further-business': gift.dialog(gift.prefix_choices(prefix.FOLLOWING), 0, prefix.FURTHER_TOPIC),
}
INPUTS = {
    'proposal-menu': ('Down', 'Return'), 'research-selected': ('Down',) * 3,
    'consideration-menu': ('Return',), 'energy-selected': ('Down',) * 5,
    'sale-offered': ('Return',), 'funds-refused': ('Return',), 'payment-selected': ('Down',), 'acquisition': ('Return',),
    'further-business': ('Return',), 'returned-to-map': ('Return',),
}
ACQUISITION = {'title': 'WE HAVE ACQUIRED TECHNOLOGY', 'technology': 'DOCTRINE: LOYALTY',
               'title_bounds': [382, 104, 637, 117], 'technology_bounds': [386, 136, 641, 175],
               'ok': {'label': 'OK', 'bounds': [252, 649, 772, 669], 'glyph_bounds': [502, 654, 521, 664]}}


def phases(decision):
    return COMMON + BRANCHES[decision]


def lifecycle(phase):
    active = int(phase != 'returned-to-map')
    return active, active, 2, 0


def check_input(case_input):
    direction = case_input['fixture']['reply']
    if direction not in DECISIONS:
        raise ProtocolError('Original Hive sale requires a supported genuine reply')
    expected = dict(kind='original-hive-research-sale-after-treaty', profile=PROFILE, width=40, height=80,
                    terrain='flat-arid', faction='GAIANS', difficulty='Citizen', reference_rng_seed=1,
                    contact_words=[8, 8], gaian_treasury_fixture=None if direction == 'stock-treasury' else GRANT,
                    reply=direction)
    plan = [dict(id=label, after_action=label) for label in phases(direction)]
    actions = [dict(id=label, kind='original-research-sale-input') for label in phases(direction)]
    if case_input != dict(fixture=expected, actions=actions, checkpoints=plan):
        raise ProtocolError('Original Hive sale changed the declared original inputs or phase order')


def check_presentation(phase, recorded):
    if (recorded['space'], recorded['size']) != (spatial.VIEWPORT_SPACE, hud.SIZE):
        raise ProtocolError('Original Hive sale changed the viewport geometry')
    paint = recorded['paint']
    if phase == 'acquisition':
        if 'native_geometry' in recorded or paint != ACQUISITION:
            raise ProtocolError('Original Hive technology acquisition geometry differs')
        return
    geometry = recorded['native_geometry']
    nodes = hud.registry(geometry['popup_widgets'], hud.ROOT)
    if phase == 'returned-to-map':
        if (nodes[hud.ROOT]['subtree_visible'] or geometry['native_list'] is not None
                or paint != {'session': 'map', 'choices': [], 'commlink_button': geometry['native_commlink_button']}):
            raise ProtocolError('Original Hive sale did not return to the measured map')
        return
    spec = PRESENTATION[phase]
    wanted = {'count': len(spec['choices']), 'selected': spec['selected']} if spec['choices'] else None
    highlighted = [spec['selected']] if spec['choices'] else []
    choices = paint['choices']
    if (geometry['native_list'] != wanted or geometry['focused_widget']['id'] != 'profile'
            or [(row['id'], row['label']) for row in choices] != spec['choices']
            or [row['index'] for row in choices if row['highlighted']] != highlighted
            or [row['label'] for row in paint['topics']] != [label for _, label in spec['topics']]
            or paint['title']['label'] != 'HIVE - NONCOMMITTAL' or paint['status']['label'] != 'TREATY'):
        raise ProtocolError('Original Hive sale changed its measured topic, choices or focus')
    if (paint['ok'] != nodes['dialog-0/ok']['viewport_bounds'] or paint['hud_controls'] != geometry['hud_controls']
            or any(not hud.inside(row['bounds'], nodes['dialog-0/choice-list']['viewport_bounds']) for row in choices)
            or any(not hud.inside(row['glyph_bounds'], row['bounds']) for row in choices)):
        raise ProtocolError('Original Hive sale choice paint differs from registered controls')


def normalize(points, decision):
    if [point['id'] for point in points] != list(phases(decision)):
        raise ProtocolError('Original Hive sale checkpoint sequence differs')
    states = {point['id']: point['state'] for point in points}
    initial = states[COMMON[0]]
    initial_rel = initial['diplomacy']['relationships']
    tiles = initial['terrain']['tiles']
    stable = {key: value for key, value in initial.items() if key not in EXTENSIONS | {'diplomacy', 'research'}}
    if (gift.credits(initial_rel), prefix.bilateral(initial_rel)) != ([11, 10], [0x100020E] * 2):
        raise ProtocolError('Original Hive sale changed the established Treaty or initial balances')
    for phase, state in states.items():
        native = state['diplomacy']
        if (native['modal'], native['session'], native['peer_slot'], native['commlink']) != lifecycle(phase):
            raise ProtocolError('Original Hive sale changed the native modal lifecycle')
        if ({key: value for key, value in state.items() if key not in EXTENSIONS | {'diplomacy', 'research'}} != stable
                or {row['id'] for row in state['players']} != ROSTER or set(native['relationships']) != ROSTER
                or state['native_entity_locations'] != initial['native_entity_locations']
                or state['native_camera'] != initial['native_camera'] or world.check_locations(state, tiles) != tiles):
            raise ProtocolError('Original Hive sale changed the stationary all-player world')
        check_presentation(phase, state['sale_view'])
        expected = deepcopy(initial_rel)
        wanted_research = deepcopy(initial['research'])
        if phase != COMMON[0] and decision != 'stock-treasury':
            expected['player:1']['energy'] = GRANT['after']
        purchased = decision == 'pay' and phase in ('acquisition', 'further-business', 'returned-to-map')
        if purchased:
            expected['player:1']['energy'] -= PRICE
            expected['player:2']['energy'] += PRICE
            wanted_research['player:1']['owned_tech_ids'] = [6, 43]
        if phase in ('further-business', 'returned-to-map'):
            expected['player:2']['patience'][1] += 1
        if phase == 'returned-to-map':
            for owner, peer in prefix.PAIR:
                expected[owner]['status'][peer] = 0x8900020E
        if (state['research_ownership'] != {'centauri-ecology': 2, 'doctrine-loyalty': 6 if purchased else 4}
                or wanted_research != state['research'] or expected != native['relationships']):
            raise ProtocolError(f'Original Hive sale changed the measured treasury, technology or relation at {phase}')
    closed = states['returned-to-map']
    offer = states['funds-refused' if decision == 'stock-treasury' else 'sale-offered']
    return {'decision': decision, 'technology': TECHNOLOGY, 'price': PRICE,
            'before': gift.credits(offer['diplomacy']['relationships']),
            'after': gift.credits(closed['diplomacy']['relationships']),
            'ownership_before': offer['research_ownership']['doctrine-loyalty'],
            'ownership_after': closed['research_ownership']['doctrine-loyalty']}


def check_pair(rows):
    left, right, stock = ([point['state'] for point in row['output']['checkpoints']] for row in rows)
    if left[:len(COMMON) + 1] != right[:len(COMMON) + 1]:
        raise ProtocolError('Original Hive sale branches did not share the exact same live cash offer')
    for accepted, refused in zip(left[-2:], right[-2:], strict=True):
        if accepted['sale_view'] != refused['sale_view']:
            raise ProtocolError('Original Hive sale changed the common further-business or returned map controls')
    for funded, unfunded in zip(left[:len(COMMON)], stock[:len(COMMON)], strict=True):
        adjusted = deepcopy(unfunded)
        adjusted['diplomacy']['relationships']['player:1']['energy'] = funded['diplomacy']['relationships']['player:1']['energy']
        if adjusted != funded:
            raise ProtocolError('Original Hive sale stock treasury comparison changed extra original inputs')
