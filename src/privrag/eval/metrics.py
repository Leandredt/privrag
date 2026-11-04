"""Retrieval metrics (same definitions as BEIR / TREC)."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence


def ndcg_at_k(ranked_ids: Sequence[str], qrels: Mapping[str, int], k: int = 10) -> float:
    """nDCG@k with graded relevance ``qrels`` (doc_id -> relevance)."""
    dcg = sum(
        (2 ** qrels.get(doc_id, 0) - 1) / math.log2(rank + 2)
        for rank, doc_id in enumerate(ranked_ids[:k])
    )
    ideal = sorted((r for r in qrels.values() if r > 0), reverse=True)[:k]
    idcg = sum((2**r - 1) / math.log2(rank + 2) for rank, r in enumerate(ideal))
    return dcg / idcg if idcg > 0 else 0.0


def recall_at_k(ranked_ids: Sequence[str], qrels: Mapping[str, int], k: int = 10) -> float:
    relevant = {d for d, r in qrels.items() if r > 0}
    if not relevant:
        return 0.0
    return len(relevant.intersection(ranked_ids[:k])) / len(relevant)


def topk_overlap(a: Sequence[str], b: Sequence[str], k: int = 10) -> float:
    """Share of the top-k shared by two rankings (encrypted vs plaintext)."""
    return len(set(a[:k]) & set(b[:k])) / k
