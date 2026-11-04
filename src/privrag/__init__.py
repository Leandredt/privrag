"""PrivRAG: private retrieval for RAG with CKKS homomorphic encryption.

The client embeds and encrypts its query; the server computes similarity scores
against a plaintext corpus without ever seeing the query; the client decrypts the
scores, picks the top-k documents and generates the answer locally.
"""

from privrag.config import CKKSParams

__all__ = ["CKKSParams"]
__version__ = "0.1.0"
