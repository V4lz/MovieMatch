"""Carga plots y reseñas desde MongoDB a ChromaDB con IDs compartidos (CHROMA-01/02/06/07)."""
import os
import re

from dotenv import load_dotenv

from .client import get_plot_collection, get_review_collection

load_dotenv()


def genre_flag(genre: str) -> str:
    """'Science Fiction' -> 'genre_science_fiction' (clave de metadata booleana para filtrar)."""
    return "genre_" + re.sub(r"[^a-z0-9]+", "_", genre.lower()).strip("_")


# ---------- lectura desde MongoDB (nombres de campo según el diseño intermedio) ----------
def _mongo_db():
    from pymongo import MongoClient
    client = MongoClient(os.environ["MONGODB_URI"])
    return client, client[os.getenv("MONGODB_DATABASE", "moviematch")]


def load_movies():
    client, db = _mongo_db()
    try:
        return list(db["movies"].find({"description": {"$exists": True, "$ne": ""}}))
    finally:
        client.close()


def load_reviews():
    client, db = _mongo_db()
    try:
        return list(db["ratings"].find({"review": {"$exists": True, "$nin": [None, ""]}}))
    finally:
        client.close()


# ---------- construcción de registros ----------
def plot_record(m: dict) -> dict:
    genres = m.get("genres") or []
    meta = {"movie_id": str(m["_id"]), "title": m["title"]}
    if genres:
        meta["genre"] = genres[0]                      # género principal (diseño intermedio)
        for g in genres:                               # banderas para filtrar por cualquier género
            meta[genre_flag(g)] = True
    if m.get("releaseYear") is not None:
        meta["release_year"] = int(m["releaseYear"])
    if m.get("contentType"):
        meta["content_type"] = m["contentType"]
    # El texto vectorizado es SOLO la sinopsis; título y géneros van como metadata.
    return {"id": str(m["_id"]), "document": m["description"], "metadata": meta}


def review_record(r: dict) -> dict:
    meta = {"review_id": str(r["_id"]), "movie_id": str(r["movieId"])}
    if r.get("rating") is not None:
        meta["rating"] = int(r["rating"])
    return {"id": str(r["_id"]), "document": r["review"], "metadata": meta}


def _upsert(col, records):
    if records:
        col.upsert(ids=[r["id"] for r in records],
                   documents=[r["document"] for r in records],
                   metadatas=[r["metadata"] for r in records])
    return len(records)


def ingest_plots(movies=None) -> int:
    movies = movies if movies is not None else load_movies()
    return _upsert(get_plot_collection(), [plot_record(m) for m in movies])


def ingest_reviews(reviews=None) -> int:
    reviews = reviews if reviews is not None else load_reviews()
    return _upsert(get_review_collection(), [review_record(r) for r in reviews])


def ingest_all() -> dict:
    return {"plots": ingest_plots(), "reviews": ingest_reviews()}


# ---------- CRUD (CHROMA-06 actualizar, CHROMA-07 eliminar) ----------
def upsert_plot(movie: dict):
    _upsert(get_plot_collection(), [plot_record(movie)])


def upsert_review(rating_doc: dict):
    _upsert(get_review_collection(), [review_record(rating_doc)])


def get_plot(movie_id: str):
    r = get_plot_collection().get(ids=[movie_id])
    return {"id": r["ids"][0], "document": r["documents"][0], "metadata": r["metadatas"][0]} if r["ids"] else None


def delete_plot(movie_id: str):
    get_plot_collection().delete(ids=[movie_id])
    get_review_collection().delete(where={"movie_id": movie_id})  # reseñas de ese título


def delete_review(review_id: str):
    get_review_collection().delete(ids=[review_id])
