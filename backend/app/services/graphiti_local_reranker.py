import re

from graphiti_core.cross_encoder.client import CrossEncoderClient


class GraphitiLocalReranker(CrossEncoderClient):
    def _tokenize(self, text: str) -> set[str]:
        normalized = (text or "").strip().lower()
        if not normalized:
            return set()
        latin_tokens = set(re.findall(r"[a-z0-9_]+", normalized))
        cjk_chars = set(re.findall(r"[\u4e00-\u9fff]", normalized))
        tokens = latin_tokens | cjk_chars
        if tokens:
            return tokens
        return set(normalized)

    async def rank(self, query: str, passages: list[str]) -> list[tuple[str, float]]:
        query_tokens = self._tokenize(query)
        results: list[tuple[str, float]] = []
        for passage in passages:
            passage_tokens = self._tokenize(passage)
            if not query_tokens and not passage_tokens:
                score = 0.0
            else:
                overlap = len(query_tokens & passage_tokens)
                score = overlap / max(1, len(query_tokens | passage_tokens))
                if query and query in passage:
                    score += 0.25
            results.append((passage, score))
        results.sort(key=lambda item: item[1], reverse=True)
        return results
