
from src.client.connections import DatabaseConnections


def test_database_connections():
    databases = DatabaseConnections()

    try:
        databases.connect_all()

        assert databases.mongo_client is not None
        assert databases.mongo_db is not None
        assert databases.cassandra_session is not None
        assert databases.dgraph_client is not None
        assert databases.chroma_client is not None

    finally:
        databases.close_all()

