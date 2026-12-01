"""Verifica ChromaDB contra MongoDB: IDs compartidos, búsqueda semántica, filtro de género y caso sin resultados.
Antes:  python -m src.chromadb.cli ingest
Luego:  python src/client/test_chroma_search.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # raíz del proyecto

from src.chromadb.client import get_plot_collection, get_review_collection
from src.chromadb.ingest import load_movies
from src.chromadb.search import MAX_DISTANCE, search_plots


def report(ok, text):
    print(f"[{'PASS' if ok else 'FAIL'}] {text}")


def main():
    movies = load_movies()
    mongo_ids = {str(m["_id"]) for m in movies}
    chroma_ids = set(get_plot_collection().get()["ids"])

    report(mongo_ids == chroma_ids,
           f"IDs de ChromaDB == IDs de MongoDB ({len(chroma_ids)} vs {len(mongo_ids)})")
    if mongo_ids != chroma_ids:
        print("   solo en Mongo :", sorted(mongo_ids - chroma_ids))
        print("   solo en Chroma:", sorted(chroma_ids - mongo_ids))

    # Auto-recuperación: la sinopsis de una película debe devolverla en primer lugar
    sample = movies[0]
    hits = search_plots(sample["description"], n_results=3)
    report(bool(hits) and hits[0]["movie_id"] == str(sample["_id"]),
           f"búsqueda con la sinopsis de {sample['_id']} la devuelve primero "
           f"({hits[0]['movie_id'] if hits else 'sin resultados'})")

    # Consulta temática: ¿devuelve algo coherente?
    hits = search_plots("explorers travel through space to save humanity", n_results=3)
    print("[INFO] 'space ... humanity' ->", [(h["movie_id"], h["similarity"]) for h in hits])

    # Filtro de género: todo lo devuelto debe tener "Sci-Fi" en MongoDB
    sci = {str(m["_id"]) for m in movies if "Sci-Fi" in m.get("genres", [])}
    hits = search_plots("a story about technology and reality", n_results=15, genre="Sci-Fi")
    if hits:
        report({h["movie_id"] for h in hits} <= sci, f"filtro genre='Sci-Fi' devuelve solo Sci-Fi ({len(hits)} resultados)")
    else:
        print("[WARN] el filtro de género no devolvió resultados (revisar CHROMA_MAX_DISTANCE)")

    # Consulta ajena al catálogo: informativa, sirve para afinar CHROMA_MAX_DISTANCE
    off = search_plots("how to bake sourdough bread at home", n_results=3)
    print(f"[{'PASS' if not off else 'WARN'}] consulta sin relación -> {len(off)} resultado(s) (umbral {MAX_DISTANCE})")

    print(f"[INFO] reseñas indexadas: {get_review_collection().count()}")


if __name__ == "__main__":
    main()

