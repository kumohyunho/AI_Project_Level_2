# 파일 역할: 추가 탐색기 정답·후보 선택·성능 비교을 자동 검증한다.
import threading
import unittest
from nqueens.core.registry import ALGORITHMS, make_solver
from nqueens.core.candidates import safe_mask
from nqueens.analysis.comparison import compare_n

NEW = ('diagonal_skip','mrv','bitmask')
ALL_MODES = tuple(k for k in ALGORITHMS if k != 'min_conflicts')
# 함수 기능: 선택한 탐색기를 끝까지 실행하여 탐색기 객체와 발견한 해 목록을 반환한다.
def solutions(mode,n,initial=None):
    s=make_solver(mode,n,initial)
    answers=[e.board for e in s.steps() if e.kind=='solution']
    return s,answers

# 클래스 역할: 추가 탐색기 정답·후보 선택·성능 비교에 대한 unittest 검사 사례를 묶는다.
class NewAlgorithmTests(unittest.TestCase):
    # 함수 기능: 대각선 생략·MRV·비트마스크의 해 집합이 기준 탐색과 같고 중복 없이 완료되는지 검사한다.
    def test_all_solution_sets(self):
        for n in range(1,10):
            _,expected=solutions('row_column_skip',n)
            for mode in NEW:
                s,actual=solutions(mode,n)
                self.assertEqual(set(actual),set(expected),(mode,n))
                self.assertEqual(len(actual),len(set(actual)))
                self.assertTrue(s.complete)

    # 함수 기능: 뒤쪽 행에 고정된 퀸도 새 탐색기들의 전체 해에 반영되는지 검사한다.
    def test_fixed_queens_in_later_rows(self):
        _,answers=solutions('standard',8)
        initial=[-1]*8
        for r in (2,6): initial[r]=answers[0][r]
        expected={a for a in answers if all(c<0 or a[r]==c for r,c in enumerate(initial))}
        for mode in NEW:
            _,actual=solutions(mode,8,initial)
            self.assertEqual(set(actual),expected)

    # 함수 기능: 새 탐색기의 시도 후보가 안전하고 MRV가 최소 후보 수의 행을 고르는지 검사한다.
    def test_safe_candidates_and_mrv_selection(self):
        for mode in NEW:
            s=make_solver(mode,8)
            for event in s.steps():
                if event.kind=='try':
                    self.assertTrue(safe_mask(event.board,event.row,8)&(1<<event.col))
                if event.kind=='select_row':
                    counts={r:safe_mask(event.board,r,8).bit_count() for r,c in enumerate(event.board) if c<0}
                    self.assertEqual(counts[event.row],min(counts.values()))

    # 함수 기능: 초기 퀸 충돌 입력과 이미 소비한 탐색기의 재실행을 거부하는지 검사한다.
    def test_invalid_and_single_use(self):
        for mode in NEW:
            with self.assertRaises(ValueError): make_solver(mode,4,[0,0,-1,-1])
            s,_=solutions(mode,4)
            with self.assertRaises(RuntimeError): list(s.steps())

# 클래스 역할: 추가 탐색기 정답·후보 선택·성능 비교에 대한 unittest 검사 사례를 묶는다.
class ComparisonTests(unittest.TestCase):
    # 함수 기능: 6종 비교의 해 수·시간 중앙값 범위와 배치·백트래킹 통계 관계를 검사한다.
    def test_counts_and_timings(self):
        rows=compare_n(ALL_MODES,5,threading.Event(),3)
        self.assertEqual(len(rows),6)
        for row in rows:
            self.assertEqual(row['count'],10)
            self.assertLessEqual(row['min_seconds'],row['seconds'])
            self.assertLessEqual(row['seconds'],row['max_seconds'])
            self.assertEqual(row['valid_placements'],row['backtracks'])
        self.assertGreater(rows[0]['attempts'],rows[3]['attempts'])

    # 함수 기능: 비교 시작 전과 진행 콜백 중의 취소 요청이 결과 반환을 중단하는지 검사한다.
    def test_cancel_before_and_during(self):
        cancel=threading.Event(); cancel.set()
        self.assertIsNone(compare_n(ALL_MODES,8,cancel))
        cancel.clear()
        self.assertIsNone(compare_n(ALL_MODES,8,cancel,progress=lambda *args:cancel.set()))

    # 함수 기능: 빈 목록·중복·미등록 알고리즘·범위 밖 N·지원하지 않는 반복 수를 거부하는지 검사한다.
    def test_invalid_arguments(self):
        for modes,n,repeats in [((),4,1),(('bad',),4,1),(('mrv','mrv'),4,1),(('mrv',),11,1),(('mrv',),4,2)]:
            with self.assertRaises(ValueError):compare_n(modes,n,threading.Event(),repeats)
