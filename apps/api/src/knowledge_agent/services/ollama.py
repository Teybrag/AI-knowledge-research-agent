"""Small synchronous client for a locally running Ollama instance."""

from __future__ import annotations

import json
from typing import Any

import httpx
from fastapi import HTTPException

from knowledge_agent.core.config import get_settings


class OllamaClient:
    def __init__(self) -> None:
        settings = get_settings()
        self.base_url = settings.ollama_base_url.rstrip("/")
        self.chat_model = settings.ollama_chat_model
        self.embedding_model = settings.ollama_embedding_model
        self.embedding_dimensions = settings.embedding_dimensions

    def _post(self, endpoint: str, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            response = httpx.post(f"{self.base_url}/api/{endpoint}", json=payload, timeout=120)
            response.raise_for_status()
            return response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise HTTPException(
                status_code=503,
                detail=(
                    "The local AI service is unavailable. Start Ollama and pull "
                    "the configured models."
                ),
            ) from exc

    def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        payload = self._post("embed", {"model": self.embedding_model, "input": texts})
        vectors = payload.get("embeddings")
        if not isinstance(vectors, list) or len(vectors) != len(texts):
            raise HTTPException(
                status_code=502, detail="The embedding service returned an invalid response."
            )
        result: list[list[float]] = []
        for vector in vectors:
            if not isinstance(vector, list) or len(vector) != self.embedding_dimensions:
                raise HTTPException(
                    status_code=502,
                    detail=(
                        f"Expected {self.embedding_dimensions}-dimension embeddings from Ollama."
                    ),
                )
            result.append([float(value) for value in vector])
        return result

    def answer(self, question: str, evidence: list[dict[str, str]]) -> dict[str, Any]:
        schema = {
            "type": "object",
            "properties": {
                "claims": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "text": {"type": "string"},
                            "source_ids": {"type": "array", "items": {"type": "string"}},
                        },
                        "required": ["text", "source_ids"],
                    },
                },
                "insufficient_evidence": {"type": "boolean"},
            },
            "required": ["claims", "insufficient_evidence"],
        }
        prompt = (
            "Answer only from supplied document evidence. Do not use outside knowledge. "
            "If evidence is insufficient, say so and set insufficient_evidence true. "
            "Return short factual claims separately and attach every supporting source_id "
            "to each claim. Leave out any claim without direct evidence. Never invent IDs. "
            "Return only JSON matching the requested schema.\n\n"
            f"Question: {question}\nEvidence: {json.dumps(evidence, ensure_ascii=False)}"
        )
        payload = self._post(
            "chat",
            {
                "model": self.chat_model,
                "stream": False,
                "format": schema,
                "options": {"temperature": 0},
                "messages": [{"role": "user", "content": prompt}],
            },
        )
        try:
            content = payload["message"]["content"]
            result = json.loads(content)
            if not isinstance(result, dict):
                raise ValueError("Expected object")
            return result
        except (KeyError, TypeError, ValueError) as exc:
            raise HTTPException(
                status_code=502, detail="The local AI returned an invalid answer."
            ) from exc
