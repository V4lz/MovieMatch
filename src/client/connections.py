
import os

import pydgraph
from cassandra.cluster import Cluster
from dotenv import load_dotenv
from pymongo import MongoClient


class DatabaseConnections:

    def __init__(self):
        load_dotenv()

        self.mongo_client = None
        self.mongo_db = None

        self.cassandra_cluster = None
        self.cassandra_session = None

        self.dgraph_stub = None
        self.dgraph_client = None

        self.chroma_client = None

    def connect_mongodb(self):
        uri = os.getenv("MONGODB_URI")
        database = os.getenv("MONGODB_DATABASE")

        if not uri or not database:
            raise ValueError("MongoDB environment variables are missing")

        self.mongo_client = MongoClient(uri, serverSelectionTimeoutMS=5000)
        self.mongo_client.admin.command("ping")
        self.mongo_db = self.mongo_client[database]

        print("MongoDB connected successfully")

    def connect_cassandra(self):
        hosts = os.getenv("CASSANDRA_HOSTS", "localhost").split(",")
        port = int(os.getenv("CASSANDRA_PORT", "9042"))
        keyspace = os.getenv("CASSANDRA_KEYSPACE", "moviematch")

        self.cassandra_cluster = Cluster(
            [host.strip() for host in hosts],
            port=port
        )

        self.cassandra_session = self.cassandra_cluster.connect(keyspace)
        self.cassandra_session.execute("SELECT release_version FROM system.local")

        print("Cassandra connected successfully")

    def connect_dgraph(self):
        host = os.getenv("DGRAPH_HOST", "localhost")
        port = os.getenv("DGRAPH_GRPC_PORT", "9080")

        self.dgraph_stub = pydgraph.DgraphClientStub(f"{host}:{port}")
        self.dgraph_client = pydgraph.DgraphClient(self.dgraph_stub)

        query = """
        {
            health(func: has(user_id), first: 1) {
                user_id
            }
        }
        """

        txn = self.dgraph_client.txn(read_only=True)

        try:
            txn.query(query)
        finally:
            txn.discard()

        print("Dgraph connected successfully")

    def connect_chromadb(self):
        import chromadb

        directory = os.getenv("CHROMA_PERSIST_DIRECTORY", "./data/chroma")

        self.chroma_client = chromadb.PersistentClient(path=directory)
        self.chroma_client.heartbeat()

        print("ChromaDB connected successfully")

    def connect_all(self):
        try:
            self.connect_mongodb()
            self.connect_cassandra()
            self.connect_dgraph()
            self.connect_chromadb()

            print("\nAll database connections are working!")

        except Exception:
            self.close_all()
            raise

    def close_all(self):
        if self.mongo_client:
            self.mongo_client.close()

        if self.cassandra_session:
            self.cassandra_session.shutdown()

        if self.cassandra_cluster:
            self.cassandra_cluster.shutdown()

        if self.dgraph_stub:
            self.dgraph_stub.close()

        self.chroma_client = None

        print("Database connections closed")
