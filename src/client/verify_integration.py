
from datetime import datetime, timezone

import integration


USER_ID = "user_001"
MOVIE_ID = "movie_001"
EXPECTED_RATING = 4
PREVIOUS_RATING = 5


def verify_mongodb():
    db = integration.mongo_operations.db

    rating = db.ratings.find_one({
        "userId": USER_ID,
        "movieId": MOVIE_ID
    })

    assert rating is not None, "Rating not found in MongoDB"
    assert rating["rating"] == EXPECTED_RATING, "Incorrect MongoDB rating"

    print("MongoDB: rating verified -", rating["rating"])


def verify_cassandra():
    cluster = integration.cassandra_module.connect()

    try:
        session = cluster.connect("moviematch")

        try:
            store = integration.cassandra_module.ActivityStore(session)
            month = datetime.now(timezone.utc).strftime("%Y-%m")

            events = store.monthly(USER_ID, month)

            matching_events = [
                event for event in events
                if event["event_type"] == "rating_updated"
                and event["movie_id"] == MOVIE_ID
                and event["previous_rating"] == PREVIOUS_RATING
                and event["new_rating"] == EXPECTED_RATING
            ]

            assert matching_events, "Rating event not found in Cassandra"

            print(
                "Cassandra: event verified -",
                matching_events[0]["previous_rating"],
                "->",
                matching_events[0]["new_rating"]
            )

        finally:
            session.shutdown()

    finally:
        cluster.shutdown()


def verify_dgraph():
    graph = integration.dgraph_module.MovieGraph()

    try:
        query = """
        query verify($user: string) {
            user(func: eq(user_id, $user)) {
                user_id
                rated @facets(score) {
                    movie_id
                }
            }
        }
        """

        result = graph.query(query, {"$user": USER_ID})
        users = result.get("user", [])

        assert users, "User not found in Dgraph"

        ratings = users[0].get("rated", [])

        matching_ratings = [
            item for item in ratings
            if item.get("movie_id") == MOVIE_ID
        ]

        assert matching_ratings, "Rating relationship not found in Dgraph"

        score = matching_ratings[0].get("rated|score")

        assert score == EXPECTED_RATING, (
            f"Incorrect Dgraph rating: {score}"
        )

        print("Dgraph: rating verified -", score)

    finally:
        graph.close()


def main():
    print("\n--- Verifying integrated rating ---\n")

    verify_mongodb()
    verify_cassandra()
    verify_dgraph()

    print("\nAll three databases contain the expected rating!")


if __name__ == "__main__":
    main()
