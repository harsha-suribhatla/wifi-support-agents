"""Embedding backends. Default is TF-IDF (offline, no downloads); sentence-transformers is optional."""
import numpy as np


class TfidfEmbedder:
    name = "tfidf"

    def __init__(self):
        from sklearn.feature_extraction.text import TfidfVectorizer
        self.vec = TfidfVectorizer(ngram_range=(1, 2), stop_words="english", sublinear_tf=True)

    def fit_transform(self, texts):
        return self.vec.fit_transform(texts).toarray()

    def transform(self, texts):
        return self.vec.transform(texts).toarray()


class SentenceTransformerEmbedder:
    name = "sentence-transformers"

    def __init__(self, model="all-MiniLM-L6-v2"):
        from sentence_transformers import SentenceTransformer  # optional dependency
        self.model = SentenceTransformer(model)

    def fit_transform(self, texts):
        return self.transform(texts)

    def transform(self, texts):
        return np.asarray(self.model.encode(list(texts), normalize_embeddings=True))


def get_embedder(backend: str):
    if backend == "sentence-transformers":
        return SentenceTransformerEmbedder()
    return TfidfEmbedder()
