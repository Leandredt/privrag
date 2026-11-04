# Related work

## Private search and private RAG

- **Tiptoe** — Henzinger et al., *Private Web Search with Tiptoe*, SOSP 2023
  ([ePrint 2023/1438](https://eprint.iacr.org/2023/1438)). Private nearest-neighbour search
  over semantic embeddings with linearly homomorphic encryption; 360M pages, 2.7 s
  end-to-end on 45 servers; best-match average rank 7.7 vs 2.3 for non-private neural
  search. Closest design to this project.
- **PIR-RAG** ([arXiv 2509.21325](https://arxiv.org/abs/2509.21325)) — semantic clustering,
  then lattice-based PIR fetches a whole cluster. Hides the query from the server; lower
  quality than a graph-based baseline, downloads up to ~475 MB.
- **ppRAG / CAPRISE** ([arXiv 2601.12331](https://arxiv.org/abs/2601.12331)) — symmetric
  encryption that reveals only the ordering of distances. Fast, but leaks that ordering:
  the speed/leakage trade-off FHE avoids.
- **Apple** uses homomorphic encryption in production for private lookups
  (e.g. Live Caller ID Lookup, Enhanced Visual Search).

## Encrypted inference

- **Zama**, *Towards Encrypted Large Language Models with FHE* (Hugging Face blog): one
  attention head of GPT-2 under TFHE, 4-bit quantisation keeping 96% accuracy, 11,622
  programmable bootstraps for a 6-token sequence. Full LLM inference under FHE is not
  practical yet, hence our choice to encrypt retrieval only and generate locally.

## Encrypted databases

CryptDB (onion encryption: order-preserving, additive HE), encrypted-mongodb, Prisma/DB,
TimeCrypt, ZeroDB. They protect stored data and support equality, range or sum queries,
generally through property-preserving encryption that leaks order or frequency. None
supports vector similarity. Our setting is the reverse: plaintext corpus, encrypted query.

## Course material

Lattice-based cryptography (LWE, Ring-LWE, SIS) and homomorphic encryption
(GSW-style construction, noise growth, bootstrapping), ESILV A5 Post-Quantum Cryptography.
Resources given: PQClean, Open Quantum Safe, awesome-he, HElib, SEAL, HEAAN, PALISADE.
