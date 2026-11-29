
from integration import (
    mongo_operations,
    cassandra_module,
    dgraph_module
)

print("\n================================")
print(" MOVIEMATCH - INTEGRATION CHECK")
print("================================\n")

results = {}


# 1. MongoDB
try:
    mongo_operations.db.command("ping")
    results["MongoDB"] = True
    print("[OK] MongoDB connection successful")

except Exception as error:
    results["MongoDB"] = False
    print(f"[ERROR] MongoDB: {error}")


# 2. Cassandra
cluster = None
session = None

try:
    cluster = cassandra_module.connect()
    session = cluster.connect("moviematch")

    session.execute("SELECT release_version FROM system.local")

    results["Cassandra"] = True
    print("[OK] Cassandra connection successful")

except Exception as error:
    results["Cassandra"] = False
    print(f"[ERROR] Cassandra: {error}")

finally:
    if session:
        session.shutdown()

    if cluster:
        cluster.shutdown()


# 3. Dgraph
graph = None

try:
    graph = dgraph_module.MovieGraph()

    graph.query(
        "{ q(func: uid(0x1)) { uid } }",
        {}
    )

    results["Dgraph"] = True
    print("[OK] Dgraph connection successful")

except Exception as error:
    results["Dgraph"] = False
    print(f"[ERROR] Dgraph: {error}")

finally:
    if graph:
        graph.close()


# 4. ChromaDB
try:
    from integration import load_chroma

    chroma_client, _, _ = load_chroma()

    plots = chroma_client.get_plot_collection().count()
    expected = mongo_operations.db.movies.count_documents(
        {"description": {"$exists": True, "$ne": ""}}
    )

    if plots != expected:
        raise RuntimeError(
            f"{plots} plot embeddings but {expected} titles in MongoDB. "
            "Run: python -m src.chromadb.cli ingest"
        )

    results["ChromaDB"] = True
    print(f"[OK] ChromaDB connection successful ({plots} plot embeddings)")

except Exception as error:
    results["ChromaDB"] = False
    print(f"[ERROR] ChromaDB: {error}")


# FINAL RESULT
print("\n================================")
print(" FINAL RESULTS")
print("================================")

for database, status in results.items():
    print(f"{database}: {'PASSED' if status else 'FAILED'}")

if all(results.values()):
    print("\nAll database connections are working!")

else:
    print("\nSome database connections need attention.")
