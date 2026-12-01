"""Asset-free checks of the denial recorder request and boundary guards."""

from copy import deepcopy
from pathlib import Path
from unittest import TestCase

from compare import read_json, validate_observations
from protocol import ProtocolError, probe_request, validate_response
from ui import crossfire_drone_riot_staple_denial_contract as contract
from ui import crossfire_drone_riot_staple_denial_original as recorder


class CrossfireDroneRiotStapleDenialTests(TestCase):
    def test_exact_fresh_original_riot_and_unchanged_denial(self):
        suite = read_json(contract.CASES)
        archive = Path(__file__).with_name('ui') / 'observations/smacx-gog-2.0-crossfire-drone-riot-staple-denial.json'
        record = read_json(archive)
        self.assertEqual(record['repeat'], 2)
        output, = validate_observations(record, suite).values()
        self.assertEqual((output['space'], output['size']), ('viewport-pixels-top-left', [1024, 768]))
        contract.validate_output(output)
        trace = output['trace']
        self.assertEqual([(row['native']['world']['turn'], row['native']['modal_state']) for row in trace],
                         [(1, 0), (1, 0), (1, 1), (1, 1), (2, 1), (2, 1), (2, 0), (2, 0), (2, 1), (2, 0)])
        self.assertEqual([row['native']['world']['bases'][0]['raw_nutrients'] for row in trace],
                         [-1, 20, 20, 20, 6, 6, 6, 6, 6, 6])
        riot = next(row for row in trace if row['id'] == 'drone-riot')
        self.assertIn("DRONE RIOTS AT GAIA'S LANDING! NON-ESSENTIAL BASE FUNCTIONS", riot['paint']['matched_text'])
        for index, identity, bounds in ((5, 'ok', [182, 422, 840, 442]),
                                        (7, 'tooltip', [683, 614, 780, 628]),
                                        (8, 'ok', [182, 454, 840, 474])):
            location, = [item for item in trace[index]['locations'] if item['id'] == identity]
            self.assertEqual(location['bounds'], bounds)
        edited = deepcopy(output)
        edited['trace'][-1]['native']['world']['bases'][0]['raw_nutrients'] = 7
        with self.assertRaisesRegex(ProtocolError, 'Denial or dismissal changed the world census'):
            contract.validate_output(edited)

    def test_exact_record_request_and_result_envelope(self):
        suite = read_json(contract.CASES)
        request = probe_request(suite)
        case = contract.validate_request(request, suite)
        response = {"version": 1, "implementation": {"name": "synthetic protocol test", "kind": "test"},
                    "results": [{"id": case["id"], "status": "unsupported", "reason": "No original executed"}]}
        self.assertIn(case["id"], validate_response(response, request))
        request["cases"][0]["input"] = dict(case["input"], reserve=19)
        with self.assertRaises(ProtocolError):
            contract.validate_request(request, read_json(contract.CASES))

    def test_phase_requires_ready_holder_changed_stock_and_measured_target(self):
        native = {
            "world": {"turn": 1, "map": {"width": 40, "height": 80},
                      "players": [{"id": value} for value in range(1, 8)],
                      "bases": [{"owner": 1, "runtime_id": 0, "x": 19, "y": 67, "population": 8,
                                 "raw_nutrients": 20}]},
            "garrison": [], "editor": {"active": False, "used": True},
            "workshop_open": False, "modal_state": 0,
            "map_selection": {"mode": 0, "unit_runtime_id": 7},
            "social": {"1": {"ratings": [0, 2, 0, 0, -1, -1, 0, 1, 0, 0, 0]}},
        }
        row = dict(id="turn-ready", native=native, viewport_size=[1024, 768],
                   locations=[{"id": "turn", "bounds": [785, 572, 1013, 598]}],
                   controls=[{"target": "turn", "point": [890, 584]}],
                   paint={"food": {"before": -1, "after": 20, "requested": 20,
                                   "intake": 10, "consumption": 16, "net": -6,
                                   "psych": {"inhabitants": ["worker"] * 6 + ["drone"] * 2}}})
        contract.validate_phase(row)
        for field in ("turn", "modal", "holder", "reserve", "bounds", "miss"):
            with self.subTest(field=field), self.assertRaises(ProtocolError):
                bad = deepcopy(row)
                if field == "turn":
                    bad["native"]["world"]["turn"] = 2
                elif field == "modal":
                    bad["native"]["modal_state"] = 1
                elif field == "holder":
                    bad["native"]["map_selection"]["unit_runtime_id"] = -1
                elif field == "reserve":
                    bad["paint"]["food"]["before"] = 20
                elif field == "bounds":
                    bad["locations"][0]["bounds"][2] = 1025
                else:
                    bad["locations"][0]["bounds"][2] = 890
                contract.validate_phase(bad)

    def test_text_punctuation_and_exact_same_form_pixel_fallback(self):
        from PIL import Image

        self.assertTrue(recorder.has_text("Gaia’s Landing! Non-essential", "GAIA'S LANDING NON-ESSENTIAL"))
        self.assertFalse(recorder.has_text("NERVE STAPLE", "NERVE STAPLING"))
        image = Image.new("RGB", tuple(contract.SIZE))
        self.assertFalse(recorder.same_form_digits(image, image.copy()))
        image.putpixel(recorder.FIELD[:2], (255, 255, 255))
        self.assertTrue(recorder.same_form_digits(image, image.copy()))
        other = image.copy()
        other.putpixel((recorder.FIELD[0] + 1, recorder.FIELD[1]), (255, 255, 255))
        self.assertFalse(recorder.same_form_digits(image, other))
