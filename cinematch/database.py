from __future__ import annotations

import json
import sqlite3
import uuid
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "instance" / "cinematch.db"


def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    with connect() as db:
        db.execute(
            """CREATE TABLE IF NOT EXISTS profiles (
                session_id TEXT PRIMARY KEY,
                display_name TEXT NOT NULL DEFAULT 'Movie Fan',
                favorite_genres TEXT NOT NULL DEFAULT '[]',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )"""
        )
        db.execute(
            """CREATE TABLE IF NOT EXISTS user_ratings (
                session_id TEXT NOT NULL,
                item_id TEXT NOT NULL,
                rating REAL NOT NULL CHECK(rating >= 1 AND rating <= 5),
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY(session_id, item_id),
                FOREIGN KEY(session_id) REFERENCES profiles(session_id)
            )"""
        )


def ensure_profile(session_id: str | None) -> str:
    session_id = session_id or uuid.uuid4().hex
    with connect() as db:
        db.execute("INSERT OR IGNORE INTO profiles(session_id) VALUES (?)", (session_id,))
    return session_id


def get_profile(session_id: str) -> dict[str, Any]:
    with connect() as db:
        row = db.execute("SELECT * FROM profiles WHERE session_id=?", (session_id,)).fetchone()
        likes = db.execute(
            "SELECT item_id, rating FROM user_ratings WHERE session_id=? ORDER BY updated_at DESC",
            (session_id,),
        ).fetchall()
    return {
        "display_name": row["display_name"] if row else "",
        "favorite_genres": json.loads(row["favorite_genres"]) if row else [],
        "liked_movie_ids": [entry["item_id"] for entry in likes],
        # The model uses 5-star positive examples for the titles selected in onboarding.
        "ratings": [
            {"item_id": entry["item_id"], "rating": float(entry["rating"])}
            for entry in likes
        ],
    }


def save_preferences(session_id: str, display_name: str, genres: list[str]):
    with connect() as db:
        db.execute(
            """UPDATE profiles SET display_name=?, favorite_genres=?, updated_at=CURRENT_TIMESTAMP
               WHERE session_id=?""",
            (display_name[:40] or "Movie Fan", json.dumps(genres), session_id),
        )


def save_liked_movies(session_id: str, item_ids: list[str]):
    """Replace the onboarding taste examples with the titles the user selected as liked."""
    with connect() as db:
        db.execute("DELETE FROM user_ratings WHERE session_id=?", (session_id,))
        db.executemany(
            "INSERT INTO user_ratings(session_id, item_id, rating) VALUES (?, ?, 5.0)",
            [(session_id, item_id) for item_id in item_ids],
        )
