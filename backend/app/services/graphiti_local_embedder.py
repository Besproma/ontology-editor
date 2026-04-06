import hashlib
import math
import re
from collections.abc import Iterable

from graphiti_core.embedder.client import EmbedderClient, EmbedderConfig


class GraphitiLocalEmbedder(EmbedderClient):
    def __init__(self, config: EmbedderConfig | None = None) -> None:
        self.config = config or EmbedderConfig()
        self.embedding_dim = int(self.config.embedding_dim)

    def _tokenize(self, text: str) -> list[str]:
        normalized = (text or "").strip().lower()
        if not normalized:
            return ["<empty>"]

        latin_tokens = re.findall(r"[a-z0-9_]+", normalized)
        cjk_chars = re.findall(r"[\u4e00-\u9fff]", normalized)
        tokens = latin_tokens + cjk_chars
        if not tokens:
            tokens = list(normalized)

        bigrams = [f"{tokens[i]}::{tokens[i + 1]}" for i in range(len(tokens) - 1)]
        return tokens + bigrams

    def _hash_text(self, text: str) -> list[float]:
        vector = [0.0] * self.embedding_dim
        for token in self._tokenize(text):
            digest = hashlib.md5(token.encode("utf-8")).digest()
            first_idx = int.from_bytes(digest[:4], "big") % self.embedding_dim
            second_idx = int.from_bytes(digest[4:8], "big") % self.embedding_dim
            first_sign = 1.0 if digest[8] % 2 == 0 else -1.0
            second_sign = 1.0 if digest[9] % 2 == 0 else -1.0
            vector[first_idx] += first_sign
            vector[second_idx] += second_sign * 0.5

        norm = math.sqrt(sum(value * value for value in vector)) or 1.0
        return [value / norm for value in vector]

    async def create(
        self, input_data: str | list[str] | Iterable[int] | Iterable[Iterable[int]]
    ) -> list[float]:
        if isinstance(input_data, str):
            return self._hash_text(input_data)
        if isinstance(input_data, list) and input_data and isinstance(input_data[0], str):
            return self._hash_text(" ".join(input_data))
        return self._hash_text(str(list(input_data)))

    async def create_batch(self, input_data_list: list[str]) -> list[list[float]]:
        return [self._hash_text(item) for item in input_data_list]
