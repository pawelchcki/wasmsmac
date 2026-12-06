"""Candidate contract validation and native parity for SMAX expansion and strategic AI modules."""

from copy import deepcopy
from pathlib import Path
import shlex
import sys
import unittest

import candidate_smax_ai
import compare
from protocol import ProtocolError


DIRECTORY = Path(__file__).resolve().parent

PRIMARY_SUITES = (
    ("cases/smax-expansion-alien.json", "observations/smacx-gog-2.0-smax-expansion-alien.json"),
    ("cases/smax-expansion-factions.json", "observations/smacx-gog-2.0-smax-expansion-factions.json"),
    ("cases/smax-expansion-native.json", "observations/smacx-gog-2.0-smax-expansion-native.json"),
    ("cases/smax-expansion-nexus.json", "observations/smacx-gog-2.0-smax-expansion-nexus.json"),
    ("cases/smax-expansion-projects.json", "observations/smacx-gog-2.0-smax-expansion-projects.json"),
    ("cases/ai-strategy-social.json", "observations/smacx-gog-2.0-ai-strategy-social.json"),
    ("cases/ai-strategy-production.json", "observations/smacx-gog-2.0-ai-strategy-production.json"),
    ("cases/ai-strategy-governor.json", "observations/smacx-gog-2.0-ai-strategy-governor.json"),
    ("cases/ai-strategy-diplomacy.json", "observations/smacx-gog-2.0-ai-strategy-diplomacy.json"),
    ("cases/ai-strategy-colony.json", "observations/smacx-gog-2.0-ai-strategy-colony.json"),
)


class CandidateSmaxAiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.examples = {}
        cls.sample_cases = {}
        cls.expected_outputs = {}
        for cases_rel, obs_rel in PRIMARY_SUITES:
            suite = compare.read_json(DIRECTORY / cases_rel)
            obs = compare.read_json(DIRECTORY / obs_rel)
            obs_map = {row["id"]: row["output"] for row in obs["observations"]}
            for case in suite["cases"]:
                alg = case["algorithm"]
                if alg not in cls.examples:
                    cls.examples[alg] = case["input"]
                samples = cls.sample_cases.setdefault(alg, [])
                if len(samples) < 3:
                    samples.append(case)
                    cls.expected_outputs[case["id"]] = obs_map[case["id"]]

    def test_all_17_algorithms_have_strict_input_support(self):
        self.assertEqual(set(self.examples), set(candidate_smax_ai.ALGORITHMS))
        for algorithm, data in self.examples.items():
            with self.subTest(algorithm=algorithm):
                self.assertTrue(candidate_smax_ai.encode_input(algorithm, data).endswith("\n"))
                extra = deepcopy(data)
                extra["unexpected"] = 0
                with self.assertRaises(ProtocolError):
                    candidate_smax_ai.encode_input(algorithm, extra)
                if algorithm != "ai_strategy.wants_to_attack.v1":
                    missing = deepcopy(data)
                    del missing[next(iter(missing))]
                    with self.assertRaises(ProtocolError):
                        candidate_smax_ai.encode_input(algorithm, missing)

    def test_integer_and_boolean_fields_reject_wrong_types(self):
        for algorithm, data in self.examples.items():
            for key, value in data.items():
                if type(value) is int:
                    for replacement in (False, True, float(value)):
                        changed = deepcopy(data)
                        changed[key] = replacement
                        with self.subTest(algorithm=algorithm, key=key, replacement=replacement):
                            with self.assertRaises(ProtocolError):
                                candidate_smax_ai.encode_input(algorithm, changed)
                elif type(value) is bool:
                    for replacement in (0, 1, "true"):
                        changed = deepcopy(data)
                        changed[key] = replacement
                        with self.subTest(algorithm=algorithm, key=key, replacement=replacement):
                            with self.assertRaises(ProtocolError):
                                candidate_smax_ai.encode_input(algorithm, changed)

    def test_invalid_enums_and_bounds_are_rejected(self):
        invalid = [
            ("smax.progenitor_generators_and_council.v1", "operation", "bogus"),
            ("smax.faction_rule_effects.v1", "operation", "bogus"),
            ("smax_expansion.native.v1", "operation", "bogus"),
            ("smax.manifold_nexus_roster.v1", "operation", "bogus"),
            ("smax.project_energy_and_redundancy.v1", "operation", "bogus"),
            ("ai.social_policy_recommendation.v1", "faction", 0),
            ("ai.social_policy_recommendation.v1", "faction", 8),
            ("ai.production_claimed.v1", "item", -1000),
            ("ai.production_retool_class.v1", "mode", -1),
            ("ai.production_facility_upkeep.v1", "faction", 0),
            ("ai.production_wants_prototype.v1", "faction", 8),
            ("ai.production_unit_choice.v1", "terrain", "mars"),
            ("ai.strategy_best_specialist.v1", "faction", 0),
            ("ai.strategy_base_yield.v1", "mode", "turbo"),
            ("ai.strategy_base_yield.v1", "background", "lava"),
            ("ai_strategy.wants_to_attack.v1", "actor_slot", 0),
            ("ai.strategy_colony_site.v1", "terrain", "lava"),
            ("ai.strategy_former_order.v1", "bonus", "gold"),
            ("ai_strategy.fleet_upgrade.v1", "difficulty", 9),
        ]
        for algorithm, key, value in invalid:
            changed = deepcopy(self.examples[algorithm])
            changed[key] = value
            with self.subTest(algorithm=algorithm, key=key, value=value):
                with self.assertRaises(ProtocolError):
                    candidate_smax_ai.encode_input(algorithm, changed)

    def test_unknown_contract_remains_unsupported_without_building(self):
        request = {
            "version": 1,
            "cases": [{"id": "unknown-1", "algorithm": "unknown.smax_ai.v1", "input": {}}],
        }
        command = shlex.join([sys.executable, str(DIRECTORY / "candidate_smax_ai.py"), "--target", "native"])
        response = compare.run_probe(command, request)
        self.assertEqual(response["results"][0]["status"], "unsupported")

    def test_native_parity_and_state_reset_across_all_17_algorithms(self):
        batch = []
        for alg in candidate_smax_ai.ALGORITHMS:
            batch.extend(self.sample_cases[alg])
        # Repeat the first case of each algorithm at the end to verify state reset between cases.
        for alg in candidate_smax_ai.ALGORITHMS:
            batch.append(self.sample_cases[alg][0])
        outputs = candidate_smax_ai.run_cases(batch, "native")
        self.assertEqual(len(outputs), len(batch))
        for case, actual in zip(batch, outputs):
            with self.subTest(case_id=case["id"], algorithm=case["algorithm"]):
                self.assertEqual(actual, self.expected_outputs[case["id"]])


if __name__ == "__main__":
    unittest.main()
