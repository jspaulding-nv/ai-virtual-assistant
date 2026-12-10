"""Adapt the lab's pinned NVIDIA client to the replacement hosted models.

Python loads this module via PYTHONPATH in model-consuming services. Public
model registration handles new endpoints; the narrow Lightning payload shim
sets the short-answer profile without rebuilding the existing GHCR images.
"""

from langchain_nvidia_ai_endpoints import ChatNVIDIA, Model, register_model

register_model(Model(
    id="nvidia/nemotron-3.5-lightning-30b-a3b",
    model_type="chat",
    client="ChatNVIDIA",
    supports_tools=True,
    endpoint="https://integrate.api.nvidia.com/v1/chat/completions",
))

# Version 0.3.18 has no constructor option for default chat_template_kwargs.
# Apply this only to the lab model, at the payload boundary shared by invoke,
# async invoke, streaming and tool-bound calls. Keep explicit caller options.
_original_get_payload = ChatNVIDIA._get_payload


def _lab_get_payload(self, inputs, **kwargs):
    if self.model == "nvidia/nemotron-3.5-lightning-30b-a3b":
        options = dict(kwargs.get("chat_template_kwargs") or {})
        options.setdefault("enable_thinking", False)
        kwargs["chat_template_kwargs"] = options
    return _original_get_payload(self, inputs, **kwargs)


ChatNVIDIA._get_payload = _lab_get_payload

register_model(Model(
    id="nvidia/nemotron-3.5-rerank-1b",
    model_type="ranking",
    client="NVIDIARerank",
    endpoint="https://ai.api.nvidia.com/v1/retrieval/nvidia/nemotron-3.5-rerank-1b/reranking",
))
