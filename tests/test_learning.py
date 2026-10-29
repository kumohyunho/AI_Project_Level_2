import unittest
from nqueens.ui.learning import conflicts
from nqueens.core.min_conflicts import MinConflictsSolver
class LearningTests(unittest.TestCase):
    def test_reasons(self):
        self.assertEqual(conflicts((0,-1,3,-1),1,1),[(0,0,'대각선')])
        self.assertEqual(conflicts((0,-1),0,1),[(0,0,'행')])
        self.assertEqual(conflicts((0,-1),1,0),[(0,0,'열')])
        self.assertEqual(conflicts((0,-1),0,0),[])
    def test_seed_repeat(self):
        a=MinConflictsSolver(8,seed=7); b=MinConflictsSolver(8,seed=7)
        self.assertEqual(list(a.steps()),list(b.steps()))
