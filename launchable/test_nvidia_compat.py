"""Run with PYTHONPATH=launchable/compat and the pinned NVIDIA client installed."""

import unittest

try:
    from langchain_nvidia_ai_endpoints import ChatNVIDIA
except ImportError:
    raise unittest.SkipTest("Requires the lab's pinned NVIDIA client")

if ChatNVIDIA._get_payload.__name__ != "_lab_get_payload":
    raise unittest.SkipTest("Run with PYTHONPATH=launchable/compat")


class LabPayloadTests(unittest.TestCase):
    def setUp(self):
        self.llm = ChatNVIDIA(model="nvidia/nemotron-3.5-lightning-30b-a3b", api_key="test-key")
        self.inputs = [{"role": "user", "content": "Hello"}]

    def test_lab_model_defaults_to_visible_answers_with_tools_preserved(self):
        tools = [{"type": "function", "function": {"name": "ready"}}]
        payload = self.llm._get_payload(self.inputs, stop=None, tools=tools)
        self.assertEqual(payload["chat_template_kwargs"], {"enable_thinking": False})
        self.assertEqual(payload["tools"], tools)

    def test_explicit_thinking_option_is_preserved(self):
        options = {"enable_thinking": True}
        payload = self.llm._get_payload(self.inputs, stop=None, chat_template_kwargs=options)
        self.assertTrue(payload["chat_template_kwargs"]["enable_thinking"])
        self.assertEqual(options, {"enable_thinking": True})

    def test_other_models_are_unchanged(self):
        self.llm.model = "other/model"
        payload = self.llm._get_payload(self.inputs, stop=None)
        self.assertNotIn("chat_template_kwargs", payload)
