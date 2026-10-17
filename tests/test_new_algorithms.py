import threading
import unittest
from nqueens.core.registry import ALGORITHMS, make_solver
from nqueens.core.candidates import safe_mask
from nqueens.analysis.comparison import compare_n

NEW = ('diagonal_skip','mrv','bitmask')
ALL_MODES = tuple(k for k in ALGORITHMS if k != 'min_conflicts')
def solutions(mode,n,initial=None):
    s=make_solver(mode,n,initial)
    answers=[e.board for e in s.steps() if e.kind=='solution']
    return s,answers

class NewAlgorithmTests(unittest.TestCase):
    def test_all_solution_sets(self):
        for n in range(1,10):
            _,expected=solutions('row_column_skip',n)
            for mode in NEW:
                s,actual=solutions(mode,n)
                self.assertEqual(set(actual),set(expected),(mode,n))
                self.assertEqual(len(actual),len(set(actual)))
                self.assertTrue(s.complete)

    def test_fixed_queens_in_later_rows(self):
        _,answers=solutions('standard',8)
        initial=[-1]*8
        for r in (2,6): initial[r]=answers[0][r]
        expected={a for a in answers if all(c<0 or a[r]==c for r,c in enumerate(initial))}
        for mode in NEW:
            _,actual=solutions(mode,8,initial)
            self.assertEqual(set(actual),expected)

    def test_safe_candidates_and_mrv_selection(self):
        for mode in NEW:
            s=make_solver(mode,8)
            for event in s.steps():
                if event.kind=='try':
                    self.assertTrue(safe_mask(event.board,event.row,8)&(1<<event.col))
                if event.kind=='select_row':
                    counts={r:safe_mask(event.board,r,8).bit_count() for r,c in enumerate(event.board) if c<0}
                    self.assertEqual(counts[event.row],min(counts.values()))

    def test_invalid_and_single_use(self):
        for mode in NEW:
            with self.assertRaises(ValueError): make_solver(mode,4,[0,0,-1,-1])
            s,_=solutions(mode,4)
            with self.assertRaises(RuntimeError): list(s.steps())

class ComparisonTests(unittest.TestCase):
    def test_counts_and_timings(self):
        rows=compare_n(ALL_MODES,5,threading.Event(),3)
        self.assertEqual(len(rows),6)
        for row in rows:
            self.assertEqual(row['count'],10)
            self.assertLessEqual(row['min_seconds'],row['seconds'])
            self.assertLessEqual(row['seconds'],row['max_seconds'])
            self.assertEqual(row['valid_placements'],row['backtracks'])
        self.assertGreater(rows[0]['attempts'],rows[3]['attempts'])

    def test_cancel_before_and_during(self):
        cancel=threading.Event(); cancel.set()
        self.assertIsNone(compare_n(ALL_MODES,8,cancel))
        cancel.clear()
        self.assertIsNone(compare_n(ALL_MODES,8,cancel,progress=lambda *args:cancel.set()))

    def test_invalid_arguments(self):
        for modes,n,repeats in [((),4,1),(('bad',),4,1),(('mrv','mrv'),4,1),(('mrv',),11,1),(('mrv',),4,2)]:
            with self.assertRaises(ValueError):compare_n(modes,n,threading.Event(),repeats)
