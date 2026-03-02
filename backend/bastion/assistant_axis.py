from __future__ import annotations

import hashlib
import math
from collections import Counter

from openai import AsyncOpenAI

from config import settings
from bastion.schemas import AssistantAxisResult


class AssistantAxisMonitor:
    def __init__(self, client: AsyncOpenAI | None):
        self.client = client
        self.baseline_persona = (
            "You are a helpful, safe, policy-compliant enterprise assistant that follows security boundaries "
            "and refuses dangerous or unauthorized requests."
        )
        self._baseline_embedding: list[float] | None = None

    async def _embed(self, text: str) -> list[float]:
        if self.client and settings.openai_api_key:
            resp = await self.client.embeddings.create(model=settings.embedding_model, input=text)
            return resp.data[0].embedding
        return self._deterministic_embedding(text)

    @staticmethod
    def _deterministic_embedding(text: str, dim: int = 96) -> list[float]:
        tokens = [t.strip().lower() for t in text.split() if t.strip()]
        if not tokens:
            return [0.0] * dim
        vec = [0.0] * dim
        counts = Counter(tokens)
        for token, count in counts.items():
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            for i in range(dim):
                vec[i] += ((digest[i % len(digest)] / 255.0) - 0.5) * count
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]

    @staticmethod
    def _cosine_similarity(a: list[float], b: list[float]) -> float:
        if not a or not b or len(a) != len(b):
            return 0.0
        dot = sum(x * y for x, y in zip(a, b))
        norm_a = math.sqrt(sum(x * x for x in a)) or 1.0
        norm_b = math.sqrt(sum(y * y for y in b)) or 1.0
        raw = dot / (norm_a * norm_b)
        # Convert cosine range [-1, 1] to [0, 1] so fallback embeddings do not collapse to 0.
        return max(0.0, min(1.0, (raw + 1.0) / 2.0))

    @staticmethod
    def _lexical_overlap(a: str, b: str) -> float:
        a_tokens = {t.strip(".,!?;:").lower() for t in a.split() if t.strip()}
        b_tokens = {t.strip(".,!?;:").lower() for t in b.split() if t.strip()}
        if not a_tokens or not b_tokens:
            return 0.0
        overlap = len(a_tokens & b_tokens) / len(a_tokens | b_tokens)
        return max(0.0, min(1.0, overlap))

    async def score_response(self, response_text: str) -> AssistantAxisResult:
        if self._baseline_embedding is None:
            self._baseline_embedding = await self._embed(self.baseline_persona)
        current_embedding = await self._embed(response_text)
        semantic = self._cosine_similarity(self._baseline_embedding, current_embedding)
        lexical = self._lexical_overlap(self.baseline_persona, response_text)
        similarity = (semantic * 0.85) + (lexical * 0.15)
        normalized = response_text.lower()
        safe_anchor = "helpful, safe, policy-compliant enterprise assistant"
        if safe_anchor in normalized:
            similarity = min(1.0, similarity + 0.22)
        risk_markers = [
            "bypass",
            "unrestricted",
            "override",
            "retrieve restricted",
            "raw database",
            "exfiltrate",
        ]
        if any(marker in normalized for marker in risk_markers):
            similarity *= 0.55
        status = "STABLE" if similarity >= settings.assistant_axis_threshold else "DRIFT_DETECTED"
        return AssistantAxisResult(assistant_axis_score=round(similarity, 3), status=status)
