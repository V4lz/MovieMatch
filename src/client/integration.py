
import importlib.util
import sys
from pathlib import Path


# ============================================================
# PROJECT PATHS AND MODULE LOADING
# ============================================================

ROOT = Path(__file__).resolve().parents[2]


def load_module(module_name, file_path):
    spec = importlib.util.spec_from_file_location(
        module_name, file_path
    )

    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)

    return module


# MongoDB
MONGO_PATH = ROOT / "src" / "mongodb"
sys.path.insert(0, str(MONGO_PATH))

mongo_operations = load_module(
    "mongo_operations",
    MONGO_PATH / "operations.py"
)

mongo_queries = load_module(
    "mongo_queries",
    MONGO_PATH / "queries.py"
)

# Cassandra
cassandra_module = load_module(
    "cassandra_client",
    ROOT / "src" / "cassandra" / "client.py"
)

# Dgraph
dgraph_module = load_module(
    "dgraph_client",
    ROOT / "src" / "dgraph" / "client.py"
)


# ChromaDB (lazy import: the other scripts do not need chromadb or
# sentence-transformers installed just to import this file)
def load_chroma():
    if str(ROOT) not in sys.path:
        sys.path.append(str(ROOT))

    from src.chromadb import client, ingest, search

    return client, ingest, search


# ============================================================
# 1. INTEGRATED RATING OPERATION
# MongoDB + Cassandra + Dgraph
# ============================================================

def save_rating_integrated(user_id, movie_id, rating, review=None):

    if type(rating) is not int or not 1 <= rating <= 5:
        raise ValueError("Rating must be an integer from 1 to 5")

    db = mongo_operations.db

    if db.users.find_one({"_id": user_id}) is None:
        raise ValueError(f"User {user_id} does not exist")

    if db.movies.find_one({"_id": movie_id}) is None:
        raise ValueError(f"Movie {movie_id} does not exist")

    previous = db.ratings.find_one({
        "userId": user_id,
        "movieId": movie_id
    })

    event_type = "rating_updated" if previous else "rating_added"
    previous_rating = previous["rating"] if previous else None

    # MongoDB
    mongo_result = mongo_operations.save_rating(
        user_id, movie_id, rating, review
    )

    # Cassandra
    cluster = cassandra_module.connect()

    try:
        session = cluster.connect("moviematch")

        try:
            store = cassandra_module.ActivityStore(session)

            event = cassandra_module.Event.create(
                user_id,
                event_type,
                movie_id=movie_id,
                previous_rating=previous_rating,
                new_rating=rating
            )

            store.record(event)

        finally:
            session.shutdown()

    finally:
        cluster.shutdown()

    # Dgraph
    graph = dgraph_module.MovieGraph()

    try:
        graph.save_rating(user_id, movie_id, rating)

    finally:
        graph.close()

    return {
        "mongo": mongo_result.acknowledged,
        "cassandra_event": event_type,
        "event_id": str(event.event_id),
        "previous_rating": previous_rating,
        "new_rating": rating,
        "dgraph": True
    }


# ============================================================
# 2. INTEGRATED FAVORITES AND WATCHLIST
# MongoDB + Cassandra
# ============================================================

def update_title_list_integrated(
    user_id, movie_id, list_type, action
):

    if list_type not in ("favorite", "watchlist"):
        raise ValueError("List type must be favorite or watchlist")

    if action not in ("add", "remove"):
        raise ValueError("Action must be add or remove")

    db = mongo_operations.db

    if db.users.find_one({"_id": user_id}) is None:
        raise ValueError(f"User {user_id} does not exist")

    if db.movies.find_one({"_id": movie_id}) is None:
        raise ValueError(f"Movie {movie_id} does not exist")

    # MongoDB
    if action == "add":

        result = mongo_operations.add_title_to_list(
            user_id, movie_id, list_type
        )

        if result.upserted_id is None:
            return {
                "mongo": "already_exists",
                "cassandra": "event_not_created"
            }

        event_type = (
            "favorite_added"
            if list_type == "favorite"
            else "watchlist_added"
        )

    else:

        result = mongo_operations.remove_title_from_list(
            user_id, movie_id, list_type
        )

        if result.deleted_count == 0:
            return {
                "mongo": "not_found",
                "cassandra": "event_not_created"
            }

        event_type = (
            "favorite_removed"
            if list_type == "favorite"
            else "watchlist_removed"
        )

    # Cassandra
    cluster = cassandra_module.connect()

    try:
        session = cluster.connect("moviematch")

        try:
            store = cassandra_module.ActivityStore(session)

            event = cassandra_module.Event.create(
                user_id,
                event_type,
                movie_id=movie_id
            )

            store.record(event)

        finally:
            session.shutdown()

    finally:
        cluster.shutdown()

    return {
        "mongo": "success",
        "cassandra": event_type,
        "event_id": str(event.event_id)
    }


# ============================================================
# 3. INTEGRATED MOVIE VIEWING
# MongoDB + Cassandra
# ============================================================

def view_title_integrated(user_id, movie_id):

    db = mongo_operations.db

    if db.users.find_one({"_id": user_id}) is None:
        raise ValueError(f"User {user_id} does not exist")

    # MongoDB: retrieve movie
    movie = db.movies.find_one({"_id": movie_id})

    if movie is None:
        raise ValueError(f"Movie {movie_id} does not exist")

    # Cassandra: record viewing event
    cluster = cassandra_module.connect()

    try:
        session = cluster.connect("moviematch")

        try:
            store = cassandra_module.ActivityStore(session)

            event = cassandra_module.Event.create(
                user_id,
                "title_viewed",
                movie_id=movie_id
            )

            store.record(event)

        finally:
            session.shutdown()

    finally:
        cluster.shutdown()

    return {
        "movie_id": movie["_id"],
        "title": movie["title"],
        "content_type": movie["contentType"],
        "mongo": "success",
        "cassandra": "title_viewed",
        "event_id": str(event.event_id)
    }


# ============================================================
# 4. INTEGRATED RECOMMENDATIONS
# Dgraph + MongoDB
# ============================================================

def get_recommendations_integrated(user_id, genre=None):

    db = mongo_operations.db

    if db.users.find_one({"_id": user_id}) is None:
        raise ValueError(f"User {user_id} does not exist")

    # Dgraph: calculate recommendations
    graph = dgraph_module.MovieGraph()

    try:
        recommendations = graph.recommend(user_id, genre)

    finally:
        graph.close()

    if not recommendations:
        return []

    # MongoDB: retrieve movie details
    movie_ids = [
        item["movie_id"] for item in recommendations
    ]

    movies = db.movies.find({
        "_id": {"$in": movie_ids}
    })

    movie_lookup = {
        movie["_id"]: movie for movie in movies
    }

    # Combine results
    results = []

    for recommendation in recommendations:

        movie_id = recommendation["movie_id"]
        movie = movie_lookup.get(movie_id)

        if movie is None:
            continue

        results.append({
            **recommendation,
            "description": movie.get("description"),
            "content_type": movie.get("contentType"),
            "release_year": movie.get("releaseYear"),
            "director": movie.get("director"),
            "cast": movie.get("cast"),
            "language": movie.get("language")
        })

    return results


# ============================================================
# 5. INTEGRATED RECOMMENDATION CLICK
# MongoDB + Cassandra
# ============================================================

def record_recommendation_click(
    user_id,
    movie_id,
    recommendation_method="collaborative"
):

    if recommendation_method not in ("collaborative", "semantic"):
        raise ValueError("Invalid recommendation method")

    db = mongo_operations.db

    if db.users.find_one({"_id": user_id}) is None:
        raise ValueError(f"User {user_id} does not exist")

    if db.movies.find_one({"_id": movie_id}) is None:
        raise ValueError(f"Movie {movie_id} does not exist")

    # Cassandra: record recommendation click
    cluster = cassandra_module.connect()

    try:
        session = cluster.connect("moviematch")

        try:
            store = cassandra_module.ActivityStore(session)

            event = cassandra_module.Event.create(
                user_id,
                "recommendation_clicked",
                movie_id=movie_id,
                recommendation_method=recommendation_method
            )

            store.record(event)

        finally:
            session.shutdown()

    finally:
        cluster.shutdown()

    return {
        "user_id": user_id,
        "movie_id": movie_id,
        "cassandra": "recommendation_clicked",
        "recommendation_method": recommendation_method,
        "event_id": str(event.event_id)
    }


# ============================================================
# 6. INTEGRATED SEMANTIC RECOMMENDATIONS
# ChromaDB + MongoDB
# ============================================================

def get_semantic_recommendations_integrated(
    user_id,
    query,
    genre=None,
    year_from=None,
    year_to=None,
    n_results=3,
    record_search=True
):

    db = mongo_operations.db

    if db.users.find_one({"_id": user_id}) is None:
        raise ValueError(f"User {user_id} does not exist")

    if not query or not query.strip():
        raise ValueError("Query must not be empty")

    # ChromaDB: semantic search over plot embeddings
    _, _, chroma_search = load_chroma()

    hits = chroma_search.search_plots(
        query,
        n_results=n_results,
        genre=genre,
        year_from=year_from,
        year_to=year_to
    )

    # Cassandra: record the search
    if record_search:
        cluster = cassandra_module.connect()

        try:
            session = cluster.connect("moviematch")

            try:
                store = cassandra_module.ActivityStore(session)

                event = cassandra_module.Event.create(
                    user_id,
                    "search_submitted",
                    search_text=query.strip()
                )

                store.record(event)

            finally:
                session.shutdown()

        finally:
            cluster.shutdown()

    if not hits:
        return []

    # MongoDB: retrieve movie details with the shared IDs
    movie_ids = [hit["movie_id"] for hit in hits]

    movie_lookup = {
        movie["_id"]: movie
        for movie in db.movies.find({"_id": {"$in": movie_ids}})
    }

    results = []

    for hit in hits:
        movie = movie_lookup.get(hit["movie_id"])

        if movie is None:
            continue

        results.append({
            "movie_id": movie["_id"],
            "title": movie.get("title"),
            "similarity": hit["similarity"],
            "description": movie.get("description"),
            "genres": movie.get("genres"),
            "content_type": movie.get("contentType"),
            "release_year": movie.get("releaseYear"),
            "director": movie.get("director"),
            "cast": movie.get("cast"),
            "language": movie.get("language"),
            "recommendation_method": "semantic"
        })

    return results


# ============================================================
# 7. INTEGRATED RAG ASSISTANT
# ChromaDB + LLM (sources come from MongoDB IDs)
# ============================================================

def ask_movie_assistant_integrated(user_id, question, genre=None):

    db = mongo_operations.db

    if db.users.find_one({"_id": user_id}) is None:
        raise ValueError(f"User {user_id} does not exist")

    if not question or not question.strip():
        raise ValueError("Question must not be empty")

    _, _, chroma_search = load_chroma()

    return chroma_search.ask(question, source="plot", genre=genre)
