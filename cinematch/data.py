from __future__ import annotations

import re
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
MOVIELENS_DIR = DATA_DIR / "movielens" / "ml-latest-small"


def _year_from_title(title: str) -> int:
    match = re.search(r"\((\d{4})\)\s*$", str(title))
    return int(match.group(1)) if match else 0


def load_catalog() -> pd.DataFrame:
    """Load the built-in catalogue, or MovieLens movies plus the built-in series."""
    series = pd.read_csv(DATA_DIR / "series.csv").fillna("")
    ml_movies_path = MOVIELENS_DIR / "movies.csv"
    if ml_movies_path.exists():
        ml = pd.read_csv(ml_movies_path).fillna("")
        movies = pd.DataFrame({
            "item_id": ml["movieId"].astype(str).map(lambda value: f"ml_{value}"),
            "title": ml["title"].astype(str),
            "media_type": "movie",
            "genres": ml["genres"].astype(str).replace("(no genres listed)", ""),
            "release_year": ml["title"].astype(str).map(_year_from_title),
            "description": "Movie from the MovieLens catalogue",
        })
    else:
        movies = pd.read_csv(DATA_DIR / "movies.csv").fillna("")
    catalog = pd.concat([movies, series], ignore_index=True)
    catalog["release_year"] = pd.to_numeric(catalog["release_year"], errors="coerce").fillna(0).astype(int)
    catalog["genres"] = catalog["genres"].fillna("").astype(str)
    return catalog.drop_duplicates("item_id").reset_index(drop=True)


def load_training_interactions() -> tuple[pd.DataFrame, str]:
    """Prefer real MovieLens interactions; otherwise use the labelled demo sample."""
    ratings_path = MOVIELENS_DIR / "ratings.csv"
    if ratings_path.exists():
        ratings = pd.read_csv(ratings_path)
        interactions = pd.DataFrame({
            "userId": ratings["userId"].astype(str),
            "item_id": ratings["movieId"].astype(str).map(lambda value: f"ml_{value}"),
            "rating": pd.to_numeric(ratings["rating"], errors="coerce"),
        }).dropna()
        return interactions, "MovieLens Latest Small (real movie ratings)"

    demo_path = DATA_DIR / "sample_ratings.csv"
    ratings = pd.read_csv(demo_path)
    interactions = pd.DataFrame({
        "userId": ratings["userId"].astype(str),
        "item_id": ratings["item_id"].astype(str),
        "rating": pd.to_numeric(ratings["rating"], errors="coerce"),
    }).dropna()
    return interactions, "CineMatch synthetic demo interactions"
