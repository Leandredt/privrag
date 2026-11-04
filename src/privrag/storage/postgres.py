"""Postgres + pgvector storage (requires the ``server`` extra).

Status: skeleton for milestone S2, not yet exercised by the test suite.

Postgres only *stores* the corpus (documents, embeddings) and serves the plaintext
baseline. The encrypted path cannot use pgvector's search or indexes: the server
loads the matrix and runs ``EncryptedScorer`` itself.
"""

from __future__ import annotations

import os
from collections.abc import Iterable

import numpy as np

DEFAULT_DSN = "postgresql://privrag:privrag@localhost:5432/privrag"


def connect(dsn: str | None = None):
    import psycopg
    from pgvector.psycopg import register_vector

    conn = psycopg.connect(dsn or os.environ.get("PRIVRAG_DSN", DEFAULT_DSN))
    register_vector(conn)
    return conn


def upsert_documents(conn, rows: Iterable[tuple[str, str, str, np.ndarray]]) -> None:
    """rows: (doc_id, title, text, embedding)."""
    with conn.cursor() as cur:
        cur.executemany(
            """
            INSERT INTO documents (doc_id, title, body, embedding)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (doc_id) DO UPDATE
              SET title = EXCLUDED.title, body = EXCLUDED.body, embedding = EXCLUDED.embedding
            """,
            [(d, t, b, np.asarray(e, dtype=np.float32)) for d, t, b, e in rows],
        )
    conn.commit()


def load_matrix(conn) -> tuple[list[str], np.ndarray]:
    """All embeddings in a stable order (doc_id), for the encrypted scorer."""
    with conn.cursor() as cur:
        cur.execute("SELECT doc_id, embedding FROM documents ORDER BY doc_id")
        rows = cur.fetchall()
    ids = [r[0] for r in rows]
    matrix = np.vstack([np.asarray(r[1], dtype=float) for r in rows]) if rows else np.empty((0, 0))
    return ids, matrix


def plaintext_search(conn, query: np.ndarray, k: int = 10) -> list[tuple[str, float]]:
    """Baseline search in the clear (pgvector ``<#>`` = negative inner product)."""
    with conn.cursor() as cur:
        cur.execute(
            "SELECT doc_id, -(embedding <#> %s) AS score FROM documents "
            "ORDER BY embedding <#> %s LIMIT %s",
            (np.asarray(query, dtype=np.float32), np.asarray(query, dtype=np.float32), k),
        )
        return [(r[0], float(r[1])) for r in cur.fetchall()]


def fetch_documents(conn, doc_ids: list[str]) -> dict[str, tuple[str, str]]:
    """Fetch the text of the chosen documents.

    Privacy note: this request reveals WHICH documents the client wants, hence part
    of the query (access-pattern leakage). Milestone S4 replaces it with
    cluster download or PIR.
    """
    with conn.cursor() as cur:
        cur.execute("SELECT doc_id, title, body FROM documents WHERE doc_id = ANY(%s)", (doc_ids,))
        return {r[0]: (r[1], r[2]) for r in cur.fetchall()}
