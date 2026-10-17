import threading
import unittest
from unittest.mock import patch
from nqueens.core.min_conflicts import MinConflictsSolver
from nqueens.core.registry import ALGORITHMS,make_solver
from nqueens.core.session import SearchSession
from nqueens.core.solver import valid_solution
from nqueens.analysis.comparison import compare_n

class MinConflictsTests(unittest.TestCase):
    def test_valid_solution_across_sizes_and_seeds(self):
        for n in (1,4,5,8,12):
            for seed in range(10):
                s=MinConflictsSolver(n,seed=seed)
                answers=[e.board for e in s.steps() if e.kind=='solution']
                self.assertEqual(len(answers),1,(n,seed))
                self.assertTrue(valid_solution(answers[0]))
                self.assertEqual(s.outcome,'solved')
                self.assertFalse(s.exhaustive)

    def test_fixed_preserved_and_minimum_chosen(self):
        initial=[-1]*8; initial[3]=5
        s=MinConflictsSolver(8,initial,seed=3)
        previous=None
        for e in s.steps():
            self.assertEqual(e.board[3],5)
            if e.kind=='move':
                costs=[s.conflicts_at(previous,e.row,c) for c in range(8)]
                self.assertEqual(costs[e.col],min(costs))
            previous=e.board
        self.assertEqual(s.count,1)

    def test_bounded_failure_is_not_proof(self):
        # N=4에서 (0,0) 고정은 완성 불가. 한도 결과는 일반적으로도 증명이 아니다.
        s=MinConflictsSolver(4,[0,-1,-1,-1],seed=1,max_steps=4,max_restarts=2)
        events=list(s.steps())
        self.assertEqual(s.outcome,'limit')
        self.assertEqual(s.count,0)
        self.assertLessEqual(s.moves,8)
        self.assertEqual(events[-1].kind,'done')
        for n in (2,3):
            s=MinConflictsSolver(n)
            list(s.steps()); self.assertEqual(s.outcome,'no_solution')

    def test_pause_step_stop_and_registry_removal(self):
        self.assertNotIn('neighborhood_skip',ALGORITHMS)
        s=SearchSession(8,algorithm='min_conflicts')
        s.pause(); self.assertIsNone(s.advance())
        self.assertIsNotNone(s.advance(single=True))
        self.assertEqual(s.state,'paused')
        s.resume(); self.assertIsNotNone(s.advance())
        s.stop(); self.assertEqual(s.state,'stopped'); self.assertIsNone(s.advance())
        with self.assertRaises(ValueError): make_solver('neighborhood_skip',8)

    def test_first_solution_comparison(self):
        rows=compare_n(ALGORITHMS,8,threading.Event(),3,scope='first')
        self.assertEqual(len(rows),7)
        for r in rows:
            self.assertEqual(r['count'],1)
            self.assertEqual(r['successes'],3)
            self.assertEqual(r['scope'],'first')
        with self.assertRaises(ValueError): compare_n(ALGORITHMS,4,threading.Event())

    def test_failed_run_visible_in_comparison(self):
        real=MinConflictsSolver
        with patch('nqueens.analysis.comparison.MinConflictsSolver',side_effect=lambda n,seed:real(n,[0,-1,-1,-1],seed,max_steps=1,max_restarts=1)):
            row=compare_n(['min_conflicts'],4,threading.Event(),1,scope='first')[0]
        self.assertEqual(row['successes'],0)
        self.assertEqual(row['count'],0)
        self.assertGreater(row['seconds'],0)
