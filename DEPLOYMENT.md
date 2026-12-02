# Deployment notes

## Public web-service deployment

This repository contains a Flask application and a Procfile for platforms that support Python web services.

Use these settings:
- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn app:app`

Set the following environment variable in the hosting provider's dashboard:
- `CINEMATCH_SECRET_KEY`: a long, random secret value generated for this deployment.

Do not use the example value from `.env.example` in a real deployment. Never commit real API keys, passwords, or secret values.

## Data and model startup
The app loads the model when it starts. If no trained model is present, it generates synthetic demonstration interactions and trains a Random Forest classifier automatically. This keeps the starter deployment self-contained.

To train on MovieLens instead, download the dataset and run the training script before deploying. The downloaded dataset and generated model files are ignored by Git and should not be uploaded.

## Storage limitation
The current profile store uses a local SQLite database. Hosting platforms with ephemeral filesystems may reset profile data when instances restart or are replaced. This is an academic prototype; persistent multi-user profiles would need managed database storage and a proper authentication system.

## After deployment
Test both user flows:
1. Create a profile, select favourite genres and at least three movies, then generate recommendations.
2. Open Guest Mode and confirm that the ranked movies appear.

The current site recommends movies. The series CSV is reference catalogue data for a possible later extension; the MovieLens training dataset contains movies, not series ratings.
