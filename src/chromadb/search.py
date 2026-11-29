"""Búsqueda semántica (CHROMA-03/04/05) y RAG con fuentes y respuesta sin resultados."""
import os

from .client import get_plot_collection, get_review_collection
from .ingest import genre_flag

# Distancia coseno (0 = idéntico). Mayor que el umbral => no relevante. AFINAR con pruebas reales.
MAX_DISTANCE = float(os.getenv("CHROMA_MAX_DISTANCE", "0.65"))
NO_RESULT_MESSAGE = (
    "No encontré películas o series relacionadas con tu búsqueda en el catálogo de MovieMatch. "
    "Prueba con otra descripción, género o tema."
)


def _where(conds):
    return None if not conds else conds[0] if len(conds) == 1 else {"$and": conds}


def search_plots(query, n_results=3, genre=None, year_from=None, year_to=None):
    conds = []
    if genre:
        conds.append({genre_flag(genre): True})
    if year_from is not None:
        conds.append({"release_year": {"$gte": int(year_from)}})
    if year_to is not None:
        conds.append({"release_year": {"$lte": int(year_to)}})
    res = get_plot_collection().query(query_texts=[query], n_results=n_results, where=_where(conds))
    hits = []
    for i, d, doc, meta in zip(res["ids"][0], res["distances"][0], res["documents"][0], res["metadatas"][0]):
        if d <= MAX_DISTANCE:
            hits.append({"movie_id": meta.get("movie_id", i), "title": meta.get("title"),
                         "distance": round(d, 4), "similarity": round(1 - d, 4), "snippet": doc})
    return hits  # movie_id => buscar el detalle en MongoDB `movies._id`


def search_reviews(query, n_results=5, min_rating=None):
    where = {"rating": {"$gte": int(min_rating)}} if min_rating is not None else None
    res = get_review_collection().query(query_texts=[query], n_results=n_results, where=where)
    best = {}  # una entrada por película, con su reseña más cercana
    for i, d, doc, meta in zip(res["ids"][0], res["distances"][0], res["documents"][0], res["metadatas"][0]):
        if d <= MAX_DISTANCE and (meta["movie_id"] not in best or d < best[meta["movie_id"]]["distance"]):
            best[meta["movie_id"]] = {"movie_id": meta["movie_id"], "review_id": i, "rating": meta.get("rating"),
                                      "distance": round(d, 4), "similarity": round(1 - d, 4), "snippet": doc}
    return sorted(best.values(), key=lambda h: h["distance"])


def ask(query, source="plot", n_results=3, genre=None):
    """RAG: recupera fragmentos, los pasa al LLM y devuelve respuesta + fuentes."""
    hits = search_plots(query, n_results, genre=genre) if source == "plot" else search_reviews(query, n_results)
    if not hits:  # no se llama al LLM
        return {"answer": NO_RESULT_MESSAGE, "sources": []}

    context = "\n".join(f"[{h['movie_id']}] {h.get('title') or ''}: {h['snippet']}" for h in hits)
    prompt = (
        "Eres el asistente de recomendaciones de MovieMatch. Responde SOLO con base en los fragmentos "
        "siguientes y cita los IDs entre corchetes. Si no alcanzan para responder, di que no hay "
        f"información suficiente.\n\nFragmentos:\n{context}\n\nPregunta: {query}"
    )
    from anthropic import Anthropic
    msg = Anthropic().messages.create(model=os.getenv("LLM_MODEL", "claude-sonnet-4-6"),
                                      max_tokens=500, messages=[{"role": "user", "content": prompt}])
    return {"answer": msg.content[0].text,
            "sources": [{"movie_id": h["movie_id"], "title": h.get("title"), "similarity": h["similarity"]}
                        for h in hits]}
