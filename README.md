# MovieMatch

## Project Overview

MovieMatch is a movie and series recommendation system that uses four NoSQL database technologies. Each database is responsible for a different type of information and query workload.

## Project Objectives

- Store and manage users, movies, series, favorites, watchlists, and ratings.
- Record user activity and historical events.
- Represent relationships between users, titles, and genres.
- Generate graph-based recommendations.
- Retrieve semantically similar titles using plot and review information.
- Coordinate operations across the databases through an integration layer.

## Database Architecture

| Database | Responsibility |
|---|---|
| MongoDB | Main application data: users, movies, series, favorites, watchlists, and ratings. |
| Cassandra | User activity and historical events, such as ratings, searches, views, and recommendation interactions. |
| Dgraph | Relationships among users, titles, and genres; graph-based recommendations and relationship queries. |
| ChromaDB | Vector collections containing embeddings for movie plots and reviews, used for semantic retrieval. |

### MongoDB

MongoDB is the main application database. It contains four collections:

- `users`
- `movies`
- `user_title_lists`
- `ratings`

The implementation includes JSON Schema validators, indexes, CRUD operations, queries, and aggregation pipelines.

### Cassandra

Cassandra stores user activity. Three tables support the project's access patterns:

- `activity_by_user_month`
- `activity_by_user_month_type`
- `activity_by_title_day_type`

The tables support retrieving activity by user and month, filtering activity by event type, and retrieving activity for a title on a specific day and event type.

### Dgraph

Dgraph represents users, titles, genres, ratings, and follows as graph nodes and relationships. Its queries support similar-user discovery, recommendations, related titles, followed users, and reverse relationships.


### ChromaDB

<<<<<<< HEAD
ChromaDB stores vector embeddings in two collections:

- `movie_plot_embeddings`
- `movie_review_embeddings`

The collections support semantic retrieval using plot descriptions and reviews. Plot searches also support metadata filters such as genre and release year.

The project contains a RAG assistant implementation. Its end-to-end answer generation and fallback behavior are still subject to final verification; do not treat the RAG workflow as fully validated until that test passes.
=======
ChromaDB stores two collections of embeddings, both generated with `all-MiniLM-L6-v2`
(384 dimensions) and compared with cosine distance:

- `movie_plot_embeddings`: one vector per movie/series description (id = MongoDB `movies._id`).
- `movie_review_embeddings`: one vector per written review (id = MongoDB `ratings._id`).

Genres are stored as metadata filters, not embedded. A semantic search returns shared movie IDs
(e.g. `movie_001`, `series_003`) that the client uses to fetch full details from MongoDB.
RAG: retrieved snippets are passed to a local FLAN-T5-small model (no API key needed; set
LLM_PROVIDER=anthropic to use Claude instead) and the answer lists its sources. If no snippet is
within `CHROMA_MAX_DISTANCE`, a fixed "no relevant results" message is returned without calling the LLM.

The vector store is not committed; run once after cloning:

```bash
python -m src.chromadb.cli ingest
python -m src.chromadb.cli search "a movie about space exploration" --genre "Sci-Fi"
python -m src.chromadb.cli search "emotional with a surprising ending" --source review
python -m src.chromadb.cli ask "Recommend something about human survival in space"
```
>>>>>>> prueba-jiahe

## Database Integration

The integration layer is located in `src/client/`. It coordinates operations across databases, including:

- Saving ratings in MongoDB and reflecting rating activity in Cassandra and Dgraph.
- Adding or removing favorites and watchlist titles.
- Recording title views and recommendation clicks in Cassandra.
- Retrieving recommendations from Dgraph and enriching them with title information from MongoDB.
- Retrieving semantic recommendations from ChromaDB and enriching results with MongoDB data.

Operations that write to multiple databases are coordinated by application code; they are not a distributed transaction across all databases.

## Project Structure

```text
MovieMatch/
├── README.md
├── requirements.txt
├── .env.example
├── .gitignore
├── docker-compose.yml
├── explain_queries
├── src/
│   ├── mongodb/
│   ├── cassandra/
│   ├── dgraph/
│   ├── chromadb/
│   └── client/
├── data/
├── tests/
├── report/
└── slides/
```

## Technologies Used

- Python 3.11
- MongoDB Atlas
- Apache Cassandra
- Dgraph
- ChromaDB
- Sentence Transformers
- Docker and Docker Compose
- PyMongo
- Cassandra Python Driver
- pydgraph
- python-dotenv

## Installation and Execution

Run the commands below from the project root directory (`MovieMatch/`). The examples use Windows PowerShell where activation commands differ.

### 1. Clone the repository

```bash
git clone https://github.com/V4lz/MovieMatch.git
cd MovieMatch
```

### 2. Create and activate a virtual environment

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root by copying `.env.example`. Fill in the values for your environment. At minimum, configure:

```env
MONGODB_URI=your_mongodb_connection_string
MONGODB_DATABASE=moviematch

CASSANDRA_HOSTS=localhost
CASSANDRA_PORT=9042
CASSANDRA_KEYSPACE=moviematch

DGRAPH_HOST=localhost
DGRAPH_GRPC_PORT=9080

CHROMA_PERSIST_DIRECTORY=./data/chroma
```

MongoDB is configured through MongoDB Atlas. Use your own Atlas connection string. Never commit or share `.env`, because it may contain credentials.

### 5. Start Cassandra and Dgraph

Make sure Docker Desktop is running, then start the services defined in Docker Compose:

```bash
docker compose up -d cassandra dgraph-zero dgraph-alpha
```

Check their status:

```bash
docker compose ps
```

Wait until Cassandra and Dgraph are ready before continuing. MongoDB Atlas must also be reachable using the connection string in `.env`.

### 6. Initialize MongoDB

Run these commands from the project root, in this order:

```bash
python -m src.mongodb.create_collections
python -m src.mongodb.add_catalog
python -m src.mongodb.sample_data
python -m src.mongodb.indexes
python -m src.mongodb.validators
```

This creates the collections, loads the catalog and sample records, creates indexes, and applies collection validators. The data-loading scripts use upserts for their sample/catalog records, so running them again updates those records rather than creating duplicate IDs.

### 7. Initialize Cassandra

Create the keyspace and tables:

```bash
python -m src.cassandra.client setup
```

Load the sample activity events:

```bash
python -m src.cassandra.client seed
```

Run the demonstration queries:

```bash
python -m src.cassandra.client demo
```

### 8. Initialize Dgraph

Apply the Dgraph schema:

```bash
python -m src.dgraph.client setup
```

Load the graph sample data:

```bash
python -m src.dgraph.client seed
```

Run the graph demonstration queries:

```bash
python -m src.dgraph.client demo
```

The Dgraph seed currently loads a demonstration subset of users and titles, using IDs that correspond to the MongoDB catalog.

### 9. Load ChromaDB

After MongoDB has been populated, create or update the plot and review embeddings:

```bash
python -m src.chromadb.cli ingest
```

This ingestion reads movie descriptions and review records from MongoDB and upserts them into the ChromaDB collections. Re-run ingestion after changing the source catalog or reviews if the vector data needs to be refreshed.

Example semantic plot search:

```bash
python -m src.chromadb.cli search "a science fiction story about simulated reality"
```

Example search with a genre filter:

```bash
python -m src.chromadb.cli search "space exploration" --genre "Sci-Fi"
```

The CLI also exposes `ask`, `get`, and `delete` commands. The RAG `ask` workflow should be considered pending final end-to-end verification.

## Testing

Run the automated test suite from the project root:

```bash
python -m pytest tests -v --import-mode=importlib
```

The project test suite was executed successfully with **13 passed**. This result reflects the state of the code and environment at the time of that run; run the command again after making code changes.

<<<<<<< HEAD
Additional integration and verification scripts are located in `src/client/`, including scripts for imports, favorites, lists, title views, recommendation retrieval, recommendation clicks
=======
>>>>>>> prueba-jiahe
