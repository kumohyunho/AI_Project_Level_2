# 파일 역할: 기본 탐색의 정답·이벤트·세션 제어을 자동 검증한다.
import itertools
import unittest
from nqueens.core.solver import Solver, valid_solution
from nqueens.core.session import SearchSession

# 클래스 역할: 기본 탐색의 정답·이벤트·세션 제어에 대한 unittest 검사 사례를 묶는다.
class SolverTests(unittest.TestCase):
    # 함수 기능: N=1~10의 알려진 해 수, 중복 없음, 정답 유효성과 배치·제거 횟수 일치를 검사한다.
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

    # 함수 기능: 별도의 순열 열거와 퀸 쌍 검사로 만든 정답 집합을 기본 탐색의 전체 해와 비교한다.
    def test_independent_oracle(self):
        # 별도 순열 열거와 퀸 쌍 검사로 정답 집합 전체 비교
        for n in range(1,9):
            expected = {p for p in itertools.permutations(range(n))
                        if all(abs(p[i]-p[j]) != j-i for i in range(n) for j in range(i+1,n))}
            self.assertEqual({s.board for s in Solver(n).steps() if s.kind == 'solution'}, expected)

    # 함수 기능: 시도·충돌·배치·제거 이벤트의 순서와 보드 변화, 마지막 완료 이벤트를 검사한다.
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

    # 함수 기능: 범위를 벗어난 N과 정수가 아닌 N을 거부하는지 검사한다.
    def test_validation(self):
        for n in (0,-1,13,1.5,'8',True):
            with self.assertRaises(ValueError): Solver(n)

    # 함수 기능: 일시정지 중 상태 보존, 한 단계 진행, 재개 후 완료와 해 목록을 검사한다.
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

    # 함수 기능: 중단 시 발견한 해를 보존하고 이후 재개나 한 단계 요청으로 다시 진행하지 않는지 검사한다.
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

    # 함수 기능: 일시정지 상태의 한 단계 실행만으로 N=1 탐색을 완료할 수 있는지 검사한다.
    def test_single_step_completion(self):
        s = SearchSession(1)
        s.pause()
        while s.state == 'paused': s.advance(single=True)
        self.assertEqual(s.state,'completed')
        self.assertEqual(s.solutions,[(0,)])

    # 함수 기능: 이미 끝난 기본 탐색기의 제너레이터를 다시 실행하면 오류가 발생하는지 검사한다.
    def test_no_reuse(self):
        s = Solver(1)
        list(s.steps())
        with self.assertRaises(RuntimeError): list(s.steps())
