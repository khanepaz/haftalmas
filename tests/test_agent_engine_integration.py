# -*- coding: utf-8 -*-

import os
import sys
import copy
import unittest
from unittest import mock

# Add project root to Python path
PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from modules.ai_core import config_manager
from modules.ai_core import agent_engine
from modules.ai_core import llm_client


class AgentEngineIntegrationTest(unittest.TestCase):

    def test_agent_with_real_config_structure(self):

        # 1. Read actual project configuration
        real_config = config_manager.load_config()

        self.assertIsInstance(real_config, dict)
        self.assertIn("desktop", real_config)
        self.assertIn("bale", real_config)
        self.assertIn("providers", real_config)
        self.assertIn("agent", real_config)

        # 2. Create a temporary test configuration in memory
        test_config = copy.deepcopy(real_config)

        # Enable AI only for this test
        test_config["enabled"] = True

        # Assign temporary test provider/model
        test_config["desktop"]["provider_id"] = "test_provider"
        test_config["desktop"]["model"] = "test_model"

        # 3. Mock LLM response
        mock_response = {
            "success": True,
            "content": "Integration test successful",
            "provider": "test_provider",
            "model": "test_model"
        }

        with mock.patch.object(
            config_manager,
            "load_config",
            return_value=test_config
        ):

            with mock.patch.object(
                llm_client,
                "chat",
                return_value=mock_response
            ) as mocked_chat:

                # 4. Run Agent Engine
                result = agent_engine.run(
                    user_message="Integration test message",
                    channel="desktop"
                )

        # 5. Verify result
        self.assertTrue(result["success"])
        self.assertEqual(
            result["answer"],
            "Integration test successful"
        )

        self.assertEqual(
            result["provider"],
            "test_provider"
        )

        self.assertEqual(
            result["model"],
            "test_model"
        )

        # 6. Verify LLM was called correctly
        self.assertEqual(mocked_chat.call_count, 1)

        call_args = mocked_chat.call_args

        self.assertEqual(
            call_args[0][0],
            "test_provider"
        )

        self.assertEqual(
            call_args[1]["model"],
            "test_model"
        )

        # 7. Verify original configuration was not changed
        original_config = config_manager.load_config()

        self.assertFalse(original_config["enabled"])

        self.assertEqual(
            original_config["desktop"]["provider_id"],
            ""
        )

        self.assertEqual(
            original_config["desktop"]["model"],
            ""
        )

        print("AGENT ENGINE INTEGRATION TEST PASSED")


if __name__ == "__main__":
    unittest.main()