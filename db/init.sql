-- Executed once, when the Postgres volume is created.
CREATE EXTENSION IF NOT EXISTS vector;

-- One row per document. `embedding` holds the reduced, L2-normalised vector
-- (e.g. 64 dims after PCA). No fixed dimension, so the PCA size can change;
-- exact search is fine at the corpus sizes of this project (no ANN index).
CREATE TABLE IF NOT EXISTS documents (
    doc_id     TEXT PRIMARY KEY,
    title      TEXT,
    body       TEXT NOT NULL,
    embedding  vector,
    cluster_id INTEGER, -- filled at milestone S4 (cluster-based private fetch)
    created_at TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX IF NOT EXISTS documents_cluster_idx ON documents (cluster_id);
