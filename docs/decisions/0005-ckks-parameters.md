# 0005 — CKKS parameters: N, modulus chain, scale

**Status:** accepted (December 2026), applied in `config.py`.

## Context

Scoring is one plaintext × ciphertext product per block (`matmul`), followed by one rescale:
multiplicative depth 1. Decision 0001 took the TenSEAL tutorial defaults (N = 8192,
`[60, 40, 40, 60]`, scale 2^40), which allow depth 2. The parameters must give 128-bit
security (HomomorphicEncryption.org standard: total modulus ≤ 109 bits at N = 4096,
≤ 218 at N = 8192, ≤ 438 at N = 16384; SEAL refuses anything above).

## Measurements

`python scripts/bench_params.py --dim 384 --queries 20`: 10,000 random L2-normalised
documents, 384 dimensions, 20 queries, Apple M4 Pro, scoring time = median per query
(server side only, without encryption or decryption).

| N | Modules (bits) | Total | Scale | Keys (s) | Public ctx (MB) | Query (KB) | Scores (KB) | Blocks | Scoring (s) | Max error | Top-10 identical |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 8192 | [60, 40, 40, 60] | 200 | 2^40 | 0.13 | 35.3 | 331 | 705 | 3 | 1.68 | 3.2e-08 | 100% |
| 8192 | [60, 40, 60] | 160 | 2^40 | 0.09 | 18.6 | 235 | 394 | 3 | 1.22 | 3.2e-08 | 100% |
| 4096 | [40, 20, 40] | 100 | 2^20 | 0.04 | 6.1 | 81 | 344 | 7 | 1.30 | 6.6e-03 | 20% |
| 16384 | [60, 40, 60] | 160 | 2^40 | 0.15 | 39.9 | 459 | 525 | 2 | 1.54 | 3.4e-07 | 100% |

## Analysis

- **N = 4096 is ruled out.** 109 bits leave room only for a 2^20 scale: error 6.6e-03,
  larger than the gap between neighbouring scores, so only 20% of top-10 lists are exact.
- **N = 16384 brings nothing.** Twice the slots (2 blocks instead of 3) but larger keys and
  ciphertexts, and no faster scoring.
- **N = 8192 with `[60, 40, 60]` dominates the current set:** same precision, public context
  halved (35.3 → 18.6 MB), query −29%, scores −44%, scoring about 1.4 times faster, and a
  larger security margin (160 of the 218 allowed bits). The removed 40-bit prime only served
  a second multiplication that scoring never does.
- Roles of the primes: first 60 bits = precision of the decrypted result (integer part plus
  scale), 40 bits = consumed by the rescale after the product, last 60 bits = special prime
  for key switching (rotations).

## Decision

N = 8192, modulus chain `[60, 40, 60]`, scale 2^40.

## Consequences

- Depth 1 only: any future server-side operation needing a second multiplication (for example
  a polynomial approximation of a threshold) would need the third prime back.
- SciFact re-run with the new chain (300 queries): nDCG@10 and Recall@10 unchanged at 384,
  128 and 64 dimensions, 100% identical top-10; 0.35 s per query at 384 (in process).
  That is faster than the 1.02 s of decision 0004 by more than the 1.4 factor above: the two
  runs were not made in the same conditions, so only the side-by-side benchmark compares the
  chains.
- Not measured: real network transfer.
