# Libraries: choices, versions, pitfalls

Status of each library as checked in November 2026. "Verified" means tested in this
repository; "to verify" means documented upstream but not yet tested here.

## 1. Homomorphic encryption

### TenSEAL — main library

- **What:** Python library for homomorphic operations on tensors, built on Microsoft SEAL
  (C++). Apache-2.0. Version used: **0.3.18** (released 12 September 2026).
- **Schemes:** CKKS (approximate real numbers) and BFV (exact integers).
- **What we use:** `ckks_vector`, `CKKSVector.matmul` (encrypted vector × plaintext
  matrix), `Context.make_context_public`, serialisation of contexts and vectors.
- **Install:** `pip install tenseal`. Wheels for Python 3.11–3.14 on Linux (x86-64,
  aarch64), Windows x64 and **macOS 14+ on Apple Silicon**. No wheel for Intel Macs.
- **Parameters:** N = 8192 (4,096 slots), modulus chain [60, 40, 60] = 160 bits,
  scale 2^40 (decision 0005). 160 ≤ 218 bits, the bound of the HomomorphicEncryption.org standard for
  128-bit security at N = 8192. SEAL rejects insecure parameters by default.
- **Pitfalls (verified):**
  - `matmul` whose output exceeds the slot count **does not raise and returns wrong
    values** (error ≈ 4 at 4,097 outputs, ≈ 25 at 6,000). Hence blocks of ≤ 4,096
    documents, enforced in `EncryptedScorer` and covered by
    `test_tenseal_matmul_is_silently_wrong_beyond_slots`.
  - `matmul` also **returns wrong values without raising when the dimension does not divide
    the slot count** (e.g. 100 or 384 for 4,096 slots): every output position beyond
    `slots - dim` is wrong (error 1e-3 to 0.3). Blocks are capped at `slots - dim + 1`
    documents in that case. Found on SciFact at 384 dimensions (December 2026), covered by
    `test_dim_not_dividing_slots_scores_correctly`.
  - Galois keys make the public context ≈ 19 MB: send it once per session.
- **Pitfalls (upstream docs):** Docker images unmaintained since v0.3.4 (2021); source
  build fails with AppleClang ≥ 17 (use the wheel) and with CMake ≥ 4 without
  `CMAKE_POLICY_VERSION_MINIMUM=3.5`; no bootstrapping (not needed here).

### OpenFHE — comparison (S5)

- **What:** general-purpose C++ FHE library, successor of PALISADE. BGV, BFV, CKKS,
  FHEW/TFHE, bootstrapping, scheme switching (CKKS ↔ FHEW, useful for encrypted
  comparisons / top-k — to verify on the installed version).
- **Install on macOS:** build from source with CMake; Homebrew provides `cmake` and
  `libomp`. The official macOS page does not mention Apple Silicon. Python bindings
  live in a separate repository (`openfhe-python`), installation to verify.
- **Why later:** more control (security levels, `EvalInnerProduct`, hoisted rotations) but
  costlier to install; we first secure the result with TenSEAL.

### Zama stack (Concrete, Concrete ML, TFHE-rs) — bonus

- **What:** TFHE-based tools. Concrete ML runs scikit-learn / PyTorch models on encrypted
  inputs; TFHE-rs is the Rust library. The Hugging Face page `zama-fhe` hosts demos and
  pre-compiled models, it is not a library.
- **CKKS vs TFHE:** CKKS packs thousands of reals per ciphertext and is efficient for dot
  products; TFHE works on small exact integers, one value per ciphertext, with a
  programmable bootstrapping at each operation, efficient for comparisons and non-linear
  functions. Hence CKKS for scoring and, as a bonus, TFHE for an encrypted top-k.
- **To verify:** Apple Silicon support of Concrete ML.

### Plan B libraries (from awesome-he)

- **Lattigo** (Go): BFV/BGV/CKKS; Go compiles natively on Apple Silicon.
- **Pyfhel**: Python wrapper over SEAL / HElib / PALISADE.

## 2. Retrieval and data

| Library | Use | Notes |
|---|---|---|
| sentence-transformers | Local embeddings | `all-MiniLM-L6-v2` (384 d, English); `intfloat/multilingual-e5-small` (384 d, needs "query: " / "passage: " prefixes). Uses `mps` on Apple Silicon. |
| scikit-learn | Optional PCA 384 → 128 / 64 | Fitted on the corpus, applied to queries; re-normalise after PCA. |
| BEIR | Datasets + qrels | SciFact 5K docs / 300 queries, NFCorpus 3.6K / 323, ArguAna 8.67K / 1,406, FiQA 57K / 648. |
| Postgres 16 + pgvector | Storage, plaintext baseline | Image `pgvector/pgvector:pg16`. pgvector's index cannot serve the encrypted path: the server scans blocks itself. |
| psycopg 3 + `pgvector` (Python) | DB access | `register_vector` adapts NumPy arrays. |

## 3. Application

| Library | Use |
|---|---|
| FastAPI + Uvicorn | Scoring server: `/v1/session` (public context), `/v1/score` (encrypted query) |
| httpx | Client HTTP calls (and FastAPI `TestClient`) |
| Streamlit | Demo: client view vs server view |
| Ollama | Local LLM for answer generation (7–8B quantised models fit in 24 GB) |

## 4. Private document fetch (S4)

| Option | Status |
|---|---|
| Cluster download (PIR-RAG style) | Default plan: simple, leaks only the cluster size |
| blyss (Rust PIR, Python bindings) | To evaluate; maintenance to verify |
| YPIR | Requires AVX-512 on Ubuntu: will not run natively on a Mac |

## 5. Not used (and why)

CryptDB, encrypted-mongodb, Prisma/DB, TimeCrypt, ZeroDB (listed in awesome-he): they
encrypt stored data and answer equality / range / sum queries, often with encryption
that leaks order or frequency, and none supports vector similarity. ZeroDB is archived
(May 2025). They are cited in [related-work.md](related-work.md).
