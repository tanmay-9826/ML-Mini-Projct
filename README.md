# CineMatch — Movie Recommendation System

CineMatch is a single-page, classification-based movie recommender built with Python, Flask, and a Random Forest classifier.

## User experience

### Personalised mode
1. Enter a profile name.
2. Select favourite genres.
3. Pick at least three movies you already like.
4. CineMatch creates a taste profile from those choices and ranks other movies using the trained classifier.

### Guest Mode
Skip profile setup and browse movies ranked by audience ratings. CineMatch uses a Bayesian weighted-rating score so that a high score with very few ratings does not automatically outrank a well-rated title with more ratings.

## Machine-learning approach
- **Task:** Binary classification — Like (1) or Not Like (0).
- **Model:** Random Forest Classifier (scikit-learn).
- **Target:** Ratings of 4.0 or higher are Like; ratings below 4.0 are Not Like.
- **Features:** Genre indicators, user genre-rating preferences, movie average rating, rating count, release year, and user average rating.
- **Recommendation:** Predicted probability of Like is used to rank candidate movies.

The displayed percentage is a model score, not a guarantee that a person will enjoy a title. This is an educational classification-based recommender, not a collaborative-filtering system.

## Dataset
The starter catalogue contains 50 hand-curated movies and a separate 30-title series reference catalogue. The current website recommends **movies**.

On first run, if MovieLens is not available, CineMatch generates deterministic synthetic interactions for an offline demonstration and trains the model automatically. These generated ratings are not real user feedback or real audience scores. Guest Mode will therefore show synthetic sample statistics until you download MovieLens and retrain.

### Optional real MovieLens dataset
MovieLens Latest Small is downloaded locally and is not stored in this repository. It contains movie ratings, not TV-series rating history.

```powershell
python -m pip install --upgrade certifi
python scripts/download_movielens.py
python scripts/train_model.py
```

The downloader validates HTTPS certificates using certifi. The generated dataset folder and trained model artifacts are excluded by .gitignore.

Source: [GroupLens MovieLens Latest](https://grouplens.org/datasets/movielens/latest/). Review the dataset's terms before reuse or redistribution.

## Run locally on Windows

Open PowerShell in the repository folder:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000. The first launch trains the starter classifier automatically if no model file is present.

If PowerShell blocks environment activation, use the environment's Python directly:

```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe app.py
```

You can also run run_windows.bat.

## Tests

```powershell
python -m unittest tests.py -v
```

## Deploy as a Python web service

- **Build command:** pip install -r requirements.txt
- **Start command:** gunicorn app:app
- **Environment variable:** CINEMATCH_SECRET_KEY — set a long, random secret on the hosting platform.

Do not use the example secret from .env.example in a real deployment. The current SQLite profile store is a lightweight academic prototype; a hosting platform with ephemeral storage may reset profiles when an instance is replaced. Persistent profiles would require managed storage and a full authentication layer.

## Project structure

```text
app.py
cinematch/
  __init__.py
  data.py
  database.py
  model.py
data/
  movies.csv
  series.csv
  DATASET_NOTES.md
scripts/
  download_movielens.py
  generate_demo_data.py
  train_model.py
static/
  css/style.css
  js/app.js
templates/index.html
tests.py
MODEL_CARD.md
DEPLOYMENT.md
Procfile
requirements.txt
```

## Credits

MovieLens dataset: GroupLens Research, University of Minnesota. The starter data generator is synthetic and is used only for demonstration.
