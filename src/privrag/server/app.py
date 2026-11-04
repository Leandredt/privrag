"""Encrypted scoring API (FastAPI).

Protocol:
1. ``POST /v1/session``  body = public context bytes (no secret key) -> {"session_id"}
2. ``POST /v1/score``    header ``X-Session-Id``, body = encrypted query bytes
                         -> {"n_docs", "block_size", "blocks": [base64 ciphertexts]}

The server only ever sees the public context and ciphertexts.

Run: ``PRIVRAG_CORPUS=data/corpus.npy uvicorn privrag.server.app:app``
(the .npy holds the L2-normalised, reduced document embeddings).
"""

from __future__ import annotations

import base64
import os
import uuid

import numpy as np
from fastapi import FastAPI, Header, HTTPException, Request

from privrag.crypto import deserialize_context, deserialize_vector
from privrag.scoring import EncryptedScorer


def create_app(scorer: EncryptedScorer | None = None) -> FastAPI:
    app = FastAPI(title="PrivRAG scoring server", version="0.1.0")
    sessions: dict[str, object] = {}

    def get_scorer() -> EncryptedScorer:
        nonlocal scorer
        if scorer is None:
            path = os.environ.get("PRIVRAG_CORPUS")
            if not path:
                raise HTTPException(503, "no corpus loaded (set PRIVRAG_CORPUS)")
            scorer = EncryptedScorer(np.load(path))
        return scorer

    @app.get("/health")
    def health() -> dict:
        s = get_scorer()
        return {"status": "ok", "n_docs": s.n_docs, "dim": s.dim, "blocks": s.n_blocks}

    @app.post("/v1/session")
    async def open_session(request: Request) -> dict:
        ctx = deserialize_context(await request.body())
        if ctx.is_private():
            raise HTTPException(400, "refusing a context that contains a secret key")
        session_id = uuid.uuid4().hex
        sessions[session_id] = ctx
        return {"session_id": session_id}

    @app.post("/v1/score")
    async def score(request: Request, x_session_id: str = Header(...)) -> dict:
        ctx = sessions.get(x_session_id)
        if ctx is None:
            raise HTTPException(404, "unknown session")
        s = get_scorer()
        enc_query = deserialize_vector(ctx, await request.body())
        try:
            blocks = s.score(enc_query)
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc
        return {
            "n_docs": s.n_docs,
            "block_size": s.block_size,
            "blocks": [base64.b64encode(b.serialize()).decode() for b in blocks],
        }

    return app


app = create_app()
