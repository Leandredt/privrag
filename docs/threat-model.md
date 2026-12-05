# Threat model

## Setting

An organisation (or a vendor) hosts a knowledge base in the cloud. Users want to query it
semantically (RAG) without revealing their questions to the host: questions about health,
legal cases, HR or strategy are sensitive in themselves.

## Parties

| Party | Holds | Trusted for |
|---|---|---|
| Client | CKKS secret key, its question, the local LLM | Everything (it is the user) |
| Server | Plaintext corpus and embeddings, public context (public + Galois keys) | Running the protocol honestly |

Adversary: **honest-but-curious server**, plus any network observer, including a future
quantum adversary storing traffic today.

## Guarantees

| Asset | Protected? | Mechanism |
|---|---|---|
| Query text | Yes | Never leaves the client |
| Query embedding | Yes | CKKS (Ring-LWE), IND-CPA, 128-bit parameters |
| Similarity scores | Yes | Computed and returned encrypted; decrypted only by the client |
| Ranking / top-k | Yes | Computed on the client after decryption |
| Which documents are fetched | **No (S1–S3)** | Access-pattern leakage, addressed in S4 |
| Number of queries, timing, sizes | No | Metadata, out of scope |
| Corpus content | No | Plaintext on the server by design |

Post-quantum: CKKS security reduces to Ring-LWE, for which no efficient quantum algorithm
is known (Shor does not apply). Recorded ciphertexts stay protected.

## Rules enforced in the code

1. The server only accepts a **public** context: `/v1/session` rejects any context holding
   a secret key (tested).
2. The server never sees decrypted values. This also avoids the passive key-recovery
   attack on CKKS when decryption results are shared (Li & Micciancio, Eurocrypt 2021).
3. Block size ≤ slot count, and ≤ `slots - dim + 1` when the dimension does not divide the
   slot count; otherwise TenSEAL silently returns wrong scores (tested).

## Known limitations

- **Access pattern (S4):** fetching the top-k documents by id reveals them. Mitigations:
  download whole clusters (leaks the cluster), or PIR (leaks nothing beyond sizes).
- **Integrity:** FHE gives confidentiality, not verifiability. A malicious server could
  return wrong scores; detecting it is out of scope.
- **Embedding inversion:** irrelevant here since the query embedding is encrypted, but
  relevant if one ever stored plaintext query embeddings.
