from __future__ import annotations

import json
import math
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split

from .data import BASE_DIR, load_catalog, load_training_interactions

MODEL_DIR = BASE_DIR / "models"
MODEL_PATH = MODEL_DIR / "classifier.joblib"
METADATA_PATH = MODEL_DIR / "metadata.json"


def get_genres(catalog: pd.DataFrame) -> list[str]:
    values = set()
    for cell in catalog["genres"].fillna(""):
        values.update(g.strip() for g in str(cell).split("|") if g.strip())
    return sorted(values)


def build_feature_frame(
    catalog: pd.DataFrame,
    target_interactions: pd.DataFrame,
    history_interactions: pd.DataFrame,
    genres: list[str],
    *,
    subtract_target_from_history: bool,
):
    """Build target-row features from a separate history table.

    During training, the target row is removed from the history aggregates.
    During validation, the history contains training rows only, so no test label
    is available to subtract or leak into the feature values.
    """
    item_map = catalog.set_index("item_id").to_dict("index")
    targets = target_interactions[
        target_interactions["item_id"].isin(item_map)
    ].copy().reset_index(drop=True)
    history = history_interactions[
        history_interactions["item_id"].isin(item_map)
    ].copy()
    if len(targets) == 0:
        raise ValueError("No usable target interactions were found for feature generation.")

    item_groups = history.groupby("item_id")["rating"].agg(["sum", "count"]).to_dict("index")
    user_groups = history.groupby("userId")["rating"].agg(["sum", "count"]).to_dict("index")

    genre_totals: dict[tuple[str, str], float] = {}
    genre_counts: dict[tuple[str, str], int] = {}
    for row in history.itertuples(index=False):
        item_genres = [
            g for g in str(item_map[row.item_id].get("genres", "")).split("|") if g
        ]
        for genre in item_genres:
            key = (str(row.userId), genre)
            genre_totals[key] = genre_totals.get(key, 0.0) + float(row.rating)
            genre_counts[key] = genre_counts.get(key, 0) + 1

    feature_rows = []
    labels = []
    for row in targets.itertuples(index=False):
        item = item_map[row.item_id]
        item_genres = set(
            g for g in str(item.get("genres", "")).split("|") if g
        )
        user_key = str(row.userId)
        item_key = str(row.item_id)
        user_stats = user_groups.get(user_key, {"sum": 0.0, "count": 0})
        item_stats = item_groups.get(item_key, {"sum": 0.0, "count": 0})
        user_total = float(user_stats["sum"])
        user_count = int(user_stats["count"])
        item_total = float(item_stats["sum"])
        item_count = int(item_stats["count"])

        if subtract_target_from_history:
            user_total -= float(row.rating)
            user_count -= 1
            item_total -= float(row.rating)
            item_count -= 1

        features = {}
        for genre in genres:
            key = (user_key, genre)
            total = genre_totals.get(key, 0.0)
            count = genre_counts.get(key, 0)
            if subtract_target_from_history and genre in item_genres:
                total -= float(row.rating)
                count -= 1
            features[f"item_genre_{genre}"] = 1.0 if genre in item_genres else 0.0
            features[f"user_pref_{genre}"] = total / count if count > 0 else 3.0

        features["item_avg_rating"] = item_total / item_count if item_count > 0 else 3.5
        features["item_log_popularity"] = math.log1p(max(item_count, 0))
        features["release_year"] = float(item.get("release_year", 0) or 0)
        features["user_avg_rating"] = user_total / user_count if user_count > 0 else 3.5
        feature_rows.append(features)
        labels.append(1 if float(row.rating) >= 4.0 else 0)

    frame = pd.DataFrame(feature_rows).replace([np.inf, -np.inf], np.nan).fillna(0.0)
    return frame, np.asarray(labels, dtype=int), targets


def train_and_save() -> dict:
    catalog = load_catalog()
    interactions, source = load_training_interactions()
    genres = get_genres(catalog)
    interactions = interactions[
        interactions["item_id"].isin(set(catalog["item_id"]))
    ].copy().reset_index(drop=True)
    if len(interactions) < 30:
        raise ValueError("Not enough interaction rows to train. At least 30 are required.")

    all_labels = (
        pd.to_numeric(interactions["rating"], errors="coerce").fillna(0) >= 4.0
    ).astype(int)
    train_indices, test_indices = train_test_split(
        np.arange(len(interactions)),
        test_size=0.2,
        random_state=42,
        stratify=all_labels,
    )
    train_interactions = interactions.iloc[train_indices].reset_index(drop=True)
    test_interactions = interactions.iloc[test_indices].reset_index(drop=True)

    X_train, y_train, _ = build_feature_frame(
        catalog,
        train_interactions,
        train_interactions,
        genres,
        subtract_target_from_history=True,
    )
    X_test, y_test, _ = build_feature_frame(
        catalog,
        test_interactions,
        train_interactions,
        genres,
        subtract_target_from_history=False,
    )

    classifier_for_evaluation = RandomForestClassifier(
        n_estimators=160,
        max_depth=16,
        min_samples_leaf=2,
        class_weight="balanced_subsample",
        random_state=42,
        n_jobs=-1,
    )
    classifier_for_evaluation.fit(X_train, y_train)
    predictions = classifier_for_evaluation.predict(X_test)
    metrics = {
        "accuracy": round(float(accuracy_score(y_test, predictions)), 4),
        "f1_macro": round(float(f1_score(y_test, predictions, average="macro")), 4),
        "test_rows": int(len(y_test)),
        "training_rows": int(len(y_train)),
        "total_rows": int(len(interactions)),
        "liked_rows": int(all_labels.sum()),
        "not_liked_rows": int(len(all_labels) - all_labels.sum()),
        "source": source,
        "evaluation": "Random interaction holdout; test features use training interactions only",
    }

    X_full, y_full, usable_interactions = build_feature_frame(
        catalog,
        interactions,
        interactions,
        genres,
        subtract_target_from_history=True,
    )
    final_classifier = RandomForestClassifier(
        n_estimators=160,
        max_depth=16,
        min_samples_leaf=2,
        class_weight="balanced_subsample",
        random_state=42,
        n_jobs=-1,
    )
    final_classifier.fit(X_full, y_full)

    item_stats = (
        usable_interactions.groupby("item_id")["rating"]
        .agg(["mean", "count"])
        .to_dict("index")
    )
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {
            "model": final_classifier,
            "feature_columns": list(X_full.columns),
            "genres": genres,
            "item_stats": item_stats,
            "metrics": metrics,
            "source": source,
        },
        MODEL_PATH,
    )
    METADATA_PATH.write_text(
        json.dumps({"metrics": metrics, "genres": genres}, indent=2),
        encoding="utf-8",
    )
    return metrics


def load_bundle() -> dict:
    if not MODEL_PATH.exists():
        train_and_save()
    return joblib.load(MODEL_PATH)


def make_user_profile(
    favorite_genres: list[str],
    ratings: list[dict],
    catalog: pd.DataFrame,
    genres: list[str],
) -> dict:
    item_map = catalog.set_index("item_id").to_dict("index")
    totals = {g: 0.0 for g in genres}
    counts = {g: 0 for g in genres}
    user_rating_values = []
    for entry in ratings:
        item = item_map.get(str(entry.get("item_id")))
        if not item:
            continue
        rating = float(entry.get("rating", 3.0))
        user_rating_values.append(rating)
        for genre in str(item.get("genres", "")).split("|"):
            if genre in totals:
                totals[genre] += rating
                counts[genre] += 1

    favorites = set(favorite_genres)
    preferences = {}
    for genre in genres:
        if counts[genre] > 0:
            prior = 4.5 if genre in favorites else 3.0
            preferences[genre] = (totals[genre] + prior) / (counts[genre] + 1.0)
        else:
            preferences[genre] = 4.5 if genre in favorites else 3.0
    return {
        "genre_preferences": preferences,
        "average_rating": float(np.mean(user_rating_values)) if user_rating_values else 3.5,
        "history_count": len(user_rating_values),
        "favorite_genres": favorites,
    }


def recommend(
    catalog: pd.DataFrame,
    profile: dict,
    bundle: dict,
    media_type: str = "all",
    excluded_ids: set[str] | None = None,
    limit: int = 12,
) -> list[dict]:
    excluded_ids = excluded_ids or set()
    genres = bundle["genres"]
    model = bundle["model"]
    feature_columns = bundle["feature_columns"]
    item_stats = bundle.get("item_stats", {})
    candidates = catalog.copy()
    if media_type in {"movie", "series"}:
        candidates = candidates[candidates["media_type"] == media_type]
    candidates = candidates[
        ~candidates["item_id"].astype(str).isin(excluded_ids)
    ]
    if candidates.empty:
        return []

    feature_rows = []
    for item in candidates.to_dict("records"):
        genres_for_item = set(
            g for g in str(item.get("genres", "")).split("|") if g
        )
        stats = item_stats.get(str(item["item_id"]), {})
        features = {}
        for genre in genres:
            features[f"item_genre_{genre}"] = 1.0 if genre in genres_for_item else 0.0
            features[f"user_pref_{genre}"] = float(
                profile["genre_preferences"].get(genre, 3.0)
            )
        features["item_avg_rating"] = float(stats.get("mean", 3.5))
        features["item_log_popularity"] = math.log1p(float(stats.get("count", 0)))
        features["release_year"] = float(item.get("release_year", 0) or 0)
        features["user_avg_rating"] = float(profile.get("average_rating", 3.5))
        feature_rows.append(features)

    matrix = (
        pd.DataFrame(feature_rows)
        .reindex(columns=feature_columns, fill_value=0.0)
        .fillna(0.0)
    )
    if hasattr(model, "predict_proba"):
        class_positions = list(model.classes_)
        like_index = class_positions.index(1) if 1 in class_positions else 0
        scores = model.predict_proba(matrix)[:, like_index]
    else:
        scores = model.predict(matrix).astype(float)

    results = []
    favorite_genres = profile["favorite_genres"]
    for item, score in zip(candidates.to_dict("records"), scores):
        item_genres = [
            g for g in str(item.get("genres", "")).split("|") if g
        ]
        matches = [g for g in item_genres if g in favorite_genres]
        reason = "Based on the movies you selected"
        if matches:
            reason = "Matches your interests: " + ", ".join(matches[:3])
        results.append({
            "item_id": str(item["item_id"]),
            "title": str(item["title"]),
            "media_type": str(item["media_type"]),
            "genres": item_genres,
            "release_year": int(item.get("release_year", 0) or 0),
            "description": str(item.get("description", "")),
            "score": round(float(score) * 100),
            "reason": reason,
        })
    results.sort(
        key=lambda row: (row["score"], row["release_year"]),
        reverse=True,
    )
    return results[:limit]
