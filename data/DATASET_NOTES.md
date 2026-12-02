# Dataset notes

## Included starter catalogue
- `movies.csv`: 50 hand-curated starter movie entries.
- `series.csv`: retained data for a possible future extension; the current CineMatch experience recommends movies only.
- `sample_ratings.csv`: generated demo interactions for 180 fictional demo users. These ratings are **synthetic** and exist only to let the classifier and Guest Mode work offline. They are not real audience ratings.

The starter movie catalogue is intentionally small. It does not include official posters, critic scores, streaming availability, or a live rating feed.

## Optional real MovieLens ratings
Run `python scripts/download_movielens.py` on a machine with internet access. The script downloads GroupLens MovieLens Latest Small to `data/movielens/ml-latest-small/`, then run `python scripts/train_model.py`.

MovieLens Latest Small is described by GroupLens as 100,836 ratings across 9,742 movies from 610 users. Its README describes historical rating activity through September 24, 2018, with the dataset generated on September 26, 2018. It is not a current popularity feed or a stable research benchmark. Review the terms in the downloaded archive before use or redistribution.

Source: https://grouplens.org/datasets/movielens/latest/
Dataset README: https://files.grouplens.org/datasets/movielens/ml-latest-small-README.html
Citation: Harper, F. M., & Konstan, J. A. (2015). The MovieLens Datasets: History and Context. ACM Transactions on Interactive Intelligent Systems, 5(4).
