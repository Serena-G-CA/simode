import unittest
import numpy as np
from benchmarks.stars_predict import evaluate, parse, probabilities


def fixture(reverse=False, flip_test=False):
    rows = ["season,celebrity_name,results,week1_judge1_score,week2_judge1_score"]
    for s in (1, 2, 3):
        flip = flip_test and s == 3
        rows += [f"{s},A,{'1st Place' if flip else 'Eliminated Week 1'},4,0",
                 f"{s},B,{'Eliminated Week 1' if flip else '1st Place'},8,9",
                 f"{s},C,2nd Place,7,8"]
    return ("\n".join(rows[:1] + (list(reversed(rows[1:])) if reverse else rows[1:]))+"\n").encode()


class StarsPredictionTests(unittest.TestCase):
    def run_fixture(self, raw):
        return evaluate(raw, train_end=1, validation_end=2, require_full=False)

    def test_probability_and_order(self):
        a = self.run_fixture(fixture())
        b = self.run_fixture(fixture(reverse=True))
        self.assertEqual(a["models"], b["models"])
        self.assertEqual(a["event_counts"], dict(train=1, validation=1, test=1))
        for model in a["models"].values():
            self.assertAlmostEqual(sum(model["test"]["weeks"][0]["probabilities"]), 1)
        self.assertGreater(a["models"]["current_score"]["test"]["top1"], 0)

    def test_frozen_selection(self):
        a = self.run_fixture(fixture())
        b = self.run_fixture(fixture(flip_test=True))
        self.assertEqual(a["candidates"], b["candidates"])
        for key in ("current_score", "score_history"):
            self.assertEqual(a["models"][key]["coefficients"], b["models"][key]["coefficients"])
            self.assertNotEqual(a["models"][key]["test"]["log_loss"], b["models"][key]["test"]["log_loss"])

    def test_future_scores_not_features(self):
        a = parse(fixture())[0]
        b = parse(fixture().replace(b",8,9", b",8,999"))[0]
        for e, f in zip(a, b):
            np.testing.assert_array_equal(e[3], f[3])

    def test_full_inventory_and_invalid_schema(self):
        with self.assertRaises(ValueError):
            evaluate(fixture())
        with self.assertRaises(ValueError):
            parse(b"foo,bar\n1,2\n")

    def test_numerical_stability(self):
        p = probabilities(np.array([[1000.], [-1000.]]), np.array([2.]))
        self.assertAlmostEqual(float(p.sum()), 1)
