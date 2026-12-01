"""Asset-free contract for the measured original late Laboratory allocation route."""

from pathlib import Path
import re

from protocol import ProtocolError

CASES = Path(__file__).with_name('cases') / 't940-labs-allocation.json'
FACTIONS = tuple(str(owner) for owner in range(1, 8))
LANES = ('economy', 'psych', 'labs')
CHECKPOINTS = ('MY3041', 'lab-before-main', 'lab-before-hq', 'lab-before', 'lab-before-closed',
               'social-first-main', 'social-first-hq', 'social-open', 'cancel-draft', 'canceled',
               'lab-canceled-main', 'lab-canceled-hq', 'lab-canceled', 'lab-canceled-closed',
               'social-second-main', 'social-second-hq', 'reopened', 'commit-draft', 'committed',
               'lab-committed-main', 'lab-committed-hq', 'lab-committed', 'lab-committed-closed',
               'hive-notice-1', 'hive-notice-2', 'MY3042', 'lab-settled-main', 'lab-settled-hq',
               'lab-settled', 'lab-settled-closed')


def elements(point):
    return {element['id']: element for element in point['locations']['elements']}


def check_increase(before, after):
    old, new = (point['allocations'] for point in (before, after))
    if (new['1']['labs'] != old['1']['labs'] + 10 or new['1']['economy'] != old['1']['economy'] - 10 or
            new['1']['psych'] != old['1']['psych'] or any(new[k] != old[k] for k in FACTIONS[1:])):
        raise ProtocolError('Original Labs arrow did not redistribute exactly one 10-point increment')


def validate(output, fixture):
    trace = output['trace']
    if (output['space'] != 'viewport-pixels-top-left' or output['size'] != fixture['campaign']['viewport'] or
            output['load']['requested_year'] != fixture['years'][0] or
            output['end'] != 'settled-laboratory-status' or tuple(point['id'] for point in trace) != CHECKPOINTS or
            output['events'] != ['hive-notice-1', 'hive-notice-2']):
        raise ProtocolError('Original TRACE940 allocation route boundary differs')
    points = {point['id']: point for point in trace}
    baseline, canceled, committed, settled = (points[k] for k in ('MY3041', 'canceled', 'committed', 'MY3042'))
    if [point['native_turn'] for point in (baseline, canceled, committed, settled)] != [941, 941, 941, 942]:
        raise ProtocolError('Original TRACE940 allocation and settled native clocks differ')
    for point in trace:
        rates, research = point['allocations'], point['research']
        if (tuple(sorted(rates)) != FACTIONS or any(set(row) != set(LANES) or sum(row.values()) != 100 or
                any(type(value) is not int or value % 10 or not 0 <= value <= 100 for value in row.values())
                for row in rates.values()) or [row['owner_slot'] for row in research] != list(range(1, 8)) or
                tuple(sorted(point['city_labs_totals'])) != FACTIONS or
                not re.fullmatch(r'[0-9a-f]{64}', point['world_sha256'])):
            raise ProtocolError('Original allocation or research census is incomplete')
        if ('estimate' in point and point['estimate']['accumulated'] != research[0]['accumulated']):
            raise ProtocolError('Original Laboratory Summary and native accumulation differ')
    for label in ('social-open', 'cancel-draft', 'reopened', 'commit-draft'):
        point = points[label]
        if not point['social_visible'] or not point['social_draft'] or set(point['lanes']) != set(LANES):
            raise ProtocolError('Original Social Engineering controls are missing')
        ui = elements(point)
        for lane, row in point['lanes'].items():
            for role in ('increase', 'decrease', 'caption', 'lock', 'bar_track'):
                observed = row[role]['bounds'] if role == 'caption' else row[role]
                if ui[f'{lane}-{role}']['bounds'] != observed:
                    raise ProtocolError('Original allocation control location differs')
            if row['caption']['text'] != f'{lane.upper()} {point["allocations"]["1"][lane]}%':
                raise ProtocolError('Original allocation painted caption differs from native rate')
    for label in ('MY3041', 'canceled', 'committed', 'MY3042'):
        point = points[label]
        if point['social_visible'] or point['social_draft'] is not None or len(point['city_labs']) != point['native_counts']['cities']:
            raise ProtocolError('Original allocation map or city Labs readback is incomplete')
        for owner in FACTIONS:
            if point['city_labs_totals'][owner] != sum(row['labs_total'] for row in point['city_labs']
                                                       if row['owner_slot'] == int(owner)):
                raise ProtocolError('Original city Labs rows do not match their recorded owner summary')
    if (baseline['allocations'] != canceled['allocations'] or baseline['allocations'] != points['reopened']['allocations'] or
            committed['allocations'] != points['commit-draft']['allocations'] or
            settled['allocations'] != committed['allocations'] or
            any(point['policy_sha256'] != baseline['policy_sha256'] for point in trace[:23]) or
            any(point['world_sha256'] != baseline['world_sha256'] for point in trace[:7]) or
            any(point['world_sha256'] != points['social-open']['world_sha256'] for point in trace[7:23])):
        raise ProtocolError('Original allocation cancel, policy or same-year world boundary differs')
    check_increase(points['social-open'], points['cancel-draft'])
    check_increase(points['reopened'], points['commit-draft'])
