"""Offline checks for preflight failures that should block lab deployment."""

import io
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

import check_endpoints as preflight


class EndpointChecks(unittest.TestCase):
    def setUp(self):
        self.settings = {
            "NVIDIA_API_KEY": "test-secret",
            "APP_LLM_MODELNAME": "test/chat",
            "APP_EMBEDDINGS_MODELNAME": "test/embed",
            "APP_EMBEDDINGS_DIMENSIONS": "2",
            "APP_RANKING_MODELNAME": "test/rerank",
        }
        self.responses = [
            {"choices": [{"message": {"tool_calls": [{"function": {"name": "lab_ready"}}]}}]},
            {"choices": [{"message": {"content": "Lab ready."}}]},
            {"data": [{"embedding": [0.1, 0.2]}]},
            {"data": [{"embedding": [0.3, 0.4]}]},
            {"rankings": [{"index": 0, "logit": 1.0}]},
        ]

    @patch("sys.stdout", new_callable=io.StringIO)
    def test_checks_query_passage_and_separate_reranking_endpoint(self, output):
        with patch.object(preflight, "post", side_effect=self.responses) as post:
            preflight.check_endpoints(self.settings)
        self.assertEqual(post.call_args_list[2].args[1]["input_type"], "query")
        self.assertEqual(post.call_args_list[3].args[1]["input_type"], "passage")
        self.assertEqual(post.call_args_list[4].args[0],
                         "https://ai.api.nvidia.com/v1/retrieval/test/rerank/reranking")
        self.assertNotIn("test-secret", output.getvalue())

    def test_embedding_dimension_mismatch_blocks_deployment(self):
        self.responses[2] = {"data": [{"embedding": [0.1]}]}
        with patch.object(preflight, "post", side_effect=self.responses), patch("sys.stdout", io.StringIO()):
            with self.assertRaisesRegex(RuntimeError, "Expected 2 finite"):
                preflight.check_endpoints(self.settings)

    def test_missing_tool_call_blocks_deployment(self):
        self.responses[0] = {"choices": [{"message": {"content": "Ready"}}]}
        with patch.object(preflight, "post", side_effect=self.responses), patch("sys.stdout", io.StringIO()):
            with self.assertRaisesRegex(RuntimeError, "required tool call"):
                preflight.check_endpoints(self.settings)

    def test_empty_ranking_skips_reranker(self):
        self.settings["APP_RANKING_MODELNAME"] = ""
        with patch.object(preflight, "post", side_effect=self.responses) as post, patch("sys.stdout", io.StringIO()):
            preflight.check_endpoints(self.settings)
        self.assertEqual(post.call_count, 4)

    def test_reasoning_only_completion_blocks_deployment(self):
        self.responses[1] = {"choices": [{"message": {"content": None, "reasoning_content": "Private"}}]}
        with patch.object(preflight, "post", side_effect=self.responses), patch("sys.stdout", io.StringIO()):
            with self.assertRaisesRegex(RuntimeError, "no visible answer"):
                preflight.check_endpoints(self.settings)

    def test_http_errors_are_actionable_and_do_not_expose_provider_body(self):
        error = HTTPError("https://example.com", 401, "Unauthorized", {}, io.BytesIO(b"test-secret"))
        with patch.object(preflight, "urlopen", side_effect=error):
            with self.assertRaisesRegex(RuntimeError, r"HTTP 401\. Check NVIDIA_API_KEY\.") as caught:
                preflight.post("https://example.com", {}, "test-secret")
        self.assertNotIn("test-secret", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
