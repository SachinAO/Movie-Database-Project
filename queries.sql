-- Analytical Queries for Movie Data Pipeline
-- These queries answer key business questions about the movie dataset

-- ============================================================================
-- Query 1: Which movie has the highest average rating?
-- ============================================================================
-- This query finds the movie(s) with the highest average rating
-- Includes a minimum threshold of ratings to avoid movies with only one rating

SELECT 
    m.title,
    m.release_year,
    COUNT(r.rating_id) as num_ratings,
    ROUND(AVG(r.rating), 2) as avg_rating
FROM movies m
INNER JOIN ratings r ON m.movie_id = r.movie_id
GROUP BY m.movie_id, m.title, m.release_year
HAVING COUNT(r.rating_id) >= 5  -- At least 5 ratings for statistical significance
ORDER BY avg_rating DESC, num_ratings DESC
LIMIT 10;

-- Alternative: Without minimum rating threshold
-- SELECT 
--     m.title,
--     m.release_year,
--     COUNT(r.rating_id) as num_ratings,
--     ROUND(AVG(r.rating), 2) as avg_rating
-- FROM movies m
-- INNER JOIN ratings r ON m.movie_id = r.movie_id
-- GROUP BY m.movie_id, m.title, m.release_year
-- ORDER BY avg_rating DESC, num_ratings DESC
-- LIMIT 1;


-- ============================================================================
-- Query 2: What are the top 5 movie genres that have the highest average rating?
-- ============================================================================
-- This query calculates average ratings by genre
-- Includes number of movies and total ratings per genre for context

SELECT 
    g.genre_name,
    COUNT(DISTINCT mg.movie_id) as num_movies,
    COUNT(r.rating_id) as total_ratings,
    ROUND(AVG(r.rating), 2) as avg_rating
FROM genres g
INNER JOIN movie_genres mg ON g.genre_id = mg.genre_id
INNER JOIN ratings r ON mg.movie_id = r.movie_id
GROUP BY g.genre_id, g.genre_name
HAVING COUNT(r.rating_id) >= 100  -- At least 100 ratings for statistical significance
ORDER BY avg_rating DESC
LIMIT 5;

-- Alternative: See all genres with their ratings
-- SELECT 
--     g.genre_name,
--     COUNT(DISTINCT mg.movie_id) as num_movies,
--     COUNT(r.rating_id) as total_ratings,
--     ROUND(AVG(r.rating), 2) as avg_rating
-- FROM genres g
-- INNER JOIN movie_genres mg ON g.genre_id = mg.genre_id
-- INNER JOIN ratings r ON mg.movie_id = r.movie_id
-- GROUP BY g.genre_id, g.genre_name
-- ORDER BY avg_rating DESC;


-- ============================================================================
-- Query 3: Who is the director with the most movies in this dataset?
-- ============================================================================
-- This query finds the most prolific director(s) in the dataset
-- Note: Director data comes from OMDb API, so only enriched movies are counted

SELECT 
    m.director,
    COUNT(DISTINCT m.movie_id) as num_movies,
    ROUND(AVG(r.avg_rating), 2) as avg_rating_of_movies,
    GROUP_CONCAT(m.title, ', ') as sample_movies
FROM movies m
LEFT JOIN (
    SELECT 
        movie_id,
        AVG(rating) as avg_rating
    FROM ratings
    GROUP BY movie_id
) r ON m.movie_id = r.movie_id
WHERE m.director IS NOT NULL 
  AND m.director != 'N/A'
  AND m.api_fetched = 1
GROUP BY m.director
ORDER BY num_movies DESC, avg_rating_of_movies DESC
LIMIT 10;

-- Note: Some directors may be listed with multiple co-directors
-- This is because OMDb API returns directors as comma-separated strings
-- For more accurate results, you could split and normalize director names


-- ============================================================================
-- Query 4: What is the average rating of movies released each year?
-- ============================================================================
-- This query shows rating trends over time by release year
-- Includes number of movies and ratings per year for context

SELECT 
    m.release_year,
    COUNT(DISTINCT m.movie_id) as num_movies,
    COUNT(r.rating_id) as total_ratings,
    ROUND(AVG(r.rating), 2) as avg_rating,
    ROUND(MIN(r.rating), 2) as min_rating,
    ROUND(MAX(r.rating), 2) as max_rating
FROM movies m
INNER JOIN ratings r ON m.movie_id = r.movie_id
WHERE m.release_year IS NOT NULL
GROUP BY m.release_year
HAVING COUNT(r.rating_id) >= 10  -- At least 10 ratings for statistical significance
ORDER BY m.release_year DESC;

-- Alternative: See all years including those with few ratings
-- SELECT 
--     m.release_year,
--     COUNT(DISTINCT m.movie_id) as num_movies,
--     COUNT(r.rating_id) as total_ratings,
--     ROUND(AVG(r.rating), 2) as avg_rating
-- FROM movies m
-- INNER JOIN ratings r ON m.movie_id = r.movie_id
-- WHERE m.release_year IS NOT NULL
-- GROUP BY m.release_year
-- ORDER BY m.release_year DESC;


-- ============================================================================
-- BONUS QUERIES: Additional Insights
-- ============================================================================

-- Top rated movies by decade
SELECT 
    (m.release_year / 10 * 10) as decade,
    m.title,
    m.release_year,
    ROUND(AVG(r.rating), 2) as avg_rating,
    COUNT(r.rating_id) as num_ratings
FROM movies m
INNER JOIN ratings r ON m.movie_id = r.movie_id
WHERE m.release_year IS NOT NULL
GROUP BY decade, m.movie_id, m.title, m.release_year
HAVING COUNT(r.rating_id) >= 5
ORDER BY decade DESC, avg_rating DESC;

-- Directors with highest average movie ratings (minimum 2 movies)
SELECT 
    m.director,
    COUNT(DISTINCT m.movie_id) as num_movies,
    ROUND(AVG(movie_ratings.avg_rating), 2) as avg_rating_across_movies
FROM movies m
INNER JOIN (
    SELECT 
        movie_id,
        AVG(rating) as avg_rating
    FROM ratings
    GROUP BY movie_id
) movie_ratings ON m.movie_id = movie_ratings.movie_id
WHERE m.director IS NOT NULL 
  AND m.director != 'N/A'
  AND m.api_fetched = 1
GROUP BY m.director
HAVING COUNT(DISTINCT m.movie_id) >= 2
ORDER BY avg_rating_across_movies DESC
LIMIT 10;

-- Most active users (by number of ratings)
SELECT 
    user_id,
    COUNT(*) as num_ratings,
    ROUND(AVG(rating), 2) as avg_rating_given,
    ROUND(MIN(rating), 2) as min_rating_given,
    ROUND(MAX(rating), 2) as max_rating_given
FROM ratings
GROUP BY user_id
ORDER BY num_ratings DESC
LIMIT 10;

-- Genre popularity over time (by decade)
SELECT 
    (m.release_year / 10 * 10) as decade,
    g.genre_name,
    COUNT(DISTINCT m.movie_id) as num_movies,
    ROUND(AVG(r.rating), 2) as avg_rating
FROM movies m
INNER JOIN movie_genres mg ON m.movie_id = mg.movie_id
INNER JOIN genres g ON mg.genre_id = g.genre_id
LEFT JOIN ratings r ON m.movie_id = r.movie_id
WHERE m.release_year IS NOT NULL
GROUP BY decade, g.genre_name
HAVING COUNT(DISTINCT m.movie_id) >= 5
ORDER BY decade DESC, num_movies DESC;
