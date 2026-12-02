import unittest

from app import app, CATALOG, GENRES


class CineMatchSmokeTests(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True)
        self.client = app.test_client()

    def test_home_page_renders_single_page_profile(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        page = response.get_data(as_text=True)
        self.assertIn("Build your movie taste profile", page)
        self.assertIn("Explore as guest", page)

    def test_guest_mode_returns_rated_movies(self):
        response = self.client.get("/api/guest")
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual(payload["mode"], "guest")
        self.assertGreater(len(payload["results"]), 0)
        self.assertTrue(all(movie["media_type"] == "movie" for movie in payload["results"]))

    def test_catalog_search_returns_movies(self):
        response = self.client.get("/api/catalog?q=the")
        self.assertEqual(response.status_code, 200)
        results = response.get_json()
        self.assertTrue(all("item_id" in movie for movie in results))

    def test_personalized_flow_requires_three_movies(self):
        movie_ids = CATALOG.loc[CATALOG["media_type"] == "movie", "item_id"].astype(str).tolist()
        self.assertGreaterEqual(len(movie_ids), 3)
        genre = GENRES[0]
        response = self.client.post("/api/recommendations", json={
            "display_name": "Test Profile",
            "favorite_genres": [genre],
            "liked_movie_ids": movie_ids[:2],
        })
        self.assertEqual(response.status_code, 400)
        self.assertIn("at least 3 movies", response.get_json()["error"])

    def test_personalized_flow_returns_recommendations(self):
        movie_ids = CATALOG.loc[CATALOG["media_type"] == "movie", "item_id"].astype(str).tolist()
        response = self.client.post("/api/recommendations", json={
            "display_name": "Test Profile",
            "favorite_genres": [GENRES[0]],
            "liked_movie_ids": movie_ids[:5],
        })
        self.assertEqual(response.status_code, 200, response.get_data(as_text=True))
        payload = response.get_json()
        self.assertEqual(payload["mode"], "personalized")
        self.assertGreater(len(payload["results"]), 0)
        self.assertTrue(all("score" in movie for movie in payload["results"]))


if __name__ == "__main__":
    unittest.main()
