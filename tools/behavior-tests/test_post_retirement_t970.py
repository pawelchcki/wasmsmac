"""Asset-free checks for the original T960–T970 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from state_trace import post_retirement_t970_extract as trace
from state_trace.original_route_locations import FOLLOW_ON_DIRECTORY, post_retirement_campaign_locations


ARCHIVE = Path(__file__).parent / FOLLOW_ON_DIRECTORY / 'citizen-gaian-my3071.json'
ARCHIVE_SHA256 = '2da221ece3f646bff8e31112198883cae5f1e2f7a8ebdc76af2041ac7922f7ae'


class OriginalT970Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.encoded = ARCHIVE.read_bytes()
        cls.document = json.loads(cls.encoded)
        cls.stages = {stage['id']: stage for stage in cls.document['route']}
        cls.worlds = cls.document['worlds']
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            path = directory / FOLLOW_ON_DIRECTORY / ARCHIVE.name
            path.parent.mkdir(parents=True)
            path.symlink_to(ARCHIVE.resolve())
            cls.locations = list(post_retirement_campaign_locations(directory, ('rectangle', 'point')))

    def test_journal_and_seam(self):
        self.assertEqual(len(trace.INPUTS), 51)
        self.assertEqual(len({entry['index'] for entry in trace.INPUTS}), 51)
        self.assertEqual([a['native_year'] for a in trace.INPUTS if a['action'] == 'turn-complete'],
                         list(range(3061, 3071)))
        self.assertNotIn(3140, {a['index'] for a in trace.INPUTS})
        self.assertEqual(len(trace.ORDER), len(set(trace.ORDER)))
        self.assertEqual(trace.NAMED[trace.FINAL], (971, 0, 40, 513))
        self.assertNotIn('MY3067', trace.MARKET_READS)
        self.assertIn(trace.MARKETS[2], trace.MARKET_READS)

    def test_exception_requires_exact_sealed_stage_and_tuple(self):
        digest, _ = trace.EXCEPTION_SOURCES['MY3067']
        rows = [{'runtime_id': slot, 'owner': 2, 'x': x, 'y': y, 'population': pop,
                 'specialists': spec, 'worked_mask': mask, 'workers': None}
                for slot, (x, y, pop, spec, mask) in trace.EXCEPTION_TUPLES.items()]
        native = {'turn': 967, 'bases': rows}
        trace.validate_workers('MY3067', digest, native)
        with self.assertRaisesRegex(ValueError, 'exception row'):
            trace.validate_workers(trace.MARKETS[2], digest, native)
        with self.assertRaisesRegex(ValueError, 'exception source'):
            trace.validate_workers('MY3067', '0' * 64, native)
        modified = deepcopy(native)
        modified['bases'][0]['worked_mask'] += 1
        with self.assertRaisesRegex(ValueError, 'exception row'):
            trace.validate_workers('MY3067', digest, modified)
        self.assertEqual(trace.EXCEPTION_SOURCES[trace.NESSUS_3068][1], (27,))

    def test_owner_only_directory(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / 'shared'
            path.mkdir()
            path.chmod(0o755)
            with self.assertRaisesRegex(ValueError, 'owner-only'):
                trace.project(path)

    def test_exact_owner_normalized_archive(self):
        self.assertEqual(sha256(self.encoded).hexdigest(), ARCHIVE_SHA256)
        self.assertEqual(self.encoded, (json.dumps(self.document, indent=2) + '\n').encode())
        trace.validate(self.document)
        self.assertEqual((len(self.stages), len(self.worlds)), (54, 39))
        self.assertEqual(sum(len(s['paint']) for s in self.stages.values()), 135)
        final = self.worlds[self.stages[trace.FINAL]['world']]['native']
        self.assertEqual((len(final['players']), len(final['bases']), len(final['units'])), (7, 40, 513))

    def test_all_physical_inputs_and_bound_original_controls(self):
        locations = {row['pointer']: row for row in self.locations}
        journal = [row for row in self.locations if row['pointer'].startswith('/original_inputs/')]
        self.assertEqual([row['point'] for row in journal], [entry['point'] for entry in trace.INPUTS])
        self.assertEqual(sum('control_pointer' in row for row in journal), 19)
        recovered = locations['/recovered_input/point']
        manual = locations['/manual_save_input/point']
        budget = [row for row in self.locations if row['pointer'].startswith('/audit/budget/')]
        self.assertEqual([row['point'] for row in budget], [[60, 539], [27, 375], [260, 530], [124, 622], [636, 520]])
        self.assertEqual((recovered['point'], recovered['after_checkpoint']), ([511, 432], trace.OUTBREAK))
        self.assertEqual(recovered['source_receipt_sha256'], self.document['recovered_input']['source']['sha256'])
        self.assertEqual((manual['point'], manual['checkpoint']), ([437, 512], 'save-970-named'))
        self.assertEqual(manual['source_receipt_sha256'], self.document['manual_save_input']['source_sha256'])
        self.assertEqual(budget[-1]['checkpoint'], trace.BUDGETS[1][1])
        linked = [row for row in (*journal, recovered, manual, *budget) if 'control_pointer' in row]
        self.assertEqual(len(linked), 22)
        for entry in linked:
            control = locations[entry['control_pointer']]
            self.assertEqual(control['checkpoint'], entry['checkpoint'])
            self.assertTrue(trace.inside(entry['point'], control['bounds']))
        transports = [row for row in journal if row.get('after_checkpoint')]
        evidence = self.document['journal_transport_witnesses']
        self.assertEqual([(row['point'], row['checkpoint'], row['after_checkpoint'], row['source_receipt_sha256'])
                          for row in transports], [(e['point'], e['before'], e['after'], e['source']['sha256'])
                                                   for e in evidence])

    def test_original_hq_budget_facility_and_workforce_sites(self):
        hq = [row for row in self.locations if '/original_installed_headquarters/' in row['pointer']]
        self.assertEqual(len(hq), 34)
        self.assertEqual({(tuple(row['point']), row['actor']['native_slot']) for row in hq}, {((1, 3), 0), ((0, 38), 38)})
        self.assertTrue(all(row['source_receipt_sha256'] == self.stages[row['checkpoint']]['source']['market-campaign_sha256']
                            for row in hq))
        banks = [row for row in self.locations if '/budget_witness/' in row['pointer']]
        self.assertEqual([row['point'] for row in banks], [[0, 38], [4, 38]] * 2)
        facilities = [row for row in self.locations if '/city_facility_witnesses/' in row['pointer']]
        self.assertEqual(len(facilities), 24)
        self.assertEqual([(row['point'], row['actor']['native_slot']) for row in facilities if row['facility_id'] == 19],
                         [([4, 38], 39)] * 2)
        affected = [row for row in self.locations if '/strict_refusals/' in row['pointer']]
        self.assertEqual(len(affected), 18)
        self.assertEqual({(tuple(row['point']), row['actor']['native_slot'], row['population'], row['specialists'])
                          for row in affected}, {((23, 1), 14, 7, 8), ((19, 5), 20, 6, 7), ((13, 1), 27, 6, 8)})
        sites = [row for row in self.locations if '/exact_affected_native_rows/' in row['pointer']]
        self.assertEqual([(row['point'], row['label']) for row in sites], [
            ([23, 1], "Chairman's Burrow"), ([19, 5], "The Leader's Horde"), ([13, 1], 'Huddling of the People')])
        deltas = [row for row in self.locations if '/observed_population_deltas/' in row['pointer']]
        source = self.document['audit']['epidemic']
        self.assertEqual([(r['point'], r['population_before'], r['population_pending']) for r in deltas],
                         [(r['tile'], r['before'], r['pending']) for r in source['observed_population_deltas']])
        self.assertEqual(len(deltas), 8)
        self.assertTrue(all(row['checkpoint'] == trace.OUTBREAK and row['source_receipt_sha256'] ==
                            source['source_sha256'] for row in sites + deltas))
        self.assertEqual(len([row for row in self.locations if '/city_witness/' in row['pointer']]), 10)
        self.assertEqual(len([row for row in self.locations if '/original_builders/' in row['pointer']]), 14)

    def test_wrong_market_year_and_misbound_transport_are_rejected(self):
        old = self.stages[trace.MARKETS[0]]
        wrong_market = self.stages | {trace.MARKETS[0]: old | {'displayed_market_deadline_year': 3053}}
        with self.assertRaisesRegex(ValueError, 'Market notice paint or due date'):
            trace.validate_market(wrong_market, self.worlds, self.document['audit']['market'])
        transports = [self.document['recovered_input'], *self.document['journal_transport_witnesses']]
        wrong_transport = [transports[0] | {'after': 'MY3067'}, *transports[1:]]
        with self.assertRaisesRegex(ValueError, 'transport or control'):
            trace.validate_epidemic(self.stages, self.worlds, self.document['audit']['epidemic'], wrong_transport, trace.INPUTS)


if __name__ == '__main__':
    unittest.main()
