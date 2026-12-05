# 0004 — 384 dimensions as the reference, PCA as a trade-off option

**Status:** accepted (December 2026)

## Context

The initial plan reduced the 384-dimensional embeddings to 64–128 with PCA to keep
encrypted scoring fast. Measured on SciFact (300 queries, `all-MiniLM-L6-v2`, Apple M4 Pro),
encrypted and plaintext rankings being identical at every size:

| Dim | nDCG@10 | Recall@10 | s/query (in process) | Scoring 10,000 docs |
|---:|---:|---:|---:|---:|
| 384 | 0.6451 | 0.7833 | 1.02 | 1.22 s |
| 128 | 0.6107 | 0.7577 | 0.29 | 0.38 s |
| 64 | 0.5404 | 0.6909 | 0.15 | 0.19 s |

## Decision

384 dimensions (no PCA) is the reference configuration. 128 and 64 stay as points of the
quality / latency curve.

## Reasons

- PCA costs 0.034 nDCG@10 at 128 dimensions and 0.105 at 64.
- At 384 dimensions, scoring 10,000 documents takes 1.22 s, under the 3 s target.
- No PCA means nothing fitted on the corpus has to be shared with the client.

## Consequences

- 384 does not divide 4,096: blocks hold at most 3,713 documents (see decision 0001).
- About 3.5 times slower per query than 128 on SciFact.
- Larger corpora (FiQA, 57K documents) may require 128 dimensions: not measured yet.
- `Reducer` stays in the code for the comparison runs.
