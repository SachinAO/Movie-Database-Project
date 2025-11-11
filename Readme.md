# Movie Data Pipeline

A comprehensive ETL (Extract, Transform, Load) pipeline that ingests movie data from MovieLens CSV files, enriches it with OMDb API data, and loads it into a relational database for analytics.

## 📋 Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Database Schema](#database-schema)
- [Setup Instructions](#setup-instructions)
- [Usage](#usage)
- [Analytical Queries](#analytical-queries)
- [Design Choices](#design-choices)
- [Assumptions](#assumptions)
- [Challenges & Solutions](#challenges--solutions)
- [Future Improvements](#future-improvements)

## 🎯 Overview

This project implements a data pipeline that:

1. **Extracts** movie and rating data from MovieLens CSV files
2. **Enriches** movie data with additional details from the OMDb API (directors, plots, box office, etc.)
3. **Transforms** and cleans the data (handling missing values, normalizing genres, parsing dates)
4. **Loads** the processed data into a SQLite database
5. **Enables** analytical queries to derive insights about movies, genres, directors, and ratings

## 🏗️ Architecture

```
┌─────────────────┐
│   Data Sources  │
├─────────────────┤
│  - movies.csv   │
│  - ratings.csv  │
│  - OMDb API     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   ETL Pipeline  │
├─────────────────┤
│  1. Extract     │
│  2. Transform   │
│  3. Enrich      │
│  4. Load        │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  SQLite DB      │
├─────────────────┤
│  - movies       │
│  - genres       │
│  - ratings      │
│  - movie_genres │
└─────────────────┘
```

## 📊 Database Schema

The database consists of four main tables:

### `movies`

Stores core movie information including API-enriched data.

| Column       | Type    | Description           |
| ------------ | ------- | --------------------- |
| movie_id     | INTEGER | Primary key           |
| title        | VARCHAR | Movie title (cleaned) |
| release_year | INTEGER | Year of release       |
| imdb_id      | VARCHAR | IMDb identifier       |
| director     | VARCHAR | Director name(s)      |
| plot         | TEXT    | Movie plot summary    |
| box_office   | VARCHAR | Box office earnings   |
| runtime      | VARCHAR | Movie duration        |
| imdb_rating  | REAL    | IMDb rating           |
| imdb_votes   | VARCHAR | Number of IMDb votes  |
| metascore    | VARCHAR | Metascore rating      |
| awards       | TEXT    | Awards won            |
| poster_url   | TEXT    | URL to movie poster   |
| api_fetched  | BOOLEAN | API enrichment status |

### `genres`

Normalized genre reference table.

| Column     | Type    | Description                  |
| ---------- | ------- | ---------------------------- |
| genre_id   | INTEGER | Primary key (auto-increment) |
| genre_name | VARCHAR | Genre name (unique)          |

### `movie_genres`

Many-to-many relationship between movies and genres.

| Column   | Type    | Description           |
| -------- | ------- | --------------------- |
| movie_id | INTEGER | Foreign key to movies |
| genre_id | INTEGER | Foreign key to genres |

### `ratings`

User ratings for movies.

| Column    | Type    | Description                  |
| --------- | ------- | ---------------------------- |
| rating_id | INTEGER | Primary key (auto-increment) |
| user_id   | INTEGER | User identifier              |
| movie_id  | INTEGER | Foreign key to movies        |
| rating    | REAL    | Rating value (0.5-5.0)       |
| timestamp | INTEGER | Unix timestamp               |

## 🚀 Setup Instructions

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)
- Internet connection (for API calls)

### Step 1: Clone the Repository

```bash
git clone <your-repo-url>
cd Assessment
```

### Step 2: Install Dependencies

```bash
pip install -r requirements.txt
```

The required packages are:

- pandas (data manipulation)
- sqlalchemy (database interaction)
- requests (API calls)
- python-dotenv (environment variables)

### Step 3: Download MovieLens Dataset

1. Download the MovieLens "small" dataset from:
   https://grouplens.org/datasets/movielens/latest/

2. Extract the `ml-latest-small` folder to the project root directory

   Your directory structure should look like:

   ```
   Assessment/
   ├── ml-latest-small/
   │   ├── movies.csv
   │   ├── ratings.csv
   │   └── ...
   ├── etl.py
   ├── schema.sql
   └── ...
   ```

### Step 4: Configure OMDb API (Optional but Recommended)

1. Get a free API key from: http://www.omdbapi.com/apikey.aspx

2. Copy the example environment file:

   ```bash
   copy .env.example .env
   ```

3. Edit `.env` and add your API key:
   ```
   OMDB_API_KEY=your_actual_api_key_here
   ```

**Note:** The pipeline will work without an API key but won't include enriched data (director, plot, etc.)

### Step 5: Run the ETL Pipeline

```bash
python etl.py
```

The script will:

- Initialize the database schema
- Extract data from CSV files
- Enrich movies with OMDb API data (first 100 movies)
- Transform and clean the data
- Load everything into `movies.db`

Expected output:

```
============================================================
Movie Data Pipeline ETL
============================================================
✓ OMDb API key configured
2024-XX-XX XX:XX:XX - INFO - Starting ETL pipeline...
2024-XX-XX XX:XX:XX - INFO - Initializing database schema...
2024-XX-XX XX:XX:XX - INFO - Extracting data from CSV files...
...
============================================================
✓ Pipeline completed! Database ready for queries.
============================================================
```

## 💻 Usage

### Running Queries

You can run the analytical queries using SQLite command line:

```bash
sqlite3 movies.db < queries.sql
```

Or interactively:

```bash
sqlite3 movies.db
sqlite> .read queries.sql
```

Or use a GUI tool like DB Browser for SQLite.

### Re-running the Pipeline

The pipeline is **idempotent**, meaning you can run it multiple times safely:

```bash
python etl.py
```

It will:

- Recreate database tables (dropping existing ones)
- Re-fetch and re-process all data
- Not create duplicate entries

## 📈 Analytical Queries

The `queries.sql` file contains answers to the following questions:

### 1. Which movie has the highest average rating?

Shows top 10 movies by average rating (minimum 5 ratings for statistical significance).

### 2. What are the top 5 genres with the highest average rating?

Analyzes genre performance based on average ratings (minimum 100 total ratings).

### 3. Who is the director with the most movies?

Lists top 10 most prolific directors in the dataset (requires API enrichment).

### 4. What is the average rating of movies by release year?

Shows rating trends over time with yearly statistics.

### Bonus Queries

Additional queries include:

- Top rated movies by decade
- Directors with highest average ratings
- Most active users
- Genre popularity trends over time

## 🎨 Design Choices

### 1. Database: SQLite

**Why SQLite?**

- Zero configuration required
- Serverless and self-contained
- Perfect for development and demonstration
- Single file database (easy to share and version)
- Can be easily migrated to PostgreSQL/MySQL in production

### 2. Schema Design

**Normalization Strategy:**

- **Normalized genres** into a separate table to avoid data redundancy
- **Many-to-many relationship** between movies and genres (a movie can have multiple genres)
- **Indexed foreign keys** for optimal query performance
- **Created views** for common query patterns (movies with ratings, movies with genres)

**Why this design?**

- Reduces data redundancy
- Ensures data integrity through foreign keys
- Enables efficient queries for analytical questions
- Follows third normal form (3NF) best practices

### 3. ETL Pipeline Architecture

**Object-Oriented Design:**

- Encapsulated all ETL logic in `MovieETLPipeline` class
- Separated concerns (extract, transform, load)
- Easy to test and extend

**Error Handling:**

- Comprehensive logging at INFO and ERROR levels
- Graceful API failure handling (continues if API is unavailable)
- Transaction rollback on database errors
- Validation of data ranges (ratings must be 0.5-5.0)

### 4. API Integration Strategy

**Rate Limiting:**

- 0.2 second delay between API calls
- Processes only first 100 movies to respect free tier limits
- Easily configurable for paid tiers

**Resilience:**

- Timeout handling (10 seconds per request)
- Continues pipeline even if API calls fail
- Tracks which movies were successfully enriched (`api_fetched` flag)

## 📝 Assumptions

1. **MovieLens Dataset:**

   - Using the "small" dataset (100k ratings, ~9k movies)
   - Movie titles contain release year in format "Title (YYYY)"
   - Genres are pipe-separated strings
   - `movieId` is unique and can be used as primary key

2. **OMDb API:**

   - Free tier allows 1000 requests per day
   - Movie titles may not always match exactly (handled with year parameter)
   - Some movies may not be found in OMDb database
   - API responses are JSON formatted

3. **Data Quality:**

   - Ratings are assumed valid if in range 0.5-5.0
   - Missing API data is acceptable (stored as NULL)
   - Year extraction from title is reliable for most movies

4. **Performance:**
   - Dataset is small enough to process in-memory
   - API calls are the bottleneck (limited to 100 movies in demo)
   - SQLite is sufficient for this data volume

## 🔧 Challenges & Solutions

### Challenge 1: API Rate Limiting

**Problem:** Free OMDb API tier limits requests to 1000/day.

**Solution:**

- Limited enrichment to first 100 movies by default
- Added configurable delay between requests (0.2s)
- Made API enrichment optional (pipeline works without it)
- Tracked enrichment status to enable incremental updates

### Challenge 2: Title Matching with OMDb

**Problem:** Movie titles in MovieLens don't always match OMDb exactly.

**Solution:**

- Extracted release year from title
- Sent year as parameter to API for better matching
- Logged mismatches for review
- Gracefully handled "not found" responses

### Challenge 3: Genre Normalization

**Problem:** Genres stored as pipe-separated string in CSV.

**Solution:**

- Created normalized `genres` table
- Parsed and split genre strings during transformation
- Created `movie_genres` junction table for many-to-many relationship
- Handled edge case: "(no genres listed)"

### Challenge 4: Idempotency

**Problem:** Running pipeline multiple times shouldn't create duplicates.

**Solution:**

- Used `INSERT OR REPLACE` for movies
- Used `INSERT OR IGNORE` for genres and movie_genres
- Deleted all ratings before re-inserting (user ratings don't change)
- Added `updated_at` timestamp to track refreshes

### Challenge 5: Data Type Handling

**Problem:** API returns strings, CSV has mixed types, database needs specific types.

**Solution:**

- Explicit type casting during transformation
- Handled "N/A" strings from API
- Validated numeric conversions with try/except
- Used pandas for robust CSV parsing

## 🚀 Future Improvements

### Scalability

1. **Batch Processing:**

   - Process movies in configurable batches
   - Save progress to resume interrupted runs
   - Distribute API calls across multiple days

2. **Database Migration:**

   - Move to PostgreSQL for production
   - Implement connection pooling
   - Add database migrations (Alembic)

3. **Parallel Processing:**
   - Multi-threaded API calls (respecting rate limits)
   - Async I/O for better performance
   - Queue-based architecture (Celery + Redis)

### Data Quality

1. **Validation:**

   - Add data quality checks (Great Expectations)
   - Validate API responses more thoroughly
   - Implement data quality dashboards

2. **Fuzzy Matching:**
   - Use fuzzy string matching for title lookups
   - Try multiple API queries (title, year, IMDB ID)
   - Manual mapping for unmatchable movies

### Features

1. **Incremental Updates:**

   - Only fetch API data for new movies
   - Update existing movies only if changed
   - Track data freshness

2. **Multiple APIs:**

   - Fallback to TMDB if OMDb fails
   - Aggregate data from multiple sources
   - Resolve conflicts intelligently

3. **Monitoring:**
   - Add pipeline monitoring (Prometheus + Grafana)
   - Alert on failures
   - Track metrics (movies processed, API success rate)

### Code Quality

1. **Testing:**

   - Unit tests for transformation functions
   - Integration tests for database operations
   - Mock API responses for testing

2. **Configuration:**

   - Externalize all configuration
   - Support multiple environments (dev, staging, prod)
   - Command-line arguments for flexibility

3. **Documentation:**
   - API documentation (Sphinx)
   - Code examples for common tasks
   - Architecture decision records (ADRs)

## 📄 License

This project is created for educational purposes as part of a data engineering assessment.

## 👤 Author

Created for the Movie Analytics Startup Assessment

---

**Last Updated:** October 2024