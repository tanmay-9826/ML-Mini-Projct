from __future__ import annotations

import os
from flask import Flask, jsonify, render_template, request, session

from cinematch.data import load_catalog
from cinematch.database import (
    ensure_profile,
    get_profile,
    init_db,
    save_liked_movies,
    save_preferences,
)
from cinematch.model import get_genres, load_bundle, make_user_profile, recommend

app = Flask(__name__)
app.secret_key = os.environ.get("CINEMATCH_SECRET_KEY", "replace-this-before-public-deployment")
app.config.update(
    JSON_SORT_KEYS=False,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
)

init_db()
CATALOG = load_catalog()
BUNDLE = load_bundle()
GENRES = get_genres(CATALOG)
ITEM_LOOKUP = CATALOG.set_index("item_id").to_dict("index")


def current_session_id():
    if "cinematch_session" not in session:
        session["cinematch_session"] = ensure_profile(None)
    else:
        ensure_profile(session["cinematch_session"])
    return session["cinematch_session"]


def top_rated_movies(limit: int = 12) -> list[dict]:
    """Return confidence-weighted audience favourites for the Guest and quick-pick views."""
    item_stats = BUNDLE.get("item_stats", {})
    movies = CATALOG[CATALOG["media_type"] == "movie"]
    observed = []
    for item in movies.to_dict("records"):
        stats = item_stats.get(str(item["item_id"]), {})
        count = int(stats.get("count", 0) or 0)
        average = float(stats.get("mean", 0) or 0)
        if count:
            observed.append((item, average, count))

    if not observed:
        observed = [(item, 0.0, 0) for item in movies.to_dict("records")]

    total_count = sum(count for _, _, count in observed)
    global_average = (
        sum(avg * count for _, avg, count in observed) / total_count
        if total_count else 0.0
    )
    minimum_votes = 10
    qualified = [row for row in observed if row[2] >= minimum_votes]
    if len(qualified) < min(limit, 8):
        qualified = observed

    confidence = 20
    results = []
    for item, average, count in qualified:
        weighted = (
            (count / (count + confidence)) * average
            + (confidence / (count + confidence)) * global_average
        ) if count else 0.0
        results.append({
            "item_id": str(item["item_id"]),
            "title": str(item["title"]),
            "media_type": "movie",
            "genres": [g for g in str(item.get("genres", "")).split("|") if g],
            "release_year": int(item.get("release_year", 0) or 0),
            "avg_rating": round(average, 2) if count else None,
            "rating_count": count,
            "guest_score": round(weighted, 2) if count else None,
            "reason": "Highly rated by MovieLens users" if count else "Popular catalogue pick",
        })
    results.sort(
        key=lambda row: (
            row["guest_score"] or 0,
            row["rating_count"],
            row["release_year"],
        ),
        reverse=True,
    )
    return results[:limit]


@app.get("/")
def index():
    session_id = current_session_id()
    profile = get_profile(session_id)
    selected = []
    for item_id in profile["liked_movie_ids"]:
        item = ITEM_LOOKUP.get(item_id)
        if item and item.get("media_type") == "movie":
            selected.append({
                "item_id": item_id,
                "title": str(item["title"]),
                "release_year": int(item.get("release_year", 0) or 0),
                "genres": [g for g in str(item.get("genres", "")).split("|") if g],
            })
    return render_template(
        "index.html",
        genres=GENRES,
        profile=profile,
        selected_movies=selected,
        featured=top_rated_movies(12),
        model_source=BUNDLE.get("source", "Unknown"),
    )


@app.get("/api/catalog")
def api_catalog():
    query = request.args.get("q", "").strip().casefold()
    if len(query) < 2:
        return jsonify([])
    rows = CATALOG[CATALOG["media_type"] == "movie"]
    rows = rows[rows["title"].str.casefold().str.contains(query, regex=False)]
    result = []
    for item in rows.head(12).to_dict("records"):
        result.append({
            "item_id": str(item["item_id"]),
            "title": str(item["title"]),
            "release_year": int(item.get("release_year", 0) or 0),
            "genres": [g for g in str(item.get("genres", "")).split("|") if g],
        })
    return jsonify(result)


@app.post("/api/recommendations")
def api_recommendations():
    payload = request.get_json(silent=True) or {}
    display_name = str(payload.get("display_name", "")).strip()[:40]
    favorite_genres = payload.get("favorite_genres", [])
    liked_ids = payload.get("liked_movie_ids", [])

    if not display_name:
        return jsonify({"error": "Enter a profile name to continue."}), 400
    if not isinstance(favorite_genres, list):
        return jsonify({"error": "Choose your favourite genres."}), 400
    if not isinstance(liked_ids, list):
        return jsonify({"error": "Select a few movies you already enjoy."}), 400

    genres = [g for g in dict.fromkeys(str(g) for g in favorite_genres) if g in GENRES]
    movie_ids = []
    for item_id in dict.fromkeys(str(value) for value in liked_ids):
        item = ITEM_LOOKUP.get(item_id)
        if item and item.get("media_type") == "movie":
            movie_ids.append(item_id)

    if not genres:
        return jsonify({"error": "Select at least one favourite genre."}), 400
    if len(movie_ids) < 3:
        return jsonify({
            "error": "Select at least 3 movies you like so CineMatch can learn your taste."
        }), 400

    session_id = current_session_id()
    save_preferences(session_id, display_name, genres)
    save_liked_movies(session_id, movie_ids)
    profile_data = get_profile(session_id)
    user_profile = make_user_profile(genres, profile_data["ratings"], CATALOG, GENRES)
    results = recommend(
        CATALOG,
        user_profile,
        BUNDLE,
        media_type="movie",
        excluded_ids=set(movie_ids),
        limit=18,
    )
    return jsonify({
        "mode": "personalized",
        "display_name": display_name,
        "results": results,
        "selected_count": len(movie_ids),
    })


@app.get("/api/guest")
def api_guest():
    return jsonify({"mode": "guest", "results": top_rated_movies(18)})


@app.get("/health")
def health():
    return jsonify({
        "status": "ok",
        "catalogue_movies": int((CATALOG["media_type"] == "movie").sum()),
        "model_source": BUNDLE.get("source"),
    })


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=os.environ.get("FLASK_DEBUG") == "1",
    )
