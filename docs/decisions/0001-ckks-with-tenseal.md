# 0001 — CKKS with TenSEAL for encrypted scoring

**Status:** accepted (November 2026)

## Context

Scoring = dot products between one query vector (64–128 floats) and thousands of
document vectors. Candidates: CKKS (TenSEAL, OpenFHE), BFV (exact integers), TFHE (Zama).

## Decision

CKKS through TenSEAL 0.3.18.

## Reasons

- CKKS handles real numbers natively and packs 4,096 values per ciphertext (N = 8192).
- One plaintext × ciphertext multiplication per query: depth 1, no bootstrapping.
- TenSEAL offers `matmul` (encrypted vector × plaintext matrix) and ships Apple Silicon
  wheels; measured error ≈ 1e-7, rankings unchanged.
- TFHE (Zama) is one value per ciphertext and suited to comparisons, not large dot
  products: kept for an optional encrypted top-k.

## Consequences

- Corpus split into blocks of ≤ 4,096 documents (TenSEAL returns wrong results beyond),
  and of ≤ 4,097 − d when the dimension d does not divide 4,096 (same silent failure).
- Public context sent once per session (Galois keys): 35 MB with the initial chain
  [60, 40, 40, 60], 19 MB with [60, 40, 60] (decision 0005).
- OpenFHE kept as a comparison point in S5.
