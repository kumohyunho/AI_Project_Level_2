import unittest
from nqueens.core.algorithm_modes import algorithm_session
from nqueens.core.row_column_skip import RowColumnSkipSolver
from nqueens.core.row_skip import RowSkipSolver
from nqueens.core.solver import valid_solution

class RowColumnSkipTests(unittest.TestCase):
    def test_empty_boards_same_solutions(self):
        for n in range(1,11):
            a,b = RowSkipSolver(n,[-1]*n),RowColumnSkipSolver(n,[-1]*n)
            sa=[e.board for e in a.steps() if e.kind=='solution']
            sb=[e.board for e in b.steps() if e.kind=='solution']
            self.assertEqual(sa,sb)
            self.assertTrue(all(valid_solution(s) for s in sb))
            self.assertEqual(a.attempts-b.attempts,b.skipped_column_cells)
            self.assertEqual(a.skipped_cells,b.skipped_cells)
            if n>=4: self.assertLess(b.attempts,a.attempts)

    def test_occupied_columns_never_tried(self):
        s=RowColumnSkipSolver(8,[-1,0,-1,-1,-1,-1,-1,-1])
        exclusions=0
        for e in s.steps():
            self.assertEqual(e.board[1],0)
            if e.kind=='try': self.assertNotIn(e.col,e.board)
            if e.kind=='skip_columns':
                self.assertGreaterEqual(e.row,0)
                exclusions+=sum(c>=0 for c in e.board)
        self.assertEqual(exclusions,s.skipped_column_cells)
        self.assertGreater(exclusions,0)

    def test_fixed_solutions(self):
        for initial,count in [([-1,0,-1,-1],1),([0,-1,-1,-1],0),([1,3,0,2],1)]:
            a=RowSkipSolver(4,initial)
            b=RowColumnSkipSolver(4,initial)
            aa=[e.board for e in a.steps() if e.kind=='solution']
            bb=[e.board for e in b.steps() if e.kind=='solution']
            self.assertEqual(aa,bb)
            self.assertEqual(len(bb),count)

    def test_initial_conflicts_and_reuse_rejected(self):
        with self.assertRaises(ValueError): RowColumnSkipSolver(4,[0,0,-1,-1])
        s=RowColumnSkipSolver(1,[-1])
        list(s.steps())
        with self.assertRaises(RuntimeError): list(s.steps())

    def test_controls_and_factory(self):
        s=algorithm_session('row_column_skip',8,[-1]*8)
        self.assertIsInstance(s.solver,RowColumnSkipSolver)
        s.advance()
        s.pause()
        old=s.last
        self.assertIsNone(s.advance())
        self.assertIs(s.last,old)
        s.advance(single=True)
        self.assertEqual(s.state,'paused')
        s.resume()
        while not s.solutions: s.advance()
        s.stop()
        self.assertEqual(s.state,'stopped')
        self.assertEqual(len(s.solutions),1)
