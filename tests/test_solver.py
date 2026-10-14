import itertools
import unittest
from nqueens.core.solver import Solver, valid_solution
from nqueens.core.session import SearchSession

class SolverTests(unittest.TestCase):
    def test_counts_uniqueness_validity(self):
        for n, expected in enumerate([1,0,0,2,10,4,40,92,352,724], 1):
            with self.subTest(n=n):
                solver = Solver(n)
                sols = [s.board for s in solver.steps() if s.kind == 'solution']
                self.assertEqual(len(sols), expected)
                self.assertEqual(len(set(sols)), expected)
                self.assertTrue(all(valid_solution(s) for s in sols))
                self.assertEqual(solver.count, expected)
                self.assertTrue(solver.complete)
                self.assertEqual(solver.placements, solver.backtracks)

    def test_independent_oracle(self):
        # 별도 순열 열거와 퀸 쌍 검사로 정답 집합 전체 비교
        for n in range(1,9):
            expected = {p for p in itertools.permutations(range(n))
                        if all(abs(p[i]-p[j]) != j-i for i in range(n) for j in range(i+1,n))}
            self.assertEqual({s.board for s in Solver(n).steps() if s.kind == 'solution'}, expected)

    def test_event_sequence(self):
        current = (-1,)*4
        previous = None
        for e in Solver(4).steps():
            if e.kind in ('try','reject'): self.assertEqual(e.board, current)
            if e.kind == 'reject':
                self.assertEqual(previous.kind, 'try')
                self.assertTrue(any(c == e.col or abs(c-e.col) == e.row-r for r,c in enumerate(current[:e.row])))
            if e.kind in ('place','remove'):
                self.assertEqual([i for i in range(4) if current[i] != e.board[i]], [e.row])
                self.assertEqual(e.board[e.row], e.col if e.kind == 'place' else -1)
                current = e.board
            if e.kind == 'solution': self.assertTrue(valid_solution(current))
            previous = e
        self.assertEqual(current, (-1,)*4)
        self.assertEqual(previous.kind, 'done')

    def test_validation(self):
        for n in (0,-1,13,1.5,'8',True):
            with self.assertRaises(ValueError): Solver(n)

    def test_pause_step_resume(self):
        s = SearchSession(4)
        s.advance()
        s.pause()
        old = (s.last,s.compute_seconds,s.solver.attempts)
        self.assertIsNone(s.advance())
        self.assertEqual(old,(s.last,s.compute_seconds,s.solver.attempts))
        self.assertIsNotNone(s.advance(single=True))
        self.assertEqual(s.state,'paused')
        s.resume()
        while s.state == 'running': s.advance()
        self.assertEqual(s.state,'completed')
        self.assertEqual(len(s.solutions),2)
        self.assertIsNone(s.advance())

    def test_stop_partial(self):
        s = SearchSession(8)
        while not s.solutions: s.advance()
        s.pause()
        s.stop()
        self.assertEqual(s.state,'stopped')
        self.assertFalse(s.solver.complete)
        self.assertEqual(len(s.solutions),1)
        s.resume()
        self.assertEqual(s.state,'stopped')
        self.assertIsNone(s.advance(single=True))

    def test_single_step_completion(self):
        s = SearchSession(1)
        s.pause()
        while s.state == 'paused': s.advance(single=True)
        self.assertEqual(s.state,'completed')
        self.assertEqual(s.solutions,[(0,)])

    def test_no_reuse(self):
        s = Solver(1)
        list(s.steps())
        with self.assertRaises(RuntimeError): list(s.steps())
