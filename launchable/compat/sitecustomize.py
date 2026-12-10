"""Register the hosted reranker missing from the lab's pinned NVIDIA client.

Python loads this module via PYTHONPATH in the unstructured retriever. Using
the client's public registration API lets existing GHCR images use the new
endpoint without a rebuild or changes to the installed package.
"""

from langchain_nvidia_ai_endpoints import Model, register_model

register_model(Model(
    id="nvidia/nemotron-3.5-rerank-1b",
    model_type="ranking",
    client="NVIDIARerank",
    endpoint="https://ai.api.nvidia.com/v1/retrieval/nvidia/nemotron-3.5-rerank-1b/reranking",
))
