
import sys
sys.path.insert(0, "src/mongodb")

from connection import db

def explain_query(collection, query, sort=None):
    cursor = collection.find(query)

    if sort:
        cursor = cursor.sort(sort)

    result = cursor.explain()

    stats = result.get("executionStats", {})
    winning_plan = result.get("queryPlanner", {}).get("winningPlan", {})

    print("Winning plan:", winning_plan)
    print("Execution statistics:")
    print("  Documents returned:", stats.get("nReturned"))
    print("  Documents examined:", stats.get("totalDocsExamined"))
    print("  Index keys examined:", stats.get("totalKeysExamined"))

print("\n========== MOVIES BY GENRE ==========")
explain_query(
    db.movies,
    {"genres": "Sci-Fi"},
    [("releaseDate", -1)]
)

print("\n========== RATINGS BY MOVIE ==========")
explain_query(
    db.ratings,
    {"movieId": "movie_001"},
    [("rating", -1)]
)

print("\n========== USER TITLE LISTS ==========")
explain_query(
    db.user_title_lists,
    {"userId": "user_001", "listType": "watchlist"},
    [("addedAt", -1)]
)