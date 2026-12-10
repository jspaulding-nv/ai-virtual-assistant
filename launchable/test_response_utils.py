import unittest
from types import SimpleNamespace

from src.agent.response_utils import completed_answer


class CompletedAnswerTests(unittest.TestCase):
    def test_completed_model_answer_when_no_tokens_were_streamed(self):
        event = {"event": "on_chat_model_end", "tags": ["should_stream"],
                 "data": {"output": SimpleNamespace(type="ai", content="Visible answer", tool_calls=[])}}
        self.assertEqual(completed_answer(event), "Visible answer")

    def test_final_graph_state_answer(self):
        event = {"event": "on_chain_end", "parent_ids": [], "data": {"output": {
            "messages": [{"role": "user", "content": "Hi"}, {"role": "assistant", "content": "Hello"}]}}}
        self.assertEqual(completed_answer(event), "Hello")

    def test_internal_or_reasoning_only_output_is_not_a_public_answer(self):
        for tags, message in [([], {"role": "assistant", "content": "Internal routing"}),
                              (["should_stream"], {"role": "assistant", "content": "", "reasoning_content": "Private"}),
                              (["should_stream"], {"role": "assistant", "content": " ", "tool_calls": [{"name": "tool"}]})]:
            with self.subTest(message=message):
                self.assertEqual(completed_answer({"event": "on_chat_model_end", "tags": tags,
                                                  "data": {"output": message}}), "")

    def test_text_blocks_exclude_reasoning(self):
        event = {"event": "on_chat_model_end", "tags": ["should_stream"], "data": {"output": {
            "role": "assistant", "content": [{"type": "reasoning", "text": "Private"},
                                                {"type": "text", "text": "Public answer"}]}}}
        self.assertEqual(completed_answer(event), "Public answer")
