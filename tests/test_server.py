"""End to end: client SDK <-> FastAPI server, in-process."""

import numpy as np
import tenseal as ts
from fastapi.testclient import TestClient

from privrag.client import PrivRAGClient
from privrag.crypto import public_context_bytes
from privrag.scoring import EncryptedScorer, normalize, plaintext_scores, top_k
from privrag.server.app import create_app


def test_end_to_end_private_search(rng):
    docs = normalize(rng.normal(size=(300, 32)))
    query = normalize(rng.normal(size=32))
    http = TestClient(create_app(EncryptedScorer(docs)))

    client = PrivRAGClient(http)
    results = client.search(query, k=5)

    expected = top_k(plaintext_scores(docs, query), 5)
    assert [i for i, _ in results] == list(expected)


def test_server_refuses_private_context():
    http = TestClient(create_app(EncryptedScorer(np.eye(4))))
    ctx = ts.context(ts.SCHEME_TYPE.CKKS, 8192, coeff_mod_bit_sizes=[60, 40, 40, 60])
    ctx.global_scale = 2**40
    assert http.post("/v1/session", content=ctx.serialize(save_secret_key=True)).status_code == 400
    # A properly stripped context is accepted.
    assert http.post("/v1/session", content=public_context_bytes(ctx)).status_code == 200
