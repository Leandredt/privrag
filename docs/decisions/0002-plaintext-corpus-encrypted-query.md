# 0002 — Plaintext corpus, encrypted query

**Status:** accepted (November 2026)

## Context

Two threat models: (a) hide the query from the server; (b) also hide the corpus.

## Decision

Model (a): the corpus and its embeddings are plaintext on the server; only the query is
encrypted.

## Reasons

- Plaintext × ciphertext products are far cheaper than ciphertext × ciphertext.
- No key management for the corpus; the server can keep using Postgres normally.
- Matches realistic cases: a vendor-hosted knowledge base queried by users whose
  questions are sensitive.

## Consequences

- Corpus confidentiality is out of scope (documented in the threat model).
- pgvector stores data and serves the plaintext baseline; its indexes cannot serve the
  encrypted path.
