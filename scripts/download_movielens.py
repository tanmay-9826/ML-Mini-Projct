from __future__ import annotations

import ssl
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

import certifi

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "data" / "movielens" / "ml-latest-small"
URL = "https://files.grouplens.org/datasets/movielens/ml-latest-small.zip"


def main() -> None:
    DEST.mkdir(parents=True, exist_ok=True)
    archive_path = ROOT / "data" / "movielens" / "ml-latest-small.zip"
    temp_path = archive_path.with_suffix(".download")

    print("Downloading MovieLens Latest Small from GroupLens...")
    request = urllib.request.Request(
        URL,
        headers={"User-Agent": "CineMatch educational project"},
    )
    # Use the CA bundle installed by certifi instead of relying on a missing
    # or incomplete certificate store in some Windows Python installations.
    ssl_context = ssl.create_default_context(cafile=certifi.where())

    try:
        with urllib.request.urlopen(request, timeout=60, context=ssl_context) as response:
            temp_path.write_bytes(response.read())
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        temp_path.unlink(missing_ok=True)
        raise SystemExit(
            "MovieLens download failed. Check your internet connection and run "
            "'python -m pip install --upgrade certifi', then try again.\n"
            f"Details: {exc}"
        ) from exc

    try:
        with zipfile.ZipFile(temp_path) as archive:
            if archive.testzip() is not None:
                raise zipfile.BadZipFile("The downloaded ZIP failed its integrity check.")
            prefix = "ml-latest-small/"
            required = {"movies.csv", "ratings.csv"}
            found = set()
            for member in archive.infolist():
                if member.filename.startswith(prefix) and not member.is_dir():
                    relative = member.filename[len(prefix):]
                    if relative in {"movies.csv", "ratings.csv", "README.txt", "tags.csv", "links.csv"}:
                        target = DEST / relative
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes(archive.read(member))
                        found.add(relative)
            missing = required - found
            if missing:
                raise zipfile.BadZipFile(
                    "The archive did not contain required file(s): " + ", ".join(sorted(missing))
                )
    except (zipfile.BadZipFile, OSError) as exc:
        raise SystemExit(f"Could not extract the MovieLens archive: {exc}") from exc
    finally:
        temp_path.unlink(missing_ok=True)

    print(f"Downloaded files to: {DEST}")
    print("Verified: movies.csv and ratings.csv are present.")
    print("Next run: python scripts/train_model.py")


if __name__ == "__main__":
    main()
