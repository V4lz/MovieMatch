
from src.client import integration

print("MongoDB module:", integration.mongo_operations.__name__)
print("Cassandra module:", integration.cassandra_module.__name__)
print("Dgraph module:", integration.dgraph_module.__name__)

print("\nAll modules imported successfully!")

