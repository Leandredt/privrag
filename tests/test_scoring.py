import numpy as np
import pytest
import tenseal as ts

from privrag.config import DEFAULT_PARAMS
from privrag.crypto import decrypt_vector, deserialize_context, encrypt_vector, public_context_bytes
from privrag.scoring import (
    EncryptedScorer,
    join_block_scores,
    normalize,
    plaintext_scores,
    top_k,
)


def test_encrypted_scores_match_plaintext_across_blocks(ctx, rng):
    """5,000 docs > 4,096 slots: forces two blocks."""
    docs = normalize(rng.normal(size=(5000, 64)))
    query = normalize(rng.normal(size=64))

    # The server only gets the public context.
    server_ctx = deserialize_context(public_context_bytes(ctx))
    scorer = EncryptedScorer(docs)
    assert scorer.n_blocks == 2

    enc_q = ts.ckks_vector_from(server_ctx, encrypt_vector(ctx, query).serialize())
    blocks = [ts.ckks_vector_from(ctx, b.serialize()) for b in scorer.score(enc_q)]
    scores = join_block_scores([decrypt_vector(b) for b in blocks], len(docs))

    expected = plaintext_scores(docs, query)
    assert np.abs(scores - expected).max() < 1e-4
    assert list(top_k(scores, 10)) == list(top_k(expected, 10))


def test_dim_not_dividing_slots_scores_correctly(ctx, rng):
    """dim 100 does not divide 4,096: full blocks of 4,096 rows would be wrong."""
    docs = normalize(rng.normal(size=(4096, 100)))
    query = normalize(rng.normal(size=100))
    scorer = EncryptedScorer(docs)
    blocks = scorer.score(encrypt_vector(ctx, query))
    scores = join_block_scores([decrypt_vector(b) for b in blocks], len(docs))
    assert np.abs(scores - plaintext_scores(docs, query)).max() < 1e-4


def test_max_block_size_depends_on_dim(rng):
    slots = DEFAULT_PARAMS.slots
    assert EncryptedScorer(rng.normal(size=(10, 128))).block_size == slots
    assert EncryptedScorer(rng.normal(size=(10, 384))).block_size == slots - 384 + 1
    with pytest.raises(ValueError):
        EncryptedScorer(rng.normal(size=(10, 384)), block_size=slots - 384 + 2)


def test_block_size_above_slots_is_refused(rng):
    with pytest.raises(ValueError):
        EncryptedScorer(rng.normal(size=(10, 8)), block_size=DEFAULT_PARAMS.slots + 1)


def test_tenseal_matmul_is_silently_wrong_beyond_slots(ctx, rng):
    """Documents the TenSEAL behaviour that motivates the block-size guard."""
    n = DEFAULT_PARAMS.slots + 1
    docs = rng.normal(size=(n, 16))
    q = rng.normal(size=16)
    out = decrypt_vector(encrypt_vector(ctx, q).matmul(docs.T.tolist()))
    assert np.abs(out - docs @ q).max() > 1e-2


def test_query_dim_mismatch(ctx, rng):
    scorer = EncryptedScorer(rng.normal(size=(10, 8)))
    with pytest.raises(ValueError):
        scorer.score(encrypt_vector(ctx, rng.normal(size=4)))
