# Deployment

The app builds its Random Forest model on first startup if `models/classifier.joblib` is absent. A fresh clone therefore does not need a large binary model file. By default it trains using clearly labelled synthetic demonstration interactions generated from the starter movie catalogue. To train with real MovieLens ratings, download the dataset and run the training script before deploying, or include that dataset in the deployment build without committing it to GitHub.

## Generic Python web service
- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn app:app`
- Environment variable: set `CINEMATCH_SECRET_KEY` to a long random secret.

The `Procfile` contains the Gunicorn start command. Do not commit `.env` files, API keys, passwords or credentials. The SQLite profile database is local to the app instance and may reset on hosts with ephemeral storage. This prototype does not provide password-based accounts.

After deployment, test Guest Mode and the personalized flow (profile name, genre selection, at least three liked movies, recommendations).