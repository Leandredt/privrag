"""Client side: holds the secret key, encrypts queries, decrypts scores."""

from __future__ import annotations

import base64

import httpx
import numpy as np

from privrag.config import DEFAULT_PARAMS, CKKSParams
from privrag.crypto import (
    decrypt_vector,
    deserialize_vector,
    encrypt_vector,
    make_context,
    public_context_bytes,
)
from privrag.scoring import join_block_scores, top_k


class PrivRAGClient:
    def __init__(self, http: httpx.Client, params: CKKSParams = DEFAULT_PARAMS):
        self.http = http
        self.ctx = make_context(params)  # secret key stays here
        self.session_id: str | None = None

    def open_session(self) -> str:
        """Send the public context (about 35 MB with Galois keys, once per session)."""
        resp = self.http.post("/v1/session", content=public_context_bytes(self.ctx))
        resp.raise_for_status()
        self.session_id = resp.json()["session_id"]
        return self.session_id

    def scores(self, query_embedding: np.ndarray) -> np.ndarray:
        if self.session_id is None:
            self.open_session()
        enc = encrypt_vector(self.ctx, query_embedding)
        resp = self.http.post(
            "/v1/score",
            content=enc.serialize(),
            headers={"X-Session-Id": self.session_id},
        )
        resp.raise_for_status()
        payload = resp.json()
        blocks = [
            decrypt_vector(deserialize_vector(self.ctx, base64.b64decode(b)))
            for b in payload["blocks"]
        ]
        return join_block_scores(blocks, payload["n_docs"])

    def search(self, query_embedding: np.ndarray, k: int = 10) -> list[tuple[int, float]]:
        """Top-k (corpus index, score), computed on the client after decryption."""
        s = self.scores(query_embedding)
        return [(int(i), float(s[i])) for i in top_k(s, k)]
