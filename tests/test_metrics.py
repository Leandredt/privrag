import pytest

from privrag.eval import ndcg_at_k, recall_at_k, topk_overlap


def test_ndcg_perfect_and_zero():
    qrels = {"a": 1, "b": 1}
    assert ndcg_at_k(["a", "b", "c"], qrels) == pytest.approx(1.0)
    assert ndcg_at_k(["x", "y"], qrels) == 0.0


def test_ndcg_order_matters():
    qrels = {"a": 2, "b": 1}
    assert ndcg_at_k(["b", "a"], qrels) < ndcg_at_k(["a", "b"], qrels)


def test_recall_and_overlap():
    assert recall_at_k(["a", "x"], {"a": 1, "b": 1}, k=2) == 0.5
    assert topk_overlap(["a", "b"], ["b", "c"], k=2) == 0.5
