import numpy as np
import pytest

from privrag.crypto import (
    decrypt_vector,
    deserialize_context,
    deserialize_vector,
    encrypt_vector,
    public_context_bytes,
)


def test_roundtrip(ctx, rng):
    x = rng.normal(size=64)
    assert np.allclose(decrypt_vector(encrypt_vector(ctx, x)), x, atol=1e-5)


def test_public_context_has_no_secret_key(ctx):
    public = deserialize_context(public_context_bytes(ctx))
    assert ctx.is_private()
    assert not public.is_private()


def test_server_cannot_decrypt(ctx, rng):
    public = deserialize_context(public_context_bytes(ctx))
    enc = deserialize_vector(public, encrypt_vector(ctx, rng.normal(size=8)).serialize())
    with pytest.raises(Exception):  # noqa: B017 - TenSEAL raises a generic error
        enc.decrypt()
