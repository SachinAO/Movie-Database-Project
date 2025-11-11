"""
Movie Data Pipeline ETL Script
This script extracts movie data from CSV files and OMDb API,
transforms and cleans the data, and loads it into a SQLite database.
"""

import os
import re
import sqlite3
import time
import logging
from datetime import datetime
from typing import Dict, List, Optional, Tuple
import pandas as pd
import requests
from dotenv import load_dotenv

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('etl.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class MovieETLPipeline:
    """ETL Pipeline for Movie Data"""
    
    def __init__(self, db_path: str = 'movies.db', data_dir: str = 'ml-latest-small'):
        """
        Initialize the ETL pipeline
        
        Args:
            db_path: Path to SQLite database file
            data_dir: Directory containing MovieLens CSV files
        """
        load_dotenv()
        self.db_path = db_path
        self.data_dir = data_dir
        self.api_key = os.getenv('65826fb8')
        self.api_base_url = 'http://www.omdbapi.com/'
        self.api_delay = 0.2  # Delay between API calls to respect rate limits
        
        if not self.api_key or self.api_key == 'your_api_key_here':
            logger.warning("OMDb API key not set. API enrichment will be skipped.")
            self.api_key = None
    
    def initialize_database(self):
        """Initialize database with schema from schema.sql"""
        logger.info("Initializing database schema...")
        
        try:
            with open('schema.sql', 'r') as f:
                schema_sql = f.read()
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Execute schema SQL (split by semicolon for multiple statements)
            for statement in schema_sql.split(';'):
                if statement.strip():
                    cursor.execute(statement)
            
            conn.commit()
            conn.close()
            logger.info("Database schema initialized successfully")
        except Exception as e:
            logger.error(f"Error initializing database: {e}")
            raise
    
    def extract_csv_data(self) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """
        Extract data from CSV files
        
        Returns:
            Tuple of (movies_df, ratings_df)
        """
        logger.info("Extracting data from CSV files...")
        
        movies_path = os.path.join(self.data_dir, 'movies.csv')
        ratings_path = os.path.join(self.data_dir, 'ratings.csv')
        
        if not os.path.exists(movies_path) or not os.path.exists(ratings_path):
            raise FileNotFoundError(
                f"CSV files not found in {self.data_dir}. "
                f"Please download MovieLens dataset from https://grouplens.org/datasets/movielens/latest/"
            )
        
        movies_df = pd.read_csv(movies_path)
        ratings_df = pd.read_csv(ratings_path)
        
        logger.info(f"Extracted {len(movies_df)} movies and {len(ratings_df)} ratings")
        return movies_df, ratings_df
    
    def extract_year_from_title(self, title: str) -> Tuple[str, Optional[int]]:
        """
        Extract year from movie title (e.g., "Toy Story (1995)" -> "Toy Story", 1995)
        
        Args:
            title: Movie title with year in parentheses
            
        Returns:
            Tuple of (clean_title, year)
        """
        match = re.search(r'^(.+?)\s*\((\d{4})\)$', title)
        if match:
            clean_title = match.group(1).strip()
            year = int(match.group(2))
            return clean_title, year
        return title, None
    
    def fetch_omdb_data(self, title: str, year: Optional[int] = None) -> Optional[Dict]:
        """
        Fetch movie data from OMDb API
        
        Args:
            title: Movie title
            year: Release year (optional, helps with accuracy)
            
        Returns:
            Dictionary with API response or None if not found
        """
        if not self.api_key:
            return None
        
        try:
            params = {
                'apikey': self.api_key,
                't': title,
                'type': 'movie'
            }
            
            if year:
                params['y'] = year
            
            response = requests.get(self.api_base_url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            # Delay to respect rate limits
            time.sleep(self.api_delay)
            
            if data.get('Response') == 'True':
                return data
            else:
                logger.debug(f"Movie not found in OMDb: {title} ({year})")
                return None
                
        except Exception as e:
            logger.warning(f"Error fetching OMDb data for '{title}': {e}")
            return None
    
    def transform_movies(self, movies_df: pd.DataFrame, enrich_with_api: bool = True) -> pd.DataFrame:
        """
        Transform and clean movies data
        
        Args:
            movies_df: Raw movies dataframe
            enrich_with_api: Whether to enrich with OMDb API data
            
        Returns:
            Transformed movies dataframe
        """
        logger.info("Transforming movies data...")
        
        # Create a copy to avoid modifying original
        df = movies_df.copy()
        
        # Extract year from title
        df[['clean_title', 'release_year']] = df['title'].apply(
            lambda x: pd.Series(self.extract_year_from_title(x))
        )
        
        # Initialize API enrichment columns
        df['director'] = None
        df['plot'] = None
        df['box_office'] = None
        df['runtime'] = None
        df['imdb_rating'] = None
        df['imdb_votes'] = None
        df['metascore'] = None
        df['awards'] = None
        df['poster_url'] = None
        df['imdb_id'] = None
        df['api_fetched'] = False
        
        # Enrich with OMDb API data (only for a subset to manage API limits)
        if enrich_with_api and self.api_key:
            logger.info("Enriching movies with OMDb API data...")
            logger.info("Note: Processing first 100 movies to manage API limits. Adjust as needed.")
            
            # Process only first 100 movies to avoid hitting API limits
            # In production, you'd implement batching and persistence
            sample_size = min(100, len(df))
            
            for idx in range(sample_size):
                row = df.iloc[idx]
                title = row['clean_title']
                year = row['release_year']
                
                if idx % 10 == 0:
                    logger.info(f"Processing movie {idx+1}/{sample_size}: {title}")
                
                api_data = self.fetch_omdb_data(title, year)
                
                if api_data:
                    df.at[idx, 'director'] = api_data.get('Director', None)
                    df.at[idx, 'plot'] = api_data.get('Plot', None)
                    df.at[idx, 'box_office'] = api_data.get('BoxOffice', None)
                    df.at[idx, 'runtime'] = api_data.get('Runtime', None)
                    df.at[idx, 'awards'] = api_data.get('Awards', None)
                    df.at[idx, 'poster_url'] = api_data.get('Poster', None)
                    df.at[idx, 'imdb_id'] = api_data.get('imdbID', None)
                    df.at[idx, 'api_fetched'] = True
                    
                    # Parse numeric values
                    try:
                        imdb_rating = api_data.get('imdbRating', 'N/A')
                        if imdb_rating != 'N/A':
                            df.at[idx, 'imdb_rating'] = float(imdb_rating)
                    except (ValueError, TypeError):
                        pass
                    
                    df.at[idx, 'imdb_votes'] = api_data.get('imdbVotes', None)
                    df.at[idx, 'metascore'] = api_data.get('Metascore', None)
        
        # Feature Engineering: Add decade column
        df['decade'] = (df['release_year'] // 10 * 10).astype('Int64')
        
        logger.info(f"Transformed {len(df)} movies")
        return df
    
    def transform_ratings(self, ratings_df: pd.DataFrame) -> pd.DataFrame:
        """
        Transform and clean ratings data
        
        Args:
            ratings_df: Raw ratings dataframe
            
        Returns:
            Transformed ratings dataframe
        """
        logger.info("Transforming ratings data...")
        
        df = ratings_df.copy()
        
        # Ensure proper data types
        df['userId'] = df['userId'].astype(int)
        df['movieId'] = df['movieId'].astype(int)
        df['rating'] = df['rating'].astype(float)
        df['timestamp'] = df['timestamp'].astype(int)
        
        # Validate ratings are in expected range
        df = df[(df['rating'] >= 0.5) & (df['rating'] <= 5.0)]
        
        logger.info(f"Transformed {len(df)} ratings")
        return df
    
    def load_movies(self, movies_df: pd.DataFrame):
        """
        Load movies data into database
        
        Args:
            movies_df: Transformed movies dataframe
        """
        logger.info("Loading movies into database...")
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            for _, row in movies_df.iterrows():
                # Insert or update movie (idempotent)
                cursor.execute("""
                    INSERT OR REPLACE INTO movies (
                        movie_id, title, release_year, imdb_id,
                        director, plot, box_office, runtime,
                        imdb_rating, imdb_votes, metascore, awards,
                        poster_url, api_fetched, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    int(row['movieId']),
                    row['clean_title'],
                    int(row['release_year']) if pd.notna(row['release_year']) else None,
                    row['imdb_id'],
                    row['director'],
                    row['plot'],
                    row['box_office'],
                    row['runtime'],
                    float(row['imdb_rating']) if pd.notna(row['imdb_rating']) else None,
                    row['imdb_votes'],
                    row['metascore'],
                    row['awards'],
                    row['poster_url'],
                    row['api_fetched'],
                    datetime.now()
                ))
                
                # Handle genres (parse pipe-separated string)
                if pd.notna(row['genres']):
                    genres = row['genres'].split('|')
                    for genre_name in genres:
                        genre_name = genre_name.strip()
                        if not genre_name or genre_name == '(no genres listed)':
                            continue
                        
                        # Insert genre if not exists
                        cursor.execute(
                            "INSERT OR IGNORE INTO genres (genre_name) VALUES (?)",
                            (genre_name,)
                        )
                        
                        # Get genre_id
                        cursor.execute(
                            "SELECT genre_id FROM genres WHERE genre_name = ?",
                            (genre_name,)
                        )
                        genre_id = cursor.fetchone()[0]
                        
                        # Link movie to genre (idempotent)
                        cursor.execute("""
                            INSERT OR IGNORE INTO movie_genres (movie_id, genre_id)
                            VALUES (?, ?)
                        """, (int(row['movieId']), genre_id))
            
            conn.commit()
            logger.info(f"Loaded {len(movies_df)} movies")
            
        except Exception as e:
            conn.rollback()
            logger.error(f"Error loading movies: {e}")
            raise
        finally:
            conn.close()
    
    def load_ratings(self, ratings_df: pd.DataFrame):
        """
        Load ratings data into database
        
        Args:
            ratings_df: Transformed ratings dataframe
        """
        logger.info("Loading ratings into database...")
        
        conn = sqlite3.connect(self.db_path)
        
        try:
            # Delete existing ratings to ensure idempotency
            cursor = conn.cursor()
            cursor.execute("DELETE FROM ratings")
            
            # Rename columns to match database schema (camelCase to snake_case)
            ratings_insert = ratings_df.copy()
            ratings_insert = ratings_insert.rename(columns={
                'userId': 'user_id',
                'movieId': 'movie_id'
            })
            
            # Bulk insert ratings for better performance
            ratings_insert.to_sql(
                'ratings',
                conn,
                if_exists='append',
                index=False,
                dtype={
                    'user_id': 'INTEGER',
                    'movie_id': 'INTEGER',
                    'rating': 'REAL',
                    'timestamp': 'INTEGER'
                },
                method='multi',
                chunksize=1000
            )
            
            conn.commit()
            logger.info(f"Loaded {len(ratings_df)} ratings")
            
        except Exception as e:
            conn.rollback()
            logger.error(f"Error loading ratings: {e}")
            raise
        finally:
            conn.close()
    
    def run(self, enrich_with_api: bool = True):
        """
        Run the complete ETL pipeline
        
        Args:
            enrich_with_api: Whether to enrich movies with OMDb API data
        """
        logger.info("Starting ETL pipeline...")
        start_time = time.time()
        
        try:
            # Initialize database
            self.initialize_database()
            
            # Extract
            movies_df, ratings_df = self.extract_csv_data()
            
            # Transform
            movies_df = self.transform_movies(movies_df, enrich_with_api)
            ratings_df = self.transform_ratings(ratings_df)
            
            # Load
            self.load_movies(movies_df)
            self.load_ratings(ratings_df)
            
            elapsed_time = time.time() - start_time
            logger.info(f"ETL pipeline completed successfully in {elapsed_time:.2f} seconds")
            
        except Exception as e:
            logger.error(f"ETL pipeline failed: {e}")
            raise


def main():
    """Main entry point"""
    print("=" * 60)
    print("Movie Data Pipeline ETL")
    print("=" * 60)
    
    # Check if data directory exists
    if not os.path.exists('ml-latest-small'):
        print("\n⚠️  MovieLens dataset not found!")
        print("Please download from: https://grouplens.org/datasets/movielens/latest/")
        print("Extract the 'ml-latest-small' folder to this directory.")
        return
    
    # Check if API key is configured
    load_dotenv()
    api_key = os.getenv('OMDB_API_KEY')
    
    if not api_key or api_key == 'your_api_key_here':
        print("\n⚠️  OMDb API key not configured!")
        print("To enable API enrichment:")
        print("1. Get a free API key from: http://www.omdbapi.com/apikey.aspx")
        print("2. Copy .env.example to .env")
        print("3. Add your API key to the .env file")
        print("\nContinuing without API enrichment...\n")
        enrich = False
    else:
        print(f"\n✓ OMDb API key configured")
        enrich = True
    
    # Run pipeline
    pipeline = MovieETLPipeline()
    pipeline.run(enrich_with_api=enrich)
    
    print("\n" + "=" * 60)
    print("✓ Pipeline completed! Database ready for queries.")
    print("=" * 60)


if __name__ == "__main__":
    main()
