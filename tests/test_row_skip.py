# 파일 역할: 행 생략 탐색과 유사 정답 선택을 자동 검증한다.
import unittest
from nqueens.core.solver import Solver
from nqueens.core.row_skip import RowSkipSolver
from nqueens.core.session import SearchSession
from nqueens.core.selection import closest_solution, matching_queens
from nqueens.game.model import Game, Puzzle

# 클래스 역할: 행 생략 탐색과 유사 정답 선택에 대한 unittest 검사 사례를 묶는다.
class SelectionTests(unittest.TestCase):
    # 함수 기능: 유사 정답 선택과 게임 정답 공개가 이미 완성된 정답을 그대로 유지하는지 검사한다.
    def test_completed_answer_kept(self):
        solutions = tuple(e.board for e in Solver(8).steps() if e.kind == 'solution')
        for solution in solutions:
            self.assertEqual(closest_solution(solutions,solution),solution)
            game = Game(Puzzle(8,'challenge',solutions))
            game.board = list(solution)
            game.reveal()
            self.assertEqual(tuple(game.board),solution)
            self.assertEqual(game.reveal_matches,8)

    # 함수 기능: 부분 배치와 충돌 배치에서도 기존 퀸의 위치 일치 수가 최대인 해를 선택하는지 검사한다.
    def test_partial_matches_maximized(self):
        solutions = tuple(e.board for e in Solver(8).steps() if e.kind == 'solution')
        for reference in [(-1,0,-1,-1,-1,-1,-1,-1), (0,0,0,0,0,0,0,0), (7,-1,2,-1,3,-1,4,-1)]:
            chosen = closest_solution(solutions,reference)
            self.assertEqual(matching_queens(chosen,reference),max(sum(c>=0 and c==s[r] for r,c in enumerate(reference)) for s in solutions))
        self.assertEqual(closest_solution(solutions,[-1]*8),solutions[0])

    # 함수 기능: 가중치 점수보다 기존 퀸 위치의 유사도를 우선하여 정답을 선택하는지 검사한다.
    def test_similarity_before_weight(self):
        sols = ((1,3,0,2),(2,0,3,1))
        puzzle = Puzzle(4,'weighted',sols,weights=((1,9,1,1),(1,1,1,9),(9,1,1,1),(1,1,9,1)))
        game = Game(puzzle)
        game.board = [2,-1,-1,-1]
        game.reveal()
        self.assertEqual(tuple(game.board),sols[1])
        self.assertEqual(game.reveal_matches,1)

# 클래스 역할: 행 생략 탐색과 유사 정답 선택에 대한 unittest 검사 사례를 묶는다.
class RowSkipTests(unittest.TestCase):
    # 함수 기능: 행 생략의 조건부 해가 기본 탐색 해에서 초기 퀸 조건으로 거른 집합과 일치하는지 검사한다.
    def test_matches_filtered_standard_solver(self):
        for n in range(4,9):
            solutions = [e.board for e in Solver(n).steps() if e.kind == 'solution']
            for seed in solutions[::max(1,len(solutions)//5)]:
                initial = tuple(c if r%2 else -1 for r,c in enumerate(seed))
                expected = {s for s in solutions if all(c < 0 or s[r]==c for r,c in enumerate(initial))}
                actual = {e.board for e in RowSkipSolver(n,initial).steps() if e.kind == 'solution'}
                self.assertEqual(actual,expected)

    # 함수 기능: 고정한 2행 1열의 퀸을 모든 이벤트에서 유지하고 해당 행을 생략하는지 검사한다.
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

    # 함수 기능: 빈 보드의 행 생략 정답 순서와 개수가 기본 탐색과 같은지 검사한다.
    def test_empty_equals_baseline(self):
        for n in range(1,9):
            self.assertEqual([e.board for e in Solver(n).steps() if e.kind == 'solution'],
                             [e.board for e in RowSkipSolver(n,[-1]*n).steps() if e.kind == 'solution'])

    # 함수 기능: 이미 완성된 초기 보드는 후보 시도 없이 행 생략 후 정답·완료 이벤트를 내보내는지 검사한다.
    def test_full_board_no_attempts(self):
        s = RowSkipSolver(4,(1,3,0,2))
        events = list(s.steps())
        self.assertEqual(s.count,1)
        self.assertEqual(s.skips,4)
        self.assertEqual(s.attempts,0)
        self.assertEqual([e.kind for e in events],['skip']*4+['solution','done'])

    # 함수 기능: 초기 충돌 오류와 충돌은 없지만 완성할 해가 없는 결과를 구분하는지 검사한다.
    def test_conflict_vs_no_completion(self):
        for b in [(0,0,-1,-1),(0,1,-1,-1)]:
            with self.assertRaises(ValueError): RowSkipSolver(4,b)
        s = RowSkipSolver(4,(0,-1,-1,-1))
        list(s.steps())
        self.assertEqual(s.count,0)
        self.assertTrue(s.complete)

    # 함수 기능: 고정 퀸 세션의 일시정지·한 단계·중단에서 상태와 고정 배치가 유지되는지 검사한다.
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
