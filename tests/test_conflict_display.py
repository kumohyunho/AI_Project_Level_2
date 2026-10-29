import unittest
from nqueens.core.solver import Step
from nqueens.ui.conflict_display import conflict_segments
class ConflictDisplayTests(unittest.TestCase):
    def test_skipped_candidates(self):
        board=(0,-1,-1,-1)
        self.assertEqual(conflict_segments(Step('skip_columns',board,1,-1)),[(1,0,0,0)])
        self.assertEqual(conflict_segments(Step('skip_diagonals',board,1,-1)),[(1,1,0,0)])
        self.assertEqual(set(conflict_segments(Step('mask',board,1,-1))),{(1,0,0,0),(1,1,0,0)})
    def test_row_skip_and_safe(self):
        board=(0,-1,-1,-1)
        self.assertEqual(len(conflict_segments(Step('skip',board,0,0))),3)
        self.assertEqual(conflict_segments(Step('try',board,1,2)),[])
        self.assertEqual(conflict_segments(Step('done',board)),[])
