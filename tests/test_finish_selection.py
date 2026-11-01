# 파일 역할: 탐색 종료 시 유사 정답 선택을 자동 검증한다.
"""디스플레이 없이 실제 App._finish의 결과 선택 동작을 검사한다."""
import unittest
from types import SimpleNamespace
from time import perf_counter
from nqueens.ui.app import App
from nqueens.core.registry import make_solver
from nqueens.core.selection import matching_queens


# 클래스 역할: 화면 변수의 set/get을 대신하여 화면 없이 종료 처리 결과를 확인하는 테스트 객체이다.
class Value:
    # 함수 기능: 테스트용 화면 변수에 값을 저장한다.
    def set(self, value):
        self.value = value

    # 함수 기능: 테스트용 화면 변수에 저장된 값을 반환한다.
    def get(self):
        return self.value


# 클래스 역할: 탐색 종료 시 유사 정답 선택에 대한 unittest 검사 사례를 묶는다.
class FinishSelectionTests(unittest.TestCase):
    # 함수 기능: 최소한의 가짜 화면 객체로 App._finish를 실행하고 결과 객체를 반환한다.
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

    # 함수 기능: 6종 완전탐색의 종료 처리에서 현재 정답과 초기 고정 퀸이 유지되는지 검사한다.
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

    # 함수 기능: 부분 보드와 위치 일치 수가 최대인 발견 해를 종료 화면에 선택하는지 검사한다.
    def test_partial_current_board_selects_maximum_matching_found_answer(self):
        initial = [0]+[-1]*7
        answers = [e.board for e in make_solver('bitmask',8,initial).steps() if e.kind=='solution']
        current = list(answers[-1]);current[3:]=[-1]*5
        result = self.finish(initial,answers,current)
        self.assertEqual(matching_queens(result.board.board,current),
                         max(matching_queens(s,current) for s in answers))
        self.assertEqual(result.board.board[0],0)

    # 함수 기능: 아직 발견하지 않은 해를 제외하고 발견 목록 안에서만 유사 정답을 선택하는지 검사한다.
    def test_only_discovered_solutions_are_candidates(self):
        initial = [0]+[-1]*7
        answers = [e.board for e in make_solver('bitmask',8,initial).steps() if e.kind=='solution']
        found = answers[:2]
        result = self.finish(initial,found,answers[-1])
        self.assertIn(result.board.board,found)
        self.assertEqual(matching_queens(result.board.board,answers[-1]),
                         max(matching_queens(s,answers[-1]) for s in found))

    # 함수 기능: 종료 화면이 비어 있으면 마지막 비어 있지 않은 보드를 유사도 기준으로 사용하는지 검사한다.
    def test_empty_current_board_uses_last_nonempty_board(self):
        answers = [(1,3,0,2),(2,0,3,1)]
        result = self.finish([-1]*4,answers,[-1]*4,fallback=answers[-1])
        self.assertEqual(result.board.board,answers[-1])

    # 함수 기능: 유사도가 같은 정답에서는 먼저 발견한 해를 유지하는지 검사한다.
    def test_tie_keeps_discovery_order(self):
        answers = [(1,3,0,2),(2,0,3,1)]
        result = self.finish([-1]*4,answers,[-1]*4)
        self.assertEqual(result.board.board,answers[0])

    # 함수 기능: 해가 없는 완료 상태에서 초기 배치와 해 없음 안내를 표시하는지 검사한다.
    def test_no_solution_restores_initial_board_after_completion(self):
        initial = [0,-1,-1,-1]
        result = self.finish(initial,[],[0,2,-1,-1],state='completed')
        self.assertEqual(result.board.board,tuple(initial))
        self.assertIn('해가 없습니다',result.status.get())
