# CineMatch — Movie Recommendation System

CineMatch is a single-page, classification-based movie recommender built with Python, Flask, and a Random Forest classifier.

## How it works

### Personalised mode
1. Enter a profile name.
2. Select favourite genres.
3. Choose at least three movies you already like.
4. CineMatch builds a lightweight taste profile from those choices and uses the trained classifier to rank other movies.

### Guest Mode
Skip profile setup and browse movies ranked by confidence-weighted audience ratings. A Bayesian weighted rating reduces the effect of titles that have very few ratings.

## Machine-learning approach

- **Task:** Binary classification — Like (1) or Not Like (0).
- **Model:** Random Forest Classifier (scikit-learn).
- **Target:** Ratings of 4.0 or higher are labelled Like; ratings below 4.0 are Not Like.
- **Features:** Genre indicators, genre preference signals, movie average rating, rating count, release year, and average user rating.
- **Recommendation:** Predicted Like probability is used to rank candidate movies.

The displayed percentage is a model score, not a guarantee that a person will enjoy a title. This is an educational classification-based recommender, not a collaborative-filtering system.

## Dataset

The starter catalogue contains 50 hand-curated movies. A separate 30-title series catalogue is included as reference data, but the current recommendation experience recommends **movies**.

On first run, if MovieLens has not been downloaded, CineMatch generates clearly labelled synthetic demonstration interactions and trains the classifier automatically. These generated ratings are not real user feedback or real audience ratings. Guest Mode will use those synthetic statistics until the project is trained with MovieLens.

### Optional real MovieLens dataset

MovieLens Latest Small contains movie ratings, not TV-series rating history. It is downloaded locally and is not stored in this repository.

PowerShell commands:

    python -m pip install --upgrade certifi
    python scripts/download_movielens.py
    python scripts/train_model.py

The downloader uses the CA bundle provided by certifi and does not disable HTTPS certificate verification.

Source: [GroupLens MovieLens Latest](https://grouplens.org/datasets/movielens/latest/). Review the dataset terms before reuse or redistribution.

## Run locally on Windows

Open PowerShell in the repository folder:

    python -m venv .venv
    .venv\Scripts\Activate.ps1
    python -m pip install --upgrade pip
    python -m pip install -r requirements.txt
    python app.py

Open **http://127.0.0.1:5000**. On the first launch, CineMatch trains its starter classifier automatically if no model artifact is present.

If PowerShell blocks environment activation, run:

    .venv\Scripts\python.exe -m pip install -r requirements.txt
    .venv\Scripts\python.exe app.py

You can also run run_windows.bat.

## Deploy as a Python web service

- **Build command:** pip install -r requirements.txt
- **Start command:** gunicorn app:app
- **Environment variable:** CINEMATCH_SECRET_KEY — set a long, random secret on the hosting platform.

Do not use the placeholder in .env.example as a real secret. The current SQLite profile store is an academic prototype; a host with ephemeral storage may reset profiles when an instance is replaced. Persistent profiles would require managed storage and a full authentication layer.

## Project structure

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
      train_model.py
    static/
      css/style.css
      js/app.js
    templates/
      index.html
    MODEL_CARD.md
    DEPLOYMENT.md
    Procfile
    requirements.txt

## Credits

MovieLens dataset: GroupLens Research, University of Minnesota. The bundled starter interactions are synthetic and used only for demonstration.
