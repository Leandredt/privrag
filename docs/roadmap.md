# Roadmap and metrics

Six weeks, to adapt to the delivery date. Each milestone ends with a check.

| Week | Milestone | Done when |
|---|---|---|
| S1 | Scoping, install, go/no-go | `privrag-check` prints GO on the target machine |
| S2 | Plaintext pipeline | SciFact ingested in Postgres, baseline nDCG@10 measured |
| S3 | Encrypted scoring | Same top-10 as plaintext on all SciFact queries |
| S4 | Private document fetch | Access-pattern leakage removed or quantified (cluster download) |
| S5 | Benchmarks (+ bonus) | Curves docs vs latency / sizes; optional OpenFHE or TFHE top-k |
| S6 | Deliverables | Demo, report, README, 2-minute video |

## Metrics

| Metric | Measures |
|---|---|
| nDCG@10, Recall@10 (plaintext vs encrypted) | Retrieval quality |
| Top-10 overlap, max absolute score error | CKKS approximation impact |
| Server scoring time per query vs number of documents | Scalability |
| Client time: encrypt, decrypt, top-k | Client cost |
| Public context, query and response sizes | Communication |

Datasets: SciFact → NFCorpus → ArguAna → FiQA (57K) for scale; random vectors beyond
(latency does not depend on content, only quality does).

## Risks and plan B

| Risk | Plan B |
|---|---|
| TenSEAL install fails on the Mac | Python 3.11–3.13 venv + wheel; else Lattigo / Pyfhel; else Docker or remote VM |
| Latency too high | Lower PCA dimension, clustering (score one cluster), smaller corpus |
| PIR too complex | Cluster download, documented leakage |
| OpenFHE does not build | Keep it out of scope, compare TenSEAL parameter sets instead |
