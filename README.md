# PrivRAG — private retrieval for RAG with homomorphic encryption

[![CI](https://github.com/Leandredt/privrag/actions/workflows/ci.yml/badge.svg)](https://github.com/Leandredt/privrag/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)

> Ask questions to a cloud-hosted knowledge base **without the server ever seeing your question**.

PrivRAG is the retrieval layer of a RAG (retrieval-augmented generation) pipeline in which
the query embedding is encrypted with **CKKS** (lattice-based fully homomorphic encryption).
The server scores every document against the encrypted query, returns encrypted scores, and
only the client can decrypt them, pick the best documents and generate the answer with a
**local LLM**.

Because CKKS relies on the hardness of **Ring-LWE**, the query stays protected even against an
attacker who records the traffic today and owns a quantum computer tomorrow
("harvest now, decrypt later"). The project is post-quantum by construction.

End-of-course project, *Post-Quantum Cryptography*, ESILV (A5), 2026.

---

## Résumé en français

Le client calcule l'embedding de sa question en local et le chiffre en CKKS. Le serveur,
qui héberge le corpus en clair, calcule les scores de similarité sur la requête chiffrée
sans jamais la voir, puis renvoie des scores chiffrés. Le client déchiffre, choisit les
meilleurs documents et génère la réponse avec un LLM local. La sécurité repose sur
Ring-LWE : le projet est post-quantique par construction. Détails : [docs/](docs/).

---

## Status

| Milestone | Content | Status |
|---|---|---|
| S1 | Scoping, install, go/no-go on encrypted scoring | **Done** — `privrag-check` returns GO |
| S2 | Plaintext pipeline: BEIR data, embeddings, Postgres/pgvector, baseline metrics | Baseline measured on SciFact; Postgres ingestion pending |
| S3 | Encrypted scoring at 128-bit security, accuracy vs plaintext | **Done on SciFact** (results below) |
| S4 | Access-pattern leakage: private document fetch (cluster download / PIR) | Planned |
| S5 | Benchmarks (docs vs latency, sizes, quality); bonus: OpenFHE, TFHE top-k | Planned |
| S6 | Demo (client view vs server view), report, video | Planned |

Go/no-go (`privrag-check`, Apple M4 Pro, random vectors, d = 64):

| Documents | Blocks | Server scoring time | Max error vs NumPy |
|---:|---:|---:|---:|
| 1,000 | 1 | 0.035 s | 5.4e-08 |
| 4,096 | 1 | 0.044 s | 6.5e-08 |
| 10,000 | 3 | 0.138 s | 6.4e-08 |

CKKS parameters: N = 8192, modulus chain [60, 40, 60], scale 2^40, 128-bit security
([decision 0005](docs/decisions/0005-ckks-parameters.md)).
Public context (public key + Galois keys, sent once per session): **18.6 MB**.
Encrypted query: **235 KB**.

## Results on SciFact

5,183 documents, 300 test queries, `all-MiniLM-L6-v2` (title + text), PCA fitted on the
corpus below 384 dimensions. Apple M4 Pro, macOS, Python 3.12, TenSEAL 0.3.18.

| Dim | nDCG@10 plain | Recall@10 plain | nDCG@10 encrypted | Recall@10 encrypted | Identical top-10 | s/query | Scoring 10,000 docs |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 384 | 0.6451 | 0.7833 | 0.6451 | 0.7833 | 100% | 0.35 | 0.53 s |
| 128 | 0.6107 | 0.7577 | 0.6107 | 0.7577 | 100% | 0.11 | 0.16 s |
| 64 | 0.5404 | 0.6909 | 0.5404 | 0.6909 | 100% | 0.06 | 0.09 s |

*s/query* is end to end through the client SDK and the FastAPI server **in process** (no
network): encryption, scoring, serialisation, decryption. *Scoring 10,000 docs* is server
scoring only, on random vectors (`privrag-check`). Reproduce with:

```bash
make install-all
python scripts/evaluate.py --encrypted
python -m privrag.check --dim 384 --sizes 10000
```

**384 dimensions (no PCA) is the reference configuration**
([decision 0004](docs/decisions/0004-reference-dimension-384.md)).

## How it works

```mermaid
sequenceDiagram
    autonumber
    participant C as Client (holds the secret key)
    participant S as Server (public context only)
    participant DB as Postgres + pgvector
    C->>S: public context (public + Galois keys, no secret key)
    Note over C: embed question locally (384 dims), L2-normalise
    C->>S: Enc(q)  (CKKS ciphertext)
    DB-->>S: document embeddings (plaintext blocks of ≤ 4,096)
    Note over S: Enc(q) × Dᵀ per block (plaintext × ciphertext)
    S->>C: Enc(scores) per block
    Note over C: decrypt, top-k, fetch documents, answer with a local LLM
```

Why it works with a single multiplication: embeddings are L2-normalised, so cosine similarity
is a dot product. Scoring is one plaintext × ciphertext product, so the noise stays tiny and
**no bootstrapping** is needed.

## Threat model (summary)

- **Protected:** the query (text and embedding) against an honest-but-curious server, including a
  future quantum adversary.
- **Not yet protected:** which documents the client fetches after scoring (access pattern) —
  milestone S4.
- **Out of scope:** confidentiality of the corpus, integrity of the server's computation,
  malicious servers, side channels.

Full analysis: [docs/threat-model.md](docs/threat-model.md).

## Quick start

Requirements: Python 3.11+ (TenSEAL ships wheels for Linux, Windows and macOS 14+ on Apple
Silicon), Docker for Postgres.

```bash
git clone https://github.com/Leandredt/privrag.git && cd privrag
python -m venv .venv && source .venv/bin/activate
make install          # core: numpy + tenseal + dev tools
make check            # S1 go/no-go: encrypted scoring vs NumPy
make test             # unit + end-to-end tests
```

Full stack (embeddings, BEIR, server, demo):

```bash
make install-all
make db-up            # Postgres 16 + pgvector
make serve            # FastAPI scoring server on :8000
make demo             # Streamlit client
```

Minimal use from Python:

```python
import numpy as np
from fastapi.testclient import TestClient
from privrag.client import PrivRAGClient
from privrag.scoring import EncryptedScorer, normalize
from privrag.server.app import create_app

docs = normalize(np.random.randn(1000, 64))  # stand-in for document embeddings
server = TestClient(create_app(EncryptedScorer(docs)))
client = PrivRAGClient(server)  # secret key stays here
print(client.search(normalize(np.random.randn(64)), k=5))
```

## Tech stack

| Layer | Library | Role |
|---|---|---|
| Homomorphic encryption | [TenSEAL](https://github.com/OpenMined/TenSEAL) (Microsoft SEAL) | CKKS, encrypted vector × plaintext matrix |
| HE (comparison, S5) | [OpenFHE](https://github.com/openfheorg/openfhe-development) | Second CKKS implementation, scheme switching |
| HE (bonus) | [Concrete ML / TFHE-rs](https://github.com/zama-ai) | TFHE for encrypted comparisons / top-k |
| Embeddings | [sentence-transformers](https://www.sbert.net/) | Local embeddings (MiniLM, multilingual-e5) |
| Reduction | scikit-learn | Optional PCA to 128 / 64 dims (comparison runs) |
| Storage | Postgres 16 + [pgvector](https://github.com/pgvector/pgvector) | Corpus, embeddings, plaintext baseline |
| API | FastAPI + Uvicorn | Encrypted scoring server |
| Evaluation | [BEIR](https://github.com/beir-cellar/beir) | Datasets with relevance judgments, nDCG@10 |
| Generation | [Ollama](https://ollama.com/) | Local LLM, nothing leaves the machine |
| Demo | Streamlit | Client view vs server view |

Every library, its version, why it was chosen and its pitfalls: [docs/libraries.md](docs/libraries.md).

## Repository layout

```
src/privrag/
  config.py          CKKS parameters shared by client and server
  crypto/ckks.py     TenSEAL wrapper (context, public context, (de)serialisation)
  scoring.py         plaintext baseline + EncryptedScorer (block-wise matmul)
  server/app.py      FastAPI: /v1/session, /v1/score
  client/sdk.py      PrivRAGClient: keygen, encrypt, decrypt, top-k
  client/app.py      Streamlit demo (S6)
  embeddings.py      sentence-transformers + PCA
  data/beir.py       BEIR loader
  eval/metrics.py    nDCG@k, Recall@k, top-k overlap
  eval/retrieval.py  evaluation loop shared by plaintext and encrypted paths
  storage/postgres.py  pgvector storage (S2)
  check.py           S1 go/no-go benchmark (`privrag-check`)
scripts/evaluate.py  retrieval quality on BEIR, plaintext vs encrypted
tests/               CKKS, scoring, metrics, end-to-end client/server
db/init.sql          schema (pgvector)
docs/                threat model, libraries, roadmap, related work, decisions
```

## Documentation

- [Threat model](docs/threat-model.md)
- [Libraries: choices, versions, pitfalls](docs/libraries.md)
- [Roadmap and metrics](docs/roadmap.md)
- [Related work](docs/related-work.md) — Tiptoe, PIR-RAG, ppRAG, encrypted databases
- [Architecture decision records](docs/decisions/)

## Limitations (honest list)

- Retrieval quality is bounded by the embedding model (and by PCA when used); encryption itself adds
  ~1e-7 error, which does not change rankings.
- Latency is in seconds, not milliseconds, and grows linearly with the corpus.
- The Galois keys (19 MB) make the first request heavy.
- Fetching the chosen documents currently reveals which ones were chosen (fixed in S4).
- The corpus is visible to the server by design.

## License

MIT — see [LICENSE](LICENSE).
