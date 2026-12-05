"""Local embeddings + PCA (requires the ``embed`` extra).

Default model: ``sentence-transformers/all-MiniLM-L6-v2`` (384 dims, English).
For French content: ``intfloat/multilingual-e5-small`` (384 dims; it expects the
prefixes "query: " / "passage: ").

The reference configuration keeps all 384 dims (docs/decisions/0004). PCA to 128 or 64
dims is faster but loses quality; vectors are re-normalised after it so that
dot product = cosine.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from privrag.scoring import normalize

DEFAULT_MODEL = "sentence-transformers/all-MiniLM-L6-v2"


class Embedder:
    def __init__(self, model_name: str = DEFAULT_MODEL, device: str | None = None):
        from sentence_transformers import SentenceTransformer

        # device=None lets sentence-transformers pick "mps" on Apple Silicon.
        self.model = SentenceTransformer(model_name, device=device)

    def encode(self, texts: Sequence[str], batch_size: int = 64) -> np.ndarray:
        emb = self.model.encode(
            list(texts), batch_size=batch_size, normalize_embeddings=True, show_progress_bar=True
        )
        return np.asarray(emb, dtype=float)


class Reducer:
    """PCA fitted on the corpus, applied to documents and queries alike."""

    def __init__(self, dim: int = 64):
        from sklearn.decomposition import PCA

        self.pca = PCA(n_components=dim)

    def fit_transform(self, docs: np.ndarray) -> np.ndarray:
        return normalize(self.pca.fit_transform(docs))

    def transform(self, x: np.ndarray) -> np.ndarray:
        return normalize(self.pca.transform(np.atleast_2d(x)))
