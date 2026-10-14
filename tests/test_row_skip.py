import unittest
from nqueens.core.solver import Solver
from nqueens.core.row_skip import RowSkipSolver
from nqueens.core.session import SearchSession
from nqueens.core.selection import closest_solution, matching_queens
from nqueens.game.model import Game, Puzzle

class SelectionTests(unittest.TestCase):
    def test_completed_answer_kept(self):
        solutions = tuple(e.board for e in Solver(8).steps() if e.kind == 'solution')
        for solution in solutions:
            self.assertEqual(closest_solution(solutions,solution),solution)
            game = Game(Puzzle(8,'challenge',solutions))
            game.board = list(solution)
            game.reveal()
            self.assertEqual(tuple(game.board),solution)
            self.assertEqual(game.reveal_matches,8)

    def test_partial_matches_maximized(self):
        solutions = tuple(e.board for e in Solver(8).steps() if e.kind == 'solution')
        for reference in [(-1,0,-1,-1,-1,-1,-1,-1), (0,0,0,0,0,0,0,0), (7,-1,2,-1,3,-1,4,-1)]:
            chosen = closest_solution(solutions,reference)
            self.assertEqual(matching_queens(chosen,reference),max(sum(c>=0 and c==s[r] for r,c in enumerate(reference)) for s in solutions))
        self.assertEqual(closest_solution(solutions,[-1]*8),solutions[0])

    def test_similarity_before_weight(self):
        sols = ((1,3,0,2),(2,0,3,1))
        puzzle = Puzzle(4,'weighted',sols,weights=((1,9,1,1),(1,1,1,9),(9,1,1,1),(1,1,9,1)))
        game = Game(puzzle)
        game.board = [2,-1,-1,-1]
        game.reveal()
        self.assertEqual(tuple(game.board),sols[1])
        self.assertEqual(game.reveal_matches,1)

class RowSkipTests(unittest.TestCase):
    def test_matches_filtered_standard_solver(self):
        for n in range(4,9):
            solutions = [e.board for e in Solver(n).steps() if e.kind == 'solution']
            for seed in solutions[::max(1,len(solutions)//5)]:
                initial = tuple(c if r%2 else -1 for r,c in enumerate(seed))
                expected = {s for s in solutions if all(c < 0 or s[r]==c for r,c in enumerate(initial))}
                actual = {e.board for e in RowSkipSolver(n,initial).steps() if e.kind == 'solution'}
                self.assertEqual(actual,expected)

    def test_row2_col1_always_preserved_and_skipped(self):
        initial = [-1,0,-1,-1,-1,-1,-1,-1]
        solver = RowSkipSolver(8,initial)
        skips = 0
        all_skips = 0
        for e in solver.steps():
            self.assertEqual(e.board[1],0)
            if e.kind == 'skip': all_skips += 1
            if e.row == 1:
                self.assertEqual(e.kind,'skip')
                skips += 1
        self.assertGreater(skips,0)
        self.assertEqual(solver.skips,all_skips)
        self.assertGreater(solver.count,0)

    def test_empty_equals_baseline(self):
        for n in range(1,9):
            self.assertEqual([e.board for e in Solver(n).steps() if e.kind == 'solution'],
                             [e.board for e in RowSkipSolver(n,[-1]*n).steps() if e.kind == 'solution'])

    def test_full_board_no_attempts(self):
        s = RowSkipSolver(4,(1,3,0,2))
        events = list(s.steps())
        self.assertEqual(s.count,1)
        self.assertEqual(s.skips,4)
        self.assertEqual(s.attempts,0)
        self.assertEqual([e.kind for e in events],['skip']*4+['solution','done'])

    def test_conflict_vs_no_completion(self):
        for b in [(0,0,-1,-1),(0,1,-1,-1)]:
            with self.assertRaises(ValueError): RowSkipSolver(4,b)
        s = RowSkipSolver(4,(0,-1,-1,-1))
        list(s.steps())
        self.assertEqual(s.count,0)
        self.assertTrue(s.complete)

    def test_pause_step_and_cancel(self):
        s = SearchSession(8,[-1,0,-1,-1,-1,-1,-1,-1])
        s.advance()
        s.pause()
        old = s.last
        self.assertIsNone(s.advance())
        self.assertIs(s.last,old)
        s.advance(single=True)
        self.assertEqual(s.last.board[1],0)
        s.stop()
        self.assertEqual(s.state,'stopped')
        self.assertFalse(s.solver.complete)
