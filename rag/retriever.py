"""Vector store (numpy, persisted to disk) and retriever over guide sections."""
import pickle
from dataclasses import dataclass

import numpy as np

from .. import config
from .embeddings import get_embedder
from .guide_parser import Section, parse_guide

INDEX_FILE = config.INDEX_DIR / "index.pkl"


@dataclass
class Hit:
    section: Section
    score: float


def build_index(guide_path=None, backend=None, persist=True):
    sections = parse_guide(guide_path or config.GUIDE_PATH)
    backend = backend or config.EMBEDDING_BACKEND
    embedder = get_embedder(backend)
    matrix = embedder.fit_transform([s.retrieval_text for s in sections])
    index = {"backend": backend, "sections": sections, "matrix": matrix, "embedder": embedder}
    if persist:
        config.INDEX_DIR.mkdir(parents=True, exist_ok=True)
        with open(INDEX_FILE, "wb") as f:
            pickle.dump(index, f)
    return index


class Retriever:
    def __init__(self, index=None):
        if index is None:
            if INDEX_FILE.exists():
                with open(INDEX_FILE, "rb") as f:
                    index = pickle.load(f)
            else:
                index = build_index()
        self.index = index
        self.sections = {s.id: s for s in index["sections"]}

    def search(self, query: str, k: int = 3):
        q = self.index["embedder"].transform([query])[0]
        m = self.index["matrix"]
        denom = (np.linalg.norm(m, axis=1) * (np.linalg.norm(q) or 1.0))
        denom[denom == 0] = 1.0
        scores = (m @ q) / denom
        order = np.argsort(-scores)[:k]
        return [Hit(self.index["sections"][i], float(scores[i])) for i in order]

    def best(self, query: str):
        """Top section, or None when nothing clears MIN_RETRIEVAL_SCORE (guide has no relevant info)."""
        hits = self.search(query, k=1)
        if not hits or hits[0].score < config.MIN_RETRIEVAL_SCORE:
            return None
        return hits[0]

    def get(self, section_id: str):
        return self.sections.get(section_id)


_default = None


def get_retriever() -> Retriever:
    global _default
    if _default is None:
        _default = Retriever()
    return _default
