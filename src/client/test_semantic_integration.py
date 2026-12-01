"""ChromaDB + MongoDB + Cassandra: búsqueda semántica, evento de búsqueda y clic en recomendación semántica.
Requisitos: Docker con Cassandra arriba, `python -m src.chromadb.cli ingest` ya ejecutado.
Ejecutar:  python src/client/test_semantic_integration.py
"""
from datetime import datetime, timezone

from src.client.integration import (
    cassandra_module,
    get_semantic_recommendations_integrated,
    mongo_operations,
    record_recommendation_click,
)

USER = "user_001"
QUERY = "explorers travel through space to save humanity"


def report(ok, text):
    print(f"[{'PASS' if ok else 'FAIL'}] {text}")


def cassandra_rows(category):
    month = datetime.now(timezone.utc).strftime("%Y-%m")
    cluster = cassandra_module.connect()
    try:
        session = cluster.connect("moviematch")
        try:
            return cassandra_module.ActivityStore(session).category(USER, month, category)
        finally:
            session.shutdown()
    finally:
        cluster.shutdown()


def main():
    searches_before = sum(1 for r in cassandra_rows("searches") if r["search_text"] == QUERY)

    results = get_semantic_recommendations_integrated(USER, QUERY, n_results=3)
    report(len(results) > 0, f"la búsqueda semántica devolvió {len(results)} resultado(s)")
    for r in results:
        print(f"   {r['movie_id']} - {r['title']} (similitud {r['similarity']})")

    in_mongo = all(mongo_operations.db.movies.find_one({"_id": r["movie_id"]}) for r in results)
    report(in_mongo, "todos los IDs devueltos existen en MongoDB movies")

    searches_after = sum(1 for r in cassandra_rows("searches") if r["search_text"] == QUERY)
    report(searches_after == searches_before + 1, "Cassandra registró search_submitted")

    if results:
        click = record_recommendation_click(USER, results[0]["movie_id"], "semantic")
        clicks = cassandra_rows("clicks")
        found = any(str(r["event_id"]) == click["event_id"] and r["recommendation_method"] == "semantic"
                    for r in clicks)
        report(found, f"Cassandra registró recommendation_clicked (semantic) para {results[0]['movie_id']}")

    off = get_semantic_recommendations_integrated(USER, "how to bake sourdough bread at home", record_search=False)
    print(f"[{'PASS' if not off else 'WARN'}] consulta sin relación -> {len(off)} resultado(s)")


if __name__ == "__main__":
    main()

