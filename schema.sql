-- Movie Data Pipeline Database Schema
-- This schema is designed for SQLite but can be easily adapted for PostgreSQL or MySQL

-- Drop tables if they exist (for fresh setup)
DROP TABLE IF EXISTS ratings;
DROP TABLE IF EXISTS movie_genres;
DROP TABLE IF EXISTS genres;
DROP TABLE IF EXISTS movies;

-- Movies table: Core movie information
CREATE TABLE movies (
    movie_id INTEGER PRIMARY KEY,
    title VARCHAR(500) NOT NULL,
    release_year INTEGER,
    imdb_id VARCHAR(20),
    -- Additional fields from OMDb API
    director VARCHAR(500),
    plot TEXT,
    box_office VARCHAR(50),
    runtime VARCHAR(20),
    imdb_rating REAL,
    imdb_votes VARCHAR(50),
    metascore VARCHAR(10),
    awards TEXT,
    poster_url TEXT,
    api_fetched BOOLEAN DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Genres table: Normalized genre information
CREATE TABLE genres (
    genre_id INTEGER PRIMARY KEY AUTOINCREMENT,
    genre_name VARCHAR(100) UNIQUE NOT NULL
);

-- Movie-Genre relationship table (many-to-many)
CREATE TABLE movie_genres (
    movie_id INTEGER NOT NULL,
    genre_id INTEGER NOT NULL,
    PRIMARY KEY (movie_id, genre_id),
    FOREIGN KEY (movie_id) REFERENCES movies(movie_id) ON DELETE CASCADE,
    FOREIGN KEY (genre_id) REFERENCES genres(genre_id) ON DELETE CASCADE
);

-- Ratings table: User ratings for movies
CREATE TABLE ratings (
    rating_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    movie_id INTEGER NOT NULL,
    rating REAL NOT NULL CHECK (rating >= 0.5 AND rating <= 5.0),
    timestamp INTEGER NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (movie_id) REFERENCES movies(movie_id) ON DELETE CASCADE
);

-- Create indexes for better query performance
CREATE INDEX idx_movies_title ON movies(title);
CREATE INDEX idx_movies_release_year ON movies(release_year);
CREATE INDEX idx_movies_imdb_id ON movies(imdb_id);
CREATE INDEX idx_ratings_movie_id ON ratings(movie_id);
CREATE INDEX idx_ratings_user_id ON ratings(user_id);
CREATE INDEX idx_movie_genres_movie_id ON movie_genres(movie_id);
CREATE INDEX idx_movie_genres_genre_id ON movie_genres(genre_id);

-- Create view for easy querying of movies with average ratings
CREATE VIEW IF NOT EXISTS movie_ratings_summary AS
SELECT 
    m.movie_id,
    m.title,
    m.release_year,
    m.director,
    COUNT(r.rating_id) as rating_count,
    AVG(r.rating) as avg_rating,
    MIN(r.rating) as min_rating,
    MAX(r.rating) as max_rating
FROM movies m
LEFT JOIN ratings r ON m.movie_id = r.movie_id
GROUP BY m.movie_id, m.title, m.release_year, m.director;

-- Create view for movies with their genres
CREATE VIEW IF NOT EXISTS movies_with_genres AS
SELECT 
    m.movie_id,
    m.title,
    m.release_year,
    m.director,
    GROUP_CONCAT(g.genre_name, '|') as genres
FROM movies m
LEFT JOIN movie_genres mg ON m.movie_id = mg.movie_id
LEFT JOIN genres g ON mg.genre_id = g.genre_id
GROUP BY m.movie_id, m.title, m.release_year, m.director;
