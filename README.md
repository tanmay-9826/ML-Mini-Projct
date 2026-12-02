# CineMatch — Movie Recommendation System

A single-page, classification-based movie recommender built with Flask and a Random Forest classifier.

Users can create a lightweight taste profile by entering a name, selecting favourite genres, and choosing at least three movies they already like. CineMatch predicts Like probabilities for other movies and ranks recommendations. Guest Mode skips profile setup and ranks movies using audience ratings and rating counts.

## Features
- Single-page onboarding and recommendations flow
- Profile name and favourite genre selection
- Searchable movie selection
- Random Forest classification for personalized ranking
- Guest Mode with Bayesian weighted-rating ranking
- Offline starter data and pre-trained demo model
- Optional MovieLens Latest Small download and retraining

## Run locally (Windows PowerShell)

```powershell
python -m venv .venv
.venv\\Scripts\\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000.

## Train with MovieLens

```powershell
python -m pip install --upgrade certifi
python scripts/download_movielens.py
python scripts/train_model.py
```

MovieLens Latest Small contains movie ratings, not TV-series ratings. The current recommendation experience focuses on movies; `data/series.csv` is retained as catalogue data for a later extension.

## Machine-learning details
- Task: binary classification (Like = 1, Not Like = 0)
- Model: Random Forest Classifier
- Label: ratings >= 4.0 are Like; ratings below 4.0 are Not Like
- Model probabilities are ranking scores, not guarantees of enjoyment
- Bundled `data/sample_ratings.csv` is synthetic demonstration data; it is not real user feedback

## Tests

```powershell
python -m unittest tests.py -v
```

## Deployment
See [DEPLOYMENT.md](DEPLOYMENT.md). Set a strong `CINEMATCH_SECRET_KEY` environment variable on the hosting platform.

## Project structure

```text
app.py
cinematch/
  data.py
  database.py
  model.py
data/
  movies.csv
  series.csv
  sample_ratings.csv
  DATASET_NOTES.md
models/
  classifier.joblib
  metadata.json
scripts/
  download_movielens.py
  generate_demo_data.py
  train_model.py
static/
  css/style.css
  js/app.js
templates/index.html
```

MovieLens dataset: GroupLens Research, University of Minnesota — https://grouplens.org/datasets/movielens/latest/
