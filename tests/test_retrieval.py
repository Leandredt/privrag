import math

import numpy as np
import pytest

from privrag.eval.retrieval import evaluate, identical_share
from privrag.scoring import plaintext_scores


def test_evaluate_ranks_by_score_and_averages_over_queries():
    docs = np.eye(3)
    queries = np.array([[0.9, 0.5, 0.1], [0.9, 0.5, 0.1]])
    qrels = {"q1": {"a": 1}, "q2": {"b": 1}}  # relevant doc ranked 1st, then 2nd

    rankings, metrics = evaluate(
        lambda q: plaintext_scores(docs, q), queries, ["q1", "q2"], ["a", "b", "c"], qrels, k=2
    )

    assert rankings == {"q1": ["a", "b"], "q2": ["a", "b"]}
    assert metrics["ndcg"] == pytest.approx((1 + 1 / math.log2(3)) / 2)
    assert metrics["recall"] == 1.0


def test_identical_share_is_order_sensitive():
    a = {"q1": ["a", "b"], "q2": ["a", "b"]}
    b = {"q1": ["a", "b"], "q2": ["b", "a"]}
    assert identical_share(a, b) == 0.5
