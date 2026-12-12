"""Small synchronous client for a locally running Ollama instance."""

from __future__ import annotations

import hashlib
import json
import math
import re
from typing import Any

import httpx
from fastapi import HTTPException

from knowledge_agent.core.config import get_settings

_STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "how", "i",
    "in", "is", "it", "of", "on", "or", "that", "the", "this", "to", "was", "what",
    "when", "where", "which", "who", "why", "with", "would", "you",
}


def _feature_embedding(text: str, dimensions: int) -> list[float]:
    """Build stable lexical features for hosted search without sending text to a model."""
    tokens = re.findall(r"[a-z0-9]{2,}", text.casefold())
    features = tokens + [
        f"{left}_{right}" for left, right in zip(tokens, tokens[1:], strict=False)
    ]
    vector = [0.0] * dimensions
    for feature in features:
        digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
        index = int.from_bytes(digest[:4], "little") % dimensions
        vector[index] += 1.0 if digest[4] & 1 else -1.0
    norm = math.sqrt(sum(value * value for value in vector))
    return [value / norm for value in vector] if norm else vector


def _extractive_claims(question: str, evidence: list[dict[str, str]]) -> dict[str, Any]:
    """Return only exact evidence sentences ranked by query-term overlap."""
    terms = set(re.findall(r"[a-z0-9]{2,}", question.casefold())) - _STOP_WORDS
    matches: list[tuple[float, int, int, str, str]] = []
    for source_order, source in enumerate(evidence):
        for sentence_order, match in enumerate(re.finditer(r"[^.!?]+(?:[.!?]+|$)", source["text"])):
            sentence = match.group().strip()
            words = set(re.findall(r"[a-z0-9]{2,}", sentence.casefold()))
            overlap = len(terms & words)
            if not sentence or not overlap:
                continue
            score = overlap / math.sqrt(max(len(words), 1))
            matches.append((score, source_order, sentence_order, sentence, source["source_id"]))
    matches.sort(key=lambda item: (-item[0], item[1], item[2]))
    claims = [
        {"text": sentence, "source_ids": [source_id]}
        for _score, _source_order, _sentence_order, sentence, source_id in matches[:5]
    ]
    return {"claims": claims, "insufficient_evidence": not claims}


class OllamaClient:
    def __init__(self) -> None:
        settings = get_settings()
        self.base_url = settings.ollama_base_url.rstrip("/")
        self.chat_model = settings.ollama_chat_model
        self.embedding_model = settings.ollama_embedding_model
        self.embedding_dimensions = settings.embedding_dimensions
        self.backend = settings.ai_backend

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
        if self.backend == "extractive":
            return [_feature_embedding(text, self.embedding_dimensions) for text in texts]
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
        if self.backend == "extractive":
            return _extractive_claims(question, evidence)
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
