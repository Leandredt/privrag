"""Retrieval quality on a BEIR dataset, in the clear and under CKKS.

Run: ``python scripts/evaluate.py --encrypted``
(needs ``make install-all``; downloads the dataset and the model on first use).

The encrypted path goes through the real client SDK and FastAPI server, in
process. Everything is held in memory: Postgres is not involved.
"""

from __future__ import annotations

import argparse
import time
from functools import partial

from fastapi.testclient import TestClient

from privrag.client import PrivRAGClient
from privrag.data import beir
from privrag.embeddings import DEFAULT_MODEL, Embedder, Reducer
from privrag.eval.retrieval import evaluate, identical_share
from privrag.scoring import EncryptedScorer, plaintext_scores
from privrag.server.app import create_app


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="scifact")
    parser.add_argument("--dims", type=int, nargs="+", default=[384, 128, 64])
    parser.add_argument("--k", type=int, default=10)
    parser.add_argument("--encrypted", action="store_true", help="also score under CKKS")
    args = parser.parse_args()

    corpus, queries, qrels = beir.load(args.dataset)
    doc_ids, query_ids = list(corpus), list(queries)
    embedder = Embedder()
    # Title + text, as BEIR does for dense retrievers.
    docs = embedder.encode([f"{corpus[d]['title']} {corpus[d]['text']}".strip() for d in doc_ids])
    qs = embedder.encode([queries[q] for q in query_ids])
    print(f"{args.dataset}: {len(doc_ids)} docs, {len(query_ids)} queries, model {DEFAULT_MODEL}")

    k = args.k
    header = f"| dim | nDCG@{k} | Recall@{k} |"
    if args.encrypted:
        header += f" nDCG@{k} enc. | Recall@{k} enc. | identical top-{k} | s/query |"
    rows = [header, "|" + "---:|" * (header.count("|") - 1)]

    for dim in args.dims:
        if dim == docs.shape[1]:
            d, q = docs, qs
        else:
            reducer = Reducer(dim)
            d, q = reducer.fit_transform(docs), reducer.transform(qs)

        plain, m = evaluate(partial(plaintext_scores, d), q, query_ids, doc_ids, qrels, k)
        row = f"| {dim} | {m['ndcg']:.4f} | {m['recall']:.4f} |"

        if args.encrypted:
            client = PrivRAGClient(TestClient(create_app(EncryptedScorer(d))))
            client.open_session()
            t0 = time.perf_counter()
            enc, me = evaluate(client.scores, q, query_ids, doc_ids, qrels, k)
            per_query = (time.perf_counter() - t0) / len(query_ids)
            row += (
                f" {me['ndcg']:.4f} | {me['recall']:.4f} |"
                f" {identical_share(plain, enc):.1%} | {per_query:.2f} |"
            )
        rows.append(row)
        print(row, flush=True)

    print("\n" + "\n".join(rows))


if __name__ == "__main__":
    main()
