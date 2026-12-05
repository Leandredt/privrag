"""Run a scorer over a query set and measure retrieval quality.

The same loop serves the plaintext baseline and the encrypted path: only
``score_fn`` (query embedding -> one score per document) changes.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence

import numpy as np

from privrag.eval.metrics import ndcg_at_k, recall_at_k
from privrag.scoring import top_k


def evaluate(
    score_fn: Callable[[np.ndarray], np.ndarray],
    queries: np.ndarray,
    query_ids: Sequence[str],
    doc_ids: Sequence[str],
    qrels: Mapping[str, Mapping[str, int]],
    k: int = 10,
) -> tuple[dict[str, list[str]], dict[str, float]]:
    """Return (top-k doc ids per query, mean nDCG@k and Recall@k)."""
    rankings = {
        qid: [doc_ids[i] for i in top_k(score_fn(q), k)]
        for qid, q in zip(query_ids, queries, strict=True)
    }
    metrics = {
        name: float(np.mean([fn(rankings[qid], qrels[qid], k) for qid in query_ids]))
        for name, fn in (("ndcg", ndcg_at_k), ("recall", recall_at_k))
    }
    return rankings, metrics


def identical_share(a: Mapping[str, list[str]], b: Mapping[str, list[str]]) -> float:
    """Share of queries whose two rankings are identical, order included."""
    return sum(a[qid] == b[qid] for qid in a) / len(a)
