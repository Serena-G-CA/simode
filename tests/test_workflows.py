import unittest
import numpy as np
from scripts.forecast import evaluate, read_series
from scripts.solve import solve


class WorkflowTests(unittest.TestCase):
    def test_periodic_series(self):
        y = np.tile([0., 8., 3.], 12)
        result, _ = evaluate(np.arange(len(y)), y, 3, 6, 6)
        self.assertEqual(result['selected'], 'seasonal')
        self.assertEqual(result['test_metrics']['prediction']['mae'], 0.)

    def test_future_cannot_change_selection_or_prior_forecast(self):
        y = np.sin(np.arange(60))
        times = np.arange(len(y))
        original, rows = evaluate(times, y, 3, 10, 10)
        y[-5:] += 100
        changed, later = evaluate(times, y, 3, 10, 10)
        self.assertEqual(original['validation_mae'], changed['validation_mae'])
        self.assertEqual([r['prediction'] for r in rows[:6]],
                         [r['prediction'] for r in later[:6]])

    def test_invalid_clock(self):
        with self.assertRaises(ValueError):
            read_series(b't,y\n0,1\n1,2\n3,3\n', 't', 'y')

    def test_capacity_changes_and_failure(self):
        problem = dict(kind='lp', sense='max', c=[3, 2],
                       A_ub=[[1, 1], [1, 0]], b_ub=[4, 2],
                       rhs_scenarios={'tight': [3, 2], 'impossible': [-1, 2]})
        cases = solve(problem)['scenarios']
        self.assertEqual(cases['tight']['objective_change'], -2)
        self.assertFalse(cases['impossible']['success'])
        self.assertNotIn('objective_change', cases['impossible'])
