# MovieMatch

## Project Overview

MovieMatch is a movie and series recommendation system designed to help users discover content based on their interests, preferences, and activity.

The project uses multiple database technologies to manage different types of information and support different application requirements. Each database has a specific responsibility within the system.

## Project Objectives

- Store and manage information about users, movies, series, and ratings.
- Record user activity and interactions.
- Represent relationships between users, movies, and genres.
- Generate recommendations based on user preferences and relationships.
- Support semantic searches based on movie plots and reviews.
- Integrate different database technologies into one system.

## Database Architecture

MovieMatch uses four database technologies, each selected according to the type of information it manages.

| Database | Main Purpose |
|---|---|
| MongoDB | Stores the main application information, including users, movies, series, favorites, watchlists, and ratings. |
| Cassandra | Stores user activity and events, such as ratings, searches, views, and interactions with recommendations. |
| Dgraph | Represents relationships between users, movies, and genres to support graph-based queries and recommendations. |
| ChromaDB | Stores plot and review embeddings to support semantic movie searches. |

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

ChromaDB is used as the vector database of MovieMatch. It stores embeddings generated from movie plots and reviews, allowing semantic searches based on content meaning rather than only exact keywords.

The implementation uses two collections:

- `movie_plot_embeddings`
- `movie_review_embeddings`

Semantic searches can retrieve titles based on plot descriptions and search through reviews. The system also supports genre and release-year filters for plot searches, as well as rating filters for review searches.

The implementation includes a RAG-based assistant that retrieves relevant fragments and generates responses using the retrieved information, including source references.

## Database Integration

The project includes an integration layer located in `src/client/`.

This layer connects the implemented databases and coordinates operations across them.

The main integrated operations include:

- Saving and updating movie ratings.
- Adding and removing favorites.
- Adding and removing titles from watchlists.
- Recording when a user views a title.
- Retrieving recommendations from Dgraph and completing their information with MongoDB data.
- Retrieving semantic recommendations through ChromaDB.
- Recording searches and recommendation clicks in Cassandra.

MongoDB manages the main application information, Cassandra records user activity, Dgraph handles graph relationships and recommendations, and ChromaDB supports semantic retrieval.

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
- ChromaDB
- Sentence Transformers
- Anthropic API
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

### 6. Load ChromaDB data

To load movie plots and reviews from MongoDB into ChromaDB, run:

```bash
python -m src.chromadb.cli ingest
```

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
- `test_chroma_search.py` - Tests semantic searches, genre filtering, and catalog consistency between MongoDB and ChromaDB.
- `test_semantic_integration.py` - Tests semantic recommendation integration with MongoDB and Cassandra.
- `verify_all.py` - Checks database connectivity and ChromaDB plot embedding consistency.

To verify the database connections, run:

```bash
python src/client/verify_all.py
```

The connection verification has been successfully executed for MongoDB, Cassandra, Dgraph, and ChromaDB.

## Implemented Features

The project currently includes database operations, graph-based recommendations, semantic searches, database integration, and activity tracking across its four database technologies.