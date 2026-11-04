# 0003 — Postgres + pgvector for storage

**Status:** accepted (November 2026)

## Decision

Postgres 16 with pgvector (Docker image `pgvector/pgvector:pg16`) stores documents and
embeddings and provides the plaintext baseline. The encrypted scorer is a separate service.

## Reasons

- Credible enterprise setting at little cost; easy to inspect.
- Encrypted databases from the literature (CryptDB, Prisma/DB...) do not support vector
  similarity, and we do not need to encrypt the stored corpus (decision 0002).

## Consequences

- No vector index needed at our sizes (exact scan); the encrypted path scans blocks anyway.
- `cluster_id` column prepared for the cluster-based private fetch (S4).
