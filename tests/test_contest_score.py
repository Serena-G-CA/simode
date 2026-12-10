import unittest
from unittest.mock import patch
from benchmarks.contest_score import score

class TestContestScore(unittest.TestCase):
    @patch("benchmarks.contest_score.parse")
    def test_independent_scoring(self,parse):
        parse.return_value=([(30,1,["A","B"],None,1)],set(range(1,35)),{})
        rows=[{"season":30,"week":1,"contestants":["A","B"],"probabilities":[.2,.8]}]
        submission={k:rows for k in ("current_score","score_history","uniform")}
        r=score(b"fixture",submission)
        self.assertAlmostEqual(r["scores"]["score_history"]["brier"],.08)
        self.assertEqual(r["scores"]["score_history"]["top1"],1)
        submission["uniform"]=[]
        with self.assertRaisesRegex(ValueError,"Missing"):
            score(b"fixture",submission)

if __name__=="__main__":
    unittest.main()
