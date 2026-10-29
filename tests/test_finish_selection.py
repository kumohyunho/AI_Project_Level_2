"""디스플레이 없이 실제 App._finish의 결과 선택 동작을 검사한다."""
import unittest
from types import SimpleNamespace
from time import perf_counter
from nqueens.ui.app import App
from nqueens.core.registry import make_solver
from nqueens.core.selection import matching_queens


class Value:
    def set(self, value):
        self.value = value

    def get(self):
        return self.value


class FinishSelectionTests(unittest.TestCase):
    def finish(self, initial, solutions, current, state='stopped', fallback=None):
        board = SimpleNamespace(board=tuple(current))
        board.show = lambda n, value: setattr(board, 'board', tuple(value))
        app = SimpleNamespace(
            started_at=perf_counter(),
            session=SimpleNamespace(state=state, solver=SimpleNamespace(n=len(initial)), solutions=solutions),
            initial_board=list(initial), board=board, status=Value(),
            last_nonempty_board=fallback, _sync=lambda: None)
        app.show_solution = lambda: setattr(board, 'board', solutions[app.solution_index])
        App._finish(app)
        return app

    def test_fixed_queen_keeps_exact_current_solution_for_all_six_algorithms(self):
        initial = [0]+[-1]*7
        for mode in ('standard','row_skip','row_column_skip','diagonal_skip','mrv','bitmask'):
            with self.subTest(mode=mode):
                answers = [e.board for e in make_solver(mode,8,initial).steps() if e.kind=='solution']
                self.assertEqual(len(answers),4)
                for state in ('stopped','completed'):
                    result = self.finish(initial,answers,answers[-1],state)
                    self.assertEqual(result.board.board,answers[-1])
                    self.assertEqual(result.initial_board,initial)

    def test_partial_current_board_selects_maximum_matching_found_answer(self):
        initial = [0]+[-1]*7
        answers = [e.board for e in make_solver('bitmask',8,initial).steps() if e.kind=='solution']
        current = list(answers[-1]);current[3:]=[-1]*5
        result = self.finish(initial,answers,current)
        self.assertEqual(matching_queens(result.board.board,current),
                         max(matching_queens(s,current) for s in answers))
        self.assertEqual(result.board.board[0],0)

    def test_only_discovered_solutions_are_candidates(self):
        initial = [0]+[-1]*7
        answers = [e.board for e in make_solver('bitmask',8,initial).steps() if e.kind=='solution']
        found = answers[:2]
        result = self.finish(initial,found,answers[-1])
        self.assertIn(result.board.board,found)
        self.assertEqual(matching_queens(result.board.board,answers[-1]),
                         max(matching_queens(s,answers[-1]) for s in found))

    def test_empty_current_board_uses_last_nonempty_board(self):
        answers = [(1,3,0,2),(2,0,3,1)]
        result = self.finish([-1]*4,answers,[-1]*4,fallback=answers[-1])
        self.assertEqual(result.board.board,answers[-1])

    def test_tie_keeps_discovery_order(self):
        answers = [(1,3,0,2),(2,0,3,1)]
        result = self.finish([-1]*4,answers,[-1]*4)
        self.assertEqual(result.board.board,answers[0])

    def test_no_solution_restores_initial_board_after_completion(self):
        initial = [0,-1,-1,-1]
        result = self.finish(initial,[],[0,2,-1,-1],state='completed')
        self.assertEqual(result.board.board,tuple(initial))
        self.assertIn('해가 없습니다',result.status.get())
