"""Milestone S1 go/no-go: does encrypted scoring work on this machine?

Run: ``privrag-check`` (or ``python -m privrag.check``).
Checks TenSEAL, measures the public-context size and the encrypted scoring time
and error against NumPy, for several corpus sizes.
"""

from __future__ import annotations

import argparse
import platform
import sys
import time

import numpy as np
import tenseal as ts

from privrag.config import DEFAULT_PARAMS
from privrag.crypto import decrypt_vector, encrypt_vector, make_context, public_context_bytes
from privrag.scoring import EncryptedScorer, join_block_scores, normalize, plaintext_scores


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dim", type=int, default=64)
    parser.add_argument("--sizes", type=int, nargs="+", default=[1000, 4096, 10000])
    parser.add_argument("--tol", type=float, default=1e-4)
    args = parser.parse_args(argv)

    p = DEFAULT_PARAMS
    print(f"python {platform.python_version()} | {platform.system()} {platform.machine()}")
    print(f"tenseal {ts.__version__}")
    print(f"CKKS N={p.poly_modulus_degree} slots={p.slots} modulus={p.total_modulus_bits} bits")

    t0 = time.perf_counter()
    ctx = make_context(p)
    print(f"keygen (incl. Galois keys): {time.perf_counter() - t0:.2f} s")
    print(f"public context size: {len(public_context_bytes(ctx)) / 1e6:.1f} MB")

    rng = np.random.default_rng(0)
    query = normalize(rng.normal(size=args.dim))
    enc_q = encrypt_vector(ctx, query)
    print(f"encrypted query size: {len(enc_q.serialize()) / 1e3:.0f} KB")

    ok = True
    print(f"\n{'docs':>7} {'blocks':>6} {'time (s)':>9} {'max error':>10}")
    for n in args.sizes:
        docs = normalize(rng.normal(size=(n, args.dim)))
        scorer = EncryptedScorer(docs, p)
        t0 = time.perf_counter()
        blocks = scorer.score(enc_q)
        elapsed = time.perf_counter() - t0
        scores = join_block_scores([decrypt_vector(b) for b in blocks], n)
        err = float(np.abs(scores - plaintext_scores(docs, query)).max())
        ok &= err < args.tol
        print(f"{n:>7} {scorer.n_blocks:>6} {elapsed:>9.3f} {err:>10.2e}")

    print("\nGO" if ok else "\nNO-GO: error above tolerance")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
