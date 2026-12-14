"""Regression checks for the recommendation cell, using controlled purchase data."""

import json
import unittest
from pathlib import Path

import pandas as pd


NOTEBOOK = Path(__file__).resolve().parents[1] / "notebooks/chinook_python_analysis.ipynb"
cells = json.loads(NOTEBOOK.read_text(encoding="utf-8"))["cells"]
SOURCE = next(
    "".join(cell["source"])
    for cell in cells
    if "recommendations" in cell.get("metadata", {}).get("tags", [])
)


def fixture():
    invoices = pd.DataFrame({
        "invoice_id": [1, 2, 3],
        "customer_id": [1, 1, 2],
        "total_usd": [100.0, 50.0, 1000.0],
    })
    lines = pd.DataFrame([
        (1, 1, 1, 1.0), (2, 1, 2, 99.0), (3, 2, 3, 50.0),
        (4, 3, 4, 10.0), (5, 3, 5, 20.0), (6, 3, 6, 10.0),
        (7, 3, 7, 10.0), (8, 3, 8, 10.0), (9, 3, 9, 20.0),
        (10, 3, 10, 20.0), (11, 3, 11, 20.0), (12, 3, 12, 880.0),
    ], columns=["invoice_line_id", "invoice_id", "track_id", "total_line"])
    genres = ["Rock", "Jazz", "Pop", "Jazz", "Pop", "Jazz", "Jazz", "Jazz",
              "Pop", "Pop", "Pop", "Rock"]
    tracks = pd.DataFrame({
        "track_id": range(1, 13), "track_name": [f"Track {i}" for i in range(1, 13)],
        "artist_name": ["Artist"] * 12, "genre_name": genres,
    })
    return {"df_invoice": invoices, "df_invoice_line": lines, "df_track": tracks}


def run_cell(tables):
    namespace = dict(tables)
    exec(compile(SOURCE, str(NOTEBOOK), "exec"), namespace)
    return namespace


class RecommendationTests(unittest.TestCase):
    def test_line_revenue_preserved_and_favorite_genres_correct(self):
        tables = fixture()
        result = run_cell(tables)
        history = result["df_purchase_history"]
        self.assertEqual(len(history), len(tables["df_invoice_line"]))
        self.assertAlmostEqual(history["total_line"].sum(), 1150.0)
        genres = result["df_favorite_genres"]
        first = genres.loc[genres["customer_id"] == 1].set_index("genre_name")
        self.assertEqual(first["customer_genre_spent"].to_dict(),
                         {"Jazz": 99.0, "Pop": 50.0, "Rock": 1.0})
        self.assertAlmostEqual(genres["customer_genre_spent"].sum(), 1150.0)
        self.assertAlmostEqual(result["popular_tracks_by_genre"]["track_genre_sales"].sum(), 1150.0)
        top = result["df_top_customer_genres"]
        self.assertEqual(top.loc[top["customer_id"] == 1, "genre_name"].tolist(), ["Jazz", "Pop"])

    def test_excludes_purchased_and_limits_each_genre_with_stable_ties(self):
        result = run_cell(fixture())
        recs = result["final_recommendations"]
        first = recs.loc[recs["customer_id"] == 1]
        self.assertEqual(first["track_id"].tolist(), [4, 6, 7, 5, 9, 10])
        self.assertFalse(recs.duplicated(["customer_id", "track_id"]).any())
        self.assertTrue((recs.groupby(["customer_id", "genre_name"]).size() <= 3).all())
        bought = result["purchased_tracks"]
        self.assertTrue(recs.merge(bought, on=["customer_id", "track_id"]).empty)

    def test_duplicate_track_reference_rejected(self):
        tables = fixture()
        tables["df_track"] = pd.concat([tables["df_track"], tables["df_track"].iloc[[0]]])
        with self.assertRaises(pd.errors.MergeError):
            run_cell(tables)

    def test_missing_track_reference_rejected(self):
        tables = fixture()
        tables["df_track"] = tables["df_track"].iloc[1:]
        with self.assertRaises(ValueError):
            run_cell(tables)

    def test_duplicate_invoice_line_rejected(self):
        tables = fixture()
        tables["df_invoice_line"] = pd.concat([
            tables["df_invoice_line"], tables["df_invoice_line"].iloc[[0]]
        ])
        with self.assertRaises(ValueError):
            run_cell(tables)

    def test_no_unpurchased_candidates_returns_empty(self):
        tables = fixture()
        tables["df_invoice_line"] = tables["df_invoice_line"].iloc[:3]
        self.assertTrue(run_cell(tables)["final_recommendations"].empty)


if __name__ == "__main__":
    unittest.main()
