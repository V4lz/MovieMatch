
# MovieMatch

## Project Overview

MovieMatch is a movie and series recommendation system designed to help users discover content based on their interests, preferences, and activity.

The project uses multiple database technologies to manage different types of information and support different application requirements. Each database has a specific responsibility within the system.

## Project Objectives

- Store and manage information about users, movies, series, and ratings.
- Record user activity and interactions.
- Represent relationships between users, movies, and genres.
- Generate recommendations based on user preferences and relationships.
- Integrate different database technologies into one system.

## Database Architecture

MovieMatch uses four database technologies, each selected according to the type of information it manages.

| Database | Main Purpose |
|---|---|
| MongoDB | Stores the main application information, including users, movies, series, favorites, watchlists, and ratings. |
| Cassandra | Stores user activity and events, such as ratings, searches, views, and interactions with recommendations. |
| Dgraph | Represents relationships between users, movies, and genres to support graph-based queries and recommendations. |
| ChromaDB | Planned to store plot and review embeddings to support semantic movie searches. Implementation pending. |

### MongoDB

MongoDB is used as the main database of the application. It stores information about users, movies, series, ratings, favorites, and watchlists.

The database contains four main collections:

- `users`
- `movies`
- `user_title_lists`
- `ratings`

It also includes validation rules, indexes, queries, and aggregation pipelines to organize and retrieve information efficiently.

### Cassandra

Cassandra is used to store user activity and historical events.

The implementation uses three tables designed for different query patterns:

- `activity_by_user_month`
- `activity_by_user_month_type`
- `activity_by_title_day_type`

These tables allow the system to retrieve user activity by month, filter events by type, and consult activity associated with specific titles.

### Dgraph

Dgraph is used to represent relationships between users, movies, and genres.

It supports graph queries such as finding similar users, retrieving movie recommendations, exploring related titles, and identifying relationships between users.

This database helps MovieMatch generate recommendations based on connections and interactions represented in the graph.


### ChromaDB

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

## Database Integration

The project includes an integration layer located in `src/client/`.

This layer connects the implemented databases and coordinates operations across them.

The main integrated operations include:

- Saving and updating movie ratings.
- Adding and removing favorites.
- Adding and removing titles from watchlists.
- Recording when a user views a title.
- Retrieving recommendations from Dgraph and completing their information with MongoDB data.
- Recording when a user clicks on a recommendation.

MongoDB manages the main application information, Cassandra records user activity, and Dgraph handles graph relationships and recommendations.

## Project Structure

```text
MovieMatch/
├── README.md
├── requirements.txt
├── .env.example
├── .gitignore
├── docker-compose.yml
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
- ChromaDB (pending implementation)
- Docker and Docker Compose
- PyMongo
- Cassandra Python Driver
- pydgraph
- python-dotenv

## Installation and Execution

### 1. Clone the repository

```bash
git clone https://github.com/V4lz/MovieMatch.git
cd MovieMatch
```

### 2. Create and activate a virtual environment

```bash
python -m venv .venv
```

For Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root using `.env.example` as a reference.

Configure the MongoDB connection:

```env
MONGODB_URI=your_mongodb_connection_string
MONGODB_DATABASE=moviematch
```

The connection string must contain your own MongoDB Atlas credentials. Do not share or commit the `.env` file.

### 5. Start Cassandra and Dgraph

Make sure Docker Desktop is running, then execute:

```bash
docker compose up -d cassandra dgraph-zero dgraph-alpha
```

To check the running containers:

```bash
docker compose ps
```

MongoDB is currently configured through MongoDB Atlas.

## Testing

The project includes individual tests for database operations and integration.

Some of the main testing scripts are:

- `test_imports.py` - Verifies that database modules can be imported.
- `test_integration.py` - Tests rating integration.
- `test_lists_integration.py` - Tests adding titles to the watchlist.
- `test_favorites_integration.py` - Tests adding favorites.
- `test_view_integration.py` - Tests title-view activity.
- `test_recommendations_integration.py` - Tests recommendation retrieval.
- `test_recommendation_click.py` - Tests recommendation-click events.
- `verify_all.py` - Checks database connectivity.

To verify the database connections, run:

```bash
python src/client/verify_all.py
```

The connection verification has been successfully executed for MongoDB, Cassandra, and Dgraph.

