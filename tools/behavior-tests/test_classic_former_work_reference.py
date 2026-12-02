"""Verify original Classic Former work and its bounded expansion comparisons."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original_locations import VIEWPORT_SPACE, locations
from state_trace.classic_former_rule_declarations import CLASSIC, CROSSFIRE

ROOT = Path(__file__).with_name('state_trace')
CAPTURE_GROUPS = {
    'work': {'farm', 'mine', 'solar', 'forest', 'sensor-array', 'farm-solar-road', 'farm-mine-road', 'echelon-mirror'},
    'work-sequences': {'road-and-mag-tube', 'soil-enricher'},
    'work-interruptions': {'condenser', 'land-fungus'},
}
CASES = ROOT / 'cases/classic-former-work.json'
DECLARATIONS = ROOT / 'classic-former-rule-declarations.json'
CAPTURE_ADAPTERS = {
    'work': 'bff8ec8be43d60a1fcad0992708a8f727ea037f950a05146a3ac4bbc09f784fb',
    'work-sequences': 'c67d4ae4272de1a7d98a4635535f2bcd17904be41ca1364682f5a2a591b1a0f8',
    'work-interruptions': '5ae06dcff96a89ac446c5f266555492885d29c7903624edaa9ddfe785aba7f2e',
}


def source_path(group):
    return ROOT / 'observations' / f'smac-gog-classic-former-{group}.json'


def trace_by_phase(case):
    return {stage['phase']: stage for stage in case['trace']}


def one_output(file, case_id):
    result, = [entry['output'] for entry in read_json(file)['observations'] if entry['id'] == case_id]
    return result


def work_timeline(trace, start, end, worker, order, tile, bit):
    first = next(i for i, stage in enumerate(trace) if stage['phase'] == start)
    last = next(i for i, stage in enumerate(trace) if stage['phase'] == end)
    native_start = trace[first]['world']['turn']
    states = {}
    for stage in trace[first:last + 1]:
        if stage['modal']:
            continue
        actor = stage[worker]
        states[stage['world']['turn'] - native_start] = actor[order], actor['work'], tile(stage)['items'] & bit
    return list(states.items())


class FormerRuleDeclarationTests(unittest.TestCase):
    def test_pinned_installed_terrain_rows_are_identical_and_the_full_files_differ(self):
        record = read_json(DECLARATIONS)
        classic = record['editions']['classic']
        crossfire = record['editions']['alien-crossfire']
        self.assertEqual(record['kind'], 'installed-rule-declarations')
        self.assertEqual((classic['executable_sha256'], crossfire['executable_sha256']), (CLASSIC, CROSSFIRE))
        self.assertEqual((classic['terrain_rows'], crossfire['terrain_rows']), (20, 20))
        self.assertEqual(classic['terrain_sha256'], crossfire['terrain_sha256'])
        self.assertEqual(record['terrain_changes'], [])
        self.assertNotEqual(classic['file_sha256'], crossfire['file_sha256'])

    def test_selected_stock_bits_have_same_value_in_wider_expansion_source_fields(self):
        record = read_json(DECLARATIONS)['editions']
        a, b = record['classic'], record['alien-crossfire']
        for group, widths, expected in (
                ('abilities', (11, 12), {'Fungicide Tanks': (13, 23), 'Super Former': (0, 23)}),
                ('stock_units', (24, 26), {'Formers': (1, 0), 'Sea Formers': (4, 0)})):
            for name, (index, value) in expected.items():
                with self.subTest(group=group, name=name):
                    for entry, width in zip((a[group][name], b[group][name]), widths, strict=True):
                        self.assertEqual((entry['index'], entry['flags']), (index, {'width': width, 'value': value}))
                    self.assertEqual(a[group][name]['other_fields_sha256'], b[group][name]['other_fields_sha256'])


class OriginalClassicFormerWorkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archives, cls.results = {}, {}
        master = read_json(CASES)
        for group, names in CAPTURE_GROUPS.items():
            declared = {'classic-former-' + name for name in names}
            case_slice = dict(master, cases=[case for case in master['cases'] if case['id'] in declared])
            archive = read_json(source_path(group))
            cls.archives[group] = archive
            cls.results.update(validate_observations(archive, case_slice))
        cls.declared_suite = {case['id'] for case in master['cases']}

    def test_repeat_bound_to_original_classic_runtime_and_every_faction(self):
        for group, archive in self.archives.items():
            self.assertEqual(archive['repeat'], 2)
            reference = archive['reference']
            self.assertEqual(reference['adapter_sha256'], CAPTURE_ADAPTERS[group])
            self.assertEqual((reference['kind'], reference['executable_sha256'], reference['contract']),
                             ('original-executable', CLASSIC, 'state_trace.classic_former_work.v1'))
        self.assertEqual(set(self.results), self.declared_suite)
        self.assertEqual(len(self.results), 12)
        for case, output in self.results.items():
            self.assertEqual(output['locations'], {'size': [1024, 768], 'space': VIEWPORT_SPACE})
            self.assertEqual(output['seed_readback'], {'crt': 1, 'game': 1})
            self.assertEqual(output['site'], [38, 52])
            self.assertEqual(output['source']['map_sha256'], 'b561f828c7bb1108cb02732d2e9ffcfcc9e920f93e48356dcca7ec85e37c7628')
            self.assertEqual(output['opening']['bases'][0]['name'], "Gaia's Landing")
            for point in output['trace']:
                with self.subTest(case=case, phase=point['phase']):
                    world, actor = point['world'], point['worker']
                    self.assertEqual([row['slot'] for row in world['players']], list(range(1, 8)))
                    self.assertEqual({row['owner'] for row in world['bases']}, set(range(1, 8)))
                    self.assertEqual(set(map(int, point['energy'])), set(range(1, 8)))
                    self.assertEqual((actor['x'], actor['y'], actor['prototype_id'], actor['owner'], actor['damage']),
                                     (38, 52, 1, 1, 0))
                    self.assertIn(actor, world['units'])
                    self.assertRegex(point['tile_census_sha256'], r'^[0-9a-f]{64}$')

    def test_primitive_jobs_use_actual_work_and_expected_first_completion(self):
        expected = {'farm': (4, 4, 0x8000), 'mine': (6, 8, 0x10), 'solar': (7, 4, 0x40),
                    'forest': (8, 4, 0x200000), 'sensor-array': (13, 4, 0x80000000),
                    'condenser': (16, 12, 0x400000), 'echelon-mirror': (17, 12, 0x800000)}
        for label, (order, duration, bit) in expected.items():
            with self.subTest(label=label):
                case = self.results[f'classic-former-{label}']
                job, = case['commands']
                states = work_timeline(case['trace'], job['start'], job['finish'], 'worker', 'order',
                                       lambda stage: stage['work_tile'], bit)
                self.assertEqual(states, [(i, (order, 2 * (i + 1), 0)) for i in range(duration - 1)] +
                                 [(duration - 1, (0, 0, bit))])

    def test_road_and_farm_enable_their_distinct_follow_up_orders(self):
        expected = {
            'road-and-mag-tube': [('BUILD ROAD', 2, 2, 0x4), ('BUILD MAG TUBE', 3, 5, 0xC)],
            'soil-enricher': [('CULTIVATE FARM', 2, 5, 0x8000), ('CONSTRUCT SOIL ENRICHER', 6, 13, 0x88000)],
        }
        for name, commands in expected.items():
            case = self.results[f'classic-former-{name}']
            stages = trace_by_phase(case)
            mask = commands[-1][3]
            for receipt, (command, first, last, improved) in zip(case['commands'], commands, strict=True):
                with self.subTest(case=name, order=command):
                    start, finish = (stages[receipt[key]] for key in ('start', 'finish'))
                    self.assertEqual(receipt['label'], command)
                    self.assertEqual((start['world']['turn'], finish['world']['turn']), (first, last))
                    self.assertEqual(finish['work_tile']['items'] & mask, improved)
                    self.assertEqual((finish['worker']['order'], finish['worker']['work']), (0, 0))
            second, = [point for point in case['trace'] if point['phase'] == 'terraform-1']
            previous = case['trace'][case['trace'].index(second) - 1]
            self.assertIn('header-5', {row['id'] for row in previous['locations']['elements']})
            self.assertEqual(second['action']['control'], 'header-5')

    def test_fungus_removal_resumes_after_the_actual_same_year_interlude(self):
        output = self.results['classic-former-land-fungus']
        planting, removal = output['commands']
        points = trace_by_phase(output)
        planted = points[planting['finish']]
        final = points[removal['finish']]
        self.assertEqual((planted['world']['turn'], final['world']['turn']), (7, 13))
        self.assertEqual((planted['work_tile']['items'], final['work_tile']['items']), (0x101022, 0x101002))
        interlude = [point for point in output['trace'] if point['phase'].startswith('year-2110-')]
        self.assertEqual([point['action']['control'] for point in interlude],
                         ['turn-complete', 'interlude-ok', 'interlude-story'])
        self.assertEqual([(point['modal'], point['worker']['order'], point['worker']['work']) for point in interlude],
                         [(1, 14, 4), (1, 14, 4), (0, 14, 6)])
        self.assertTrue(all(point['work_tile']['items'] == 0x101022 for point in interlude))

    def test_classic_compound_matches_observed_expansion_work_and_improvements(self):
        for suffix, old_file, old_case, old_start, old_last, bits in (
            ('farm-solar-road', 'smacx-gog-2.0-gaian-compound-former.json', 'gaian-former-farm-solar-road-arid',
             'compound-assigned', 'year-2110', 0x8044),
            ('farm-mine-road', 'smacx-gog-2.0-gaian-former-aquifer-and-mine.json', 'gaian-former-farm-mine-road',
             'assigned', 'year-2114', 0x8014),
        ):
            with self.subTest(suffix=suffix):
                classic = self.results[f'classic-former-{suffix}']
                current, = classic['commands']
                expansion = one_output(ROOT / 'observations' / old_file, old_case)
                legacy = []
                for prior in expansion['trace']:
                    actor = prior.get('worker') or next(unit for unit in prior['world']['units'] if unit['runtime_id'] == 7)
                    legacy.append(dict(prior, normalized_worker=actor))
                actual = work_timeline(classic['trace'], current['start'], current['finish'], 'worker', 'order',
                                       lambda stage: stage['work_tile'], bits)
                expected = work_timeline(legacy, old_start, old_last, 'normalized_worker', 'order_code',
                                         lambda stage: next(t for t in stage['tiles'] if [t['x'], t['y']] == [20, 68]), bits)
                self.assertEqual(actual, expected)

    def test_original_classic_pointer_locations_link_to_the_preceding_controls(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch) / 'state_trace' / 'observations'
            directory.mkdir(parents=True)
            for group in CAPTURE_GROUPS:
                file = source_path(group)
                (directory / file.name).symlink_to(file)
            indexed = list(locations(Path(scratch), ('point', 'rectangle')))
        by_pointer = {(entry['source'], entry['pointer']): entry for entry in indexed}
        clicks = [entry for entry in indexed if entry['pointer'].endswith('/action/input_viewport_point')]
        expected = sum('input_viewport_point' in stage.get('action', {}) for result in self.results.values()
                       for stage in result['trace'])
        self.assertEqual(len(clicks), expected)
        self.assertEqual({entry['edition'] for entry in indexed}, {'classic'})
        for click in clicks:
            control = by_pointer[click['source'], click['control_pointer']]
            self.assertEqual((click['case'], click['checkpoint']), (control['case'], control['checkpoint']))
            self.assertEqual((control['space'], control['viewport_size']), (VIEWPORT_SPACE, [1024, 768]))
            x, y = click['point']
            left, top, right, bottom = control['bounds']
            self.assertTrue(left <= x < right and top <= y < bottom)
