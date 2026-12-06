"""Thin wrapper around TenSEAL's CKKS API.

Key rule of the project: the secret key never leaves the client. The server only
receives the *public* context (public key + Galois keys for rotations) and
ciphertexts. This also avoids the known CKKS weakness where a party that sees
decrypted results can recover the key (Li & Micciancio, Eurocrypt 2021).
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import tenseal as ts

from privrag.config import DEFAULT_PARAMS, CKKSParams


def make_context(params: CKKSParams = DEFAULT_PARAMS) -> ts.Context:
    """Create a full (private) CKKS context on the client, with Galois keys.

    Galois keys are required by ``dot`` and ``matmul`` (they use slot rotations).
    They are large (about 19 MB at N = 8192) and are sent once per session.
    """
    ctx = ts.context(
        ts.SCHEME_TYPE.CKKS,
        poly_modulus_degree=params.poly_modulus_degree,
        coeff_mod_bit_sizes=list(params.coeff_mod_bit_sizes),
    )
    ctx.global_scale = 2**params.global_scale_bits
    ctx.generate_galois_keys()
    return ctx


def public_context_bytes(ctx: ts.Context) -> bytes:
    """Serialize a copy of the context *without* the secret key, for the server."""
    public = ctx.copy()
    public.make_context_public()
    if public.is_private():  # defensive: must never happen
        raise RuntimeError("public context still holds a secret key")
    return public.serialize(save_galois_keys=True)


def deserialize_context(data: bytes) -> ts.Context:
    return ts.context_from(data)


def encrypt_vector(ctx: ts.Context, values: Sequence[float] | np.ndarray) -> ts.CKKSVector:
    return ts.ckks_vector(ctx, np.asarray(values, dtype=float).tolist())


def deserialize_vector(ctx: ts.Context, data: bytes) -> ts.CKKSVector:
    return ts.ckks_vector_from(ctx, data)


def decrypt_vector(vec: ts.CKKSVector) -> np.ndarray:
    """Decrypt (requires a context holding the secret key)."""
    return np.asarray(vec.decrypt(), dtype=float)
