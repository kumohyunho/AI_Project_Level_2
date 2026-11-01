# 파일 역할: 행열 생략 탐색의 정답·생략량·상태 제어을 자동 검증한다.
import unittest
from nqueens.core.algorithm_modes import algorithm_session
from nqueens.core.row_column_skip import RowColumnSkipSolver
from nqueens.core.row_skip import RowSkipSolver
from nqueens.core.solver import valid_solution

# 클래스 역할: 행열 생략 탐색의 정답·생략량·상태 제어에 대한 unittest 검사 사례를 묶는다.
class RowColumnSkipTests(unittest.TestCase):
    # 함수 기능: N=1~10에서 행 생략과 행열 생략의 해가 같고 후보 감소량이 열 생략 통계와 일치하는지 검사한다.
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

    # 함수 기능: 고정 퀸을 보존하면서 사용 중인 열은 시도하지 않고 제외 통계가 일치하는지 검사한다.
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

    # 함수 기능: 고정 퀸·해 없음·완성 배치 조건에서 행 생략과 행열 생략 결과가 일치하는지 검사한다.
    def test_fixed_solutions(self):
        for initial,count in [([-1,0,-1,-1],1),([0,-1,-1,-1],0),([1,3,0,2],1)]:
            a=RowSkipSolver(4,initial)
            b=RowColumnSkipSolver(4,initial)
            aa=[e.board for e in a.steps() if e.kind=='solution']
            bb=[e.board for e in b.steps() if e.kind=='solution']
            self.assertEqual(aa,bb)
            self.assertEqual(len(bb),count)

    # 함수 기능: 행열 생략의 초기 충돌과 탐색기 재사용을 거부하는지 검사한다.
    def test_initial_conflicts_and_reuse_rejected(self):
        with self.assertRaises(ValueError): RowColumnSkipSolver(4,[0,0,-1,-1])
        s=RowColumnSkipSolver(1,[-1])
        list(s.steps())
        with self.assertRaises(RuntimeError): list(s.steps())

    # 함수 기능: 팩터리가 행열 생략 탐색기를 만들고 일시정지·단계 진행·재개·부분 해 중단을 처리하는지 검사한다.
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
