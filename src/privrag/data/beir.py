"""BEIR datasets loader (requires the ``eval`` extra: ``pip install -e '.[eval]'``).

Recommended progression (sizes from the BEIR wiki):
- scifact   : 5K docs, 300 queries      -> fast iteration
- nfcorpus  : 3.6K docs, 323 queries    -> health-themed demo story
- arguana   : 8.67K docs, 1,406 queries -> intermediate quality check
- fiqa      : 57K docs, 648 queries     -> scaling curve (finance)
"""

from __future__ import annotations

from pathlib import Path

BEIR_URL = "https://public.ukp.informatik.tu-darmstadt.de/thakur/BEIR/datasets/{name}.zip"


def load(name: str, data_dir: str | Path = "data/beir", split: str = "test"):
    """Download (once) and load a BEIR dataset.

    Returns ``(corpus, queries, qrels)``:
    - corpus:  {doc_id: {"title": str, "text": str}}
    - queries: {query_id: str}
    - qrels:   {query_id: {doc_id: relevance}}
    """
    from beir import util
    from beir.datasets.data_loader import GenericDataLoader

    data_dir = Path(data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)
    path = data_dir / name
    if not path.exists():
        util.download_and_unzip(BEIR_URL.format(name=name), str(data_dir))
    return GenericDataLoader(data_folder=str(path)).load(split=split)
