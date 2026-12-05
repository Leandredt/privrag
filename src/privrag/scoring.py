"""Similarity scoring: plaintext baseline and encrypted scorer.

Embeddings are L2-normalised, so the dot product equals the cosine similarity.

Encrypted path (server side): ``Enc(q) x D_block^T`` with TenSEAL ``matmul``
(encrypted vector x plaintext matrix). One ciphertext holds at most N/2 slots, so
the corpus is split into blocks.

Warning, measured with TenSEAL 0.3.18: ``matmul`` silently returns wrong values,
without raising, in two cases:

- the output (documents per block) is larger than the slot count;
- the dimension does not divide the slot count (e.g. 100 or 384 for 4,096 slots)
  and the block has more than ``slots - dim + 1`` documents.

The block size is therefore validated here and covered by tests.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import tenseal as ts

from privrag.config import DEFAULT_PARAMS, CKKSParams


def normalize(x: np.ndarray) -> np.ndarray:
    """L2-normalise rows (or a single vector)."""
    x = np.asarray(x, dtype=float)
    norms = np.linalg.norm(x, axis=-1, keepdims=True)
    norms[norms == 0] = 1.0
    return x / norms


def plaintext_scores(docs: np.ndarray, query: np.ndarray) -> np.ndarray:
    """Baseline: cosine scores in the clear."""
    return np.asarray(docs, dtype=float) @ np.asarray(query, dtype=float)


def top_k(scores: np.ndarray, k: int) -> np.ndarray:
    """Indices of the k best scores, best first."""
    k = min(k, len(scores))
    idx = np.argpartition(-scores, k - 1)[:k]
    return idx[np.argsort(-scores[idx])]


@dataclass
class EncryptedScorer:
    """Server-side scorer over a plaintext corpus.

    The server never holds the secret key: it multiplies the encrypted query by
    each plaintext block and returns one encrypted score vector per block.
    """

    docs: np.ndarray
    params: CKKSParams = DEFAULT_PARAMS
    block_size: int | None = None

    def __post_init__(self) -> None:
        self.docs = np.asarray(self.docs, dtype=float)
        if self.docs.ndim != 2:
            raise ValueError("docs must be a 2-D array (n_docs, dim)")
        if self.dim > self.params.slots:
            raise ValueError(f"embedding dim {self.dim} exceeds {self.params.slots} slots")
        if self.block_size is None:
            self.block_size = self.max_block_size
        if not 0 < self.block_size <= self.max_block_size:
            raise ValueError(
                f"block_size={self.block_size} must be in [1, {self.max_block_size}] "
                f"for dim {self.dim} (TenSEAL matmul returns wrong values beyond it)"
            )
        # Cache the transposed blocks as Python lists (TenSEAL's matmul input format).
        # TODO(S5): pre-encode as plaintexts to avoid re-encoding at each query.
        self._blocks = [
            self.docs[start : start + self.block_size].T.tolist()
            for start in range(0, self.n_docs, self.block_size)
        ]

    @property
    def n_docs(self) -> int:
        return int(self.docs.shape[0])

    @property
    def dim(self) -> int:
        return int(self.docs.shape[1])

    @property
    def max_block_size(self) -> int:
        """Largest number of documents ``matmul`` scores correctly for this dim."""
        slots = self.params.slots
        return slots if slots % self.dim == 0 else slots - self.dim + 1

    @property
    def n_blocks(self) -> int:
        return len(self._blocks)

    def score(self, enc_query: ts.CKKSVector) -> list[ts.CKKSVector]:
        """Return one encrypted score vector per block, in corpus order."""
        if enc_query.size() != self.dim:
            raise ValueError(f"query has {enc_query.size()} values, corpus dim is {self.dim}")
        return [enc_query.matmul(block) for block in self._blocks]


def join_block_scores(decrypted_blocks: list[np.ndarray], n_docs: int) -> np.ndarray:
    """Concatenate decrypted per-block scores back into one vector of length n_docs."""
    scores = np.concatenate([np.asarray(b, dtype=float) for b in decrypted_blocks])
    if scores.shape[0] != n_docs:
        raise ValueError(f"got {scores.shape[0]} scores for {n_docs} documents")
    return scores
