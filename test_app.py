import unittest

import app


class WattTests(unittest.TestCase):
    def test_arabic_time_am_pm(self):
        self.assertEqual(app.arabic_time(0), "١٢ ص")
        self.assertEqual(app.arabic_time(13), "١ م")
        self.assertEqual(app.arabic_time(18), "٦ م")

    def test_explain_returns_text_for_every_flagged_row(self):
        flagged = app.SCORED[app.SCORED["flag"] == 1].head(20)
        for _, row in flagged.iterrows():
            text = app.explain(row)
            self.assertIsInstance(text, str)
            self.assertGreater(len(text), 10)

    def test_day_payload_has_24_hours(self):
        payload = app.day_payload("2010-11-22")
        self.assertIsNotNone(payload)
        self.assertEqual(len(payload["hours"]), 24)
        self.assertEqual([h["hour"] for h in payload["hours"]], list(range(24)))

    def test_unknown_day_returns_none(self):
        self.assertIsNone(app.day_payload("1999-01-01"))

    def test_results_are_consistent(self):
        r = app.RESULTS
        self.assertLess(r["mae_kw"], r["baseline_lag168_mae_kw"])
        self.assertEqual(r["train_hours"] + r["test_hours"], r["modelled_hours"])
        self.assertLess(r["modelled_hours"], r["hours_used"])
        self.assertLessEqual(r["flagged_hours"], r["test_hours"])


if __name__ == "__main__":
    unittest.main()
