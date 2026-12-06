"""Compare CKKS parameter sets for encrypted scoring (sizes, time, precision).

Random L2-normalised vectors, 10,000 documents. For each parameter set: key
generation time, public context size, encrypted query size, encrypted scores
size, scoring time, maximum absolute error and share of identical top-10.

    python scripts/bench_params.py --dim 384 --queries 20
"""

from __future__ import annotations

import argparse
import time

import numpy as np

from privrag.config import CKKSParams
from privrag.crypto.ckks import decrypt_vector, encrypt_vector, make_context, public_context_bytes
from privrag.scoring import EncryptedScorer, join_block_scores, normalize, plaintext_scores, top_k

CANDIDATES = [
    CKKSParams(8192, (60, 40, 40, 60), 40),
    CKKSParams(8192, (60, 40, 60), 40),
    CKKSParams(4096, (40, 20, 40), 20),
    CKKSParams(16384, (60, 40, 60), 40),
]


def run(params: CKKSParams, docs: np.ndarray, queries: np.ndarray, k: int) -> dict:
    t0 = time.perf_counter()
    ctx = make_context(params)
    keygen = time.perf_counter() - t0
    public_mb = len(public_context_bytes(ctx)) / 1e6

    scorer = EncryptedScorer(docs, params=params)
    errors, identical, times = [], 0, []
    query_kb = scores_kb = 0.0
    for q in queries:
        enc = encrypt_vector(ctx, q)
        query_kb = len(enc.serialize()) / 1e3
        t0 = time.perf_counter()
        blocks = scorer.score(enc)
        times.append(time.perf_counter() - t0)
        scores_kb = sum(len(b.serialize()) for b in blocks) / 1e3
        got = join_block_scores([decrypt_vector(b) for b in blocks], len(docs))
        want = plaintext_scores(docs, q)
        errors.append(np.max(np.abs(got - want)))
        identical += np.array_equal(top_k(got, k), top_k(want, k))
    return {
        "params": params,
        "keygen_s": keygen,
        "public_mb": public_mb,
        "query_kb": query_kb,
        "scores_kb": scores_kb,
        "blocks": scorer.n_blocks,
        "score_s": float(np.median(times)),
        "max_err": float(np.max(errors)),
        "identical": identical / len(queries),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dim", type=int, default=384)
    parser.add_argument("--docs", type=int, default=10_000)
    parser.add_argument("--queries", type=int, default=20)
    parser.add_argument("--k", type=int, default=10)
    args = parser.parse_args()

    rng = np.random.default_rng(0)
    docs = normalize(rng.standard_normal((args.docs, args.dim)))
    queries = normalize(rng.standard_normal((args.queries, args.dim)))

    print(
        "| N | Modules (bits) | Scale | Keys (s) | Public ctx (MB) | Query (KB) "
        "| Scores (KB) | Blocks | Scoring (s) | Max error | Top-10 identical |"
    )
    print("|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for params in CANDIDATES:
        try:
            r = run(params, docs, queries, args.k)
        except Exception as exc:  # report refused parameter sets and keep going
            print(
                f"| {params.poly_modulus_degree} | {list(params.coeff_mod_bit_sizes)} "
                f"| 2^{params.global_scale_bits} | refused: {exc} |"
            )
            continue
        print(
            f"| {params.poly_modulus_degree} | {list(params.coeff_mod_bit_sizes)} "
            f"| 2^{params.global_scale_bits} | {r['keygen_s']:.2f} | {r['public_mb']:.1f} "
            f"| {r['query_kb']:.0f} | {r['scores_kb']:.0f} | {r['blocks']} "
            f"| {r['score_s']:.2f} | {r['max_err']:.1e} | {r['identical']:.0%} |"
        )


if __name__ == "__main__":
    main()
