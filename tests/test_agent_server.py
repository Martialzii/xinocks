import unittest

from agent_server import build_branch_plan_payload, build_health_payload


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


if __name__ == "__main__":
    unittest.main()
