
import integration

USER_ID = "user_001"
MOVIE_ID = "movie_002"


def main():
    # Verify MongoDB
    db = integration.mongo_operations.db

    item = db.user_title_lists.find_one({
        "userId": USER_ID,
        "movieId": MOVIE_ID,
        "listType": "watchlist"
    })

    assert item is not None, "Watchlist item not found in MongoDB"
    print("MongoDB: watchlist item verified")

    # Verify Cassandra
    cluster = integration.cassandra_module.connect()

    try:
        session = cluster.connect("moviematch")

        try:
            store = integration.cassandra_module.ActivityStore(session)

            events = store.monthly(
                USER_ID,
                item["addedAt"].strftime("%Y-%m")
            )

            matching = [
                event for event in events
                if event["event_type"] == "watchlist_added"
                and event["movie_id"] == MOVIE_ID
            ]

            assert matching, "Watchlist event not found in Cassandra"
            print("Cassandra: watchlist_added event verified")

        finally:
            session.shutdown()

    finally:
        cluster.shutdown()

    print("\nWatchlist integration verified successfully!")


if __name__ == "__main__":
    main()
