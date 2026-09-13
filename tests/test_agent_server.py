import unittest

from agent_server import (
    build_branch_grade_matrix,
    build_branch_plan_payload,
    build_health_payload,
    build_next_target_payload,
)


class AgentServerTests(unittest.TestCase):
    def test_health_payload_reports_ready(self):
        payload = build_health_payload()
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["service"], "xinocks-agent")
        self.assertEqual(payload["build_mode"], "deep")
        self.assertIn("timestamp", payload)

    def test_branch_plan_payload_exposes_adaptation_abilities(self):
        payload = build_branch_plan_payload()
        self.assertEqual(payload["concept"], "market-and-future-plan-variations")
        self.assertIn("adaptation_abilities", payload)
        self.assertIn("market_pressure_flow_scale", payload)
        self.assertIn("adaptive", payload["market_pressure_flow_scale"]["mode"])
        self.assertIn("user_choice_concept", payload)
        self.assertIn("guided", payload["user_choice_concept"]["default"])
        self.assertIn("user_choice_mode_for_all_choices", payload)
        self.assertIn("guided", payload["user_choice_mode_for_all_choices"]["default"])
        self.assertIn("fire_base_build_point", payload)
        self.assertTrue(payload["fire_base_build_point"]["for_user_desires"])
        self.assertIn("user_mode", payload)
        self.assertIn("guided", payload["user_mode"]["default"])
        self.assertIn("super_end_to_end_response", payload)
        self.assertIn("reasoning", payload["super_end_to_end_response"]["features"])
        self.assertIn("agi_build_feature", payload)
        self.assertEqual(payload["agi_build_feature"]["feature_grade"], "advanced")
        self.assertIn("tokenization_response", payload)
        self.assertTrue(payload["tokenization_response"]["when_needed"])
        self.assertIn("branch_ladder", payload)
        self.assertIn("model_version_grade", payload)
        self.assertEqual(payload["model_version_grade"]["current"], "0.4")
        self.assertEqual(payload["branch_ladder"][0]["name"], "foundation-core")
        self.assertEqual(payload["branch_ladder"][3]["name"], "build-model-grade")

    def test_branch_grade_matrix_tracks_next_build_target(self):
        matrix = build_branch_grade_matrix()
        self.assertEqual(matrix["current"], "0.4")
        self.assertEqual(matrix["next_target"], "0.5")
        self.assertIn("foundation-core", matrix["grade_map"])
        self.assertEqual(matrix["grade_map"]["build-model-grade"], "0.4")
        self.assertIn("build-experimental", matrix["grade_map"])

    def test_next_build_target_protects_foundation_and_gates_experiments(self):
        target = build_next_target_payload()
        self.assertEqual(target["branch"], "build-experimental")
        self.assertEqual(target["grade"], "0.5")
        workstreams = {item["name"]: item for item in target["workstreams"]}
        self.assertEqual(workstreams["market-foundation"]["status"], "protected")
        self.assertEqual(workstreams["experimental-builds"]["status"], "gated")
        self.assertIn("market tests remain green", target["acceptance_checks"])

    def test_branch_plan_payload_exposes_next_build_target(self):
        payload = build_branch_plan_payload()
        self.assertEqual(payload["next_build_target"]["grade"], "0.5")
        self.assertEqual(payload["next_build_target"]["branch"], "build-experimental")


if __name__ == "__main__":
    unittest.main()
