from __future__ import annotations

import random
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


def generate_demo_interactions(catalog: pd.DataFrame | None = None) -> pd.DataFrame:
    """Create deterministic synthetic ratings for an offline demonstration."""
    catalog = catalog if catalog is not None else load_catalog()
    movies = catalog[catalog["media_type"] == "movie"].reset_index(drop=True)
    rng = random.Random(84)
    genres = sorted({
        genre
        for cell in movies["genres"]
        for genre in str(cell).split("|")
        if genre
    })
    rows = []
    for user_id in range(1, 181):
        preferences = set(rng.sample(genres, k=min(rng.randint(2, 5), len(genres))))
        chosen = rng.sample(
            movies.to_dict("records"),
            k=min(30, len(movies)),
        )
        for item in chosen:
            item_genres = set(str(item["genres"]).split("|"))
            overlap = len(item_genres & preferences) / max(1, len(item_genres))
            raw_rating = 1.75 + 4.7 * overlap + rng.gauss(0, 0.68)
            rating = max(1, min(5, round(raw_rating * 2) / 2))
            rows.append({
                "userId": str(user_id),
                "item_id": str(item["item_id"]),
                "rating": rating,
            })
    return pd.DataFrame(rows)


def load_training_interactions() -> tuple[pd.DataFrame, str]:
    """Prefer MovieLens ratings; otherwise generate clearly-labelled demo interactions."""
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
    if demo_path.exists():
        ratings = pd.read_csv(demo_path)
        interactions = pd.DataFrame({
            "userId": ratings["userId"].astype(str),
            "item_id": ratings["item_id"].astype(str),
            "rating": pd.to_numeric(ratings["rating"], errors="coerce"),
        }).dropna()
    else:
        interactions = generate_demo_interactions()
    return interactions, "CineMatch synthetic demo interactions"
