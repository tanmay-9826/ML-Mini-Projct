# CineMatch model card

## Model and intended use
Random Forest binary classifier for an educational movie-recommendation demonstration. The app ranks movies for a lightweight taste profile built from selected genres and movies the user says they like.

## Prediction target and features
Ratings of 4.0 or higher are labelled Like (1); ratings below 4.0 are Not Like (0). Features include item genres, user genre-rating averages, item rating averages and rating counts, release year, and overall user average rating. During onboarding, selected movies are treated as positive 5-star examples to build a preference profile.

## Data
If MovieLens Latest Small has been downloaded, the training script uses its movie ratings. Otherwise, a clearly labelled synthetic demo interaction set is generated from the bundled starter catalogue. Synthetic interactions are not real audience feedback. MovieLens contains movie ratings, not TV-series rating labels. The current recommender experience recommends movies only.

## Evaluation and limitations
The training script reports accuracy and macro F1 on a stratified random interaction holdout. These metrics measure classification against rating-derived labels, not user satisfaction or recommendation ranking quality. Stronger evaluation would use user-wise or time-based splits and ranking metrics such as Precision@K, Recall@K, or NDCG. Predicted like scores are estimates, not guarantees. Cold-start profiles use only a few selections.
