"""Conexión a ChromaDB y las dos colecciones del diseño (plot y review)."""
import os

import chromadb
from chromadb.utils import embedding_functions
from dotenv import load_dotenv

load_dotenv()

EMBEDDING_MODEL = os.getenv("CHROMA_EMBEDDING_MODEL", "all-MiniLM-L6-v2")  # 384 dimensiones
PLOT_COLLECTION = os.getenv("CHROMA_PLOT_COLLECTION", "movie_plot_embeddings")
REVIEW_COLLECTION = os.getenv("CHROMA_REVIEW_COLLECTION", "movie_review_embeddings")
DISTANCE_METRIC = "cosine"


def get_client():
    host = os.getenv("CHROMA_HOST")
    if host:  # servidor Chroma remoto (opcional)
        return chromadb.HttpClient(host=host, port=int(os.getenv("CHROMA_PORT", "8000")))
    return chromadb.PersistentClient(path=os.getenv("CHROMA_PERSIST_DIRECTORY", "./data/chroma"))


def _collection(name, client=None):
    client = client or get_client()
    embed_fn = embedding_functions.SentenceTransformerEmbeddingFunction(model_name=EMBEDDING_MODEL)
    return client.get_or_create_collection(
        name=name, embedding_function=embed_fn, metadata={"hnsw:space": DISTANCE_METRIC}
    )


def get_plot_collection(client=None):
    return _collection(PLOT_COLLECTION, client)


def get_review_collection(client=None):
    return _collection(REVIEW_COLLECTION, client)
