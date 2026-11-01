# 파일 역할: 이벤트별 충돌선 계산을 자동 검증한다.
import unittest
from nqueens.core.solver import Step
from nqueens.ui.conflict_display import conflict_segments
# 클래스 역할: 이벤트별 충돌선 계산에 대한 unittest 검사 사례를 묶는다.
class ConflictDisplayTests(unittest.TestCase):
    # 함수 기능: 열·대각선·마스크 이벤트의 충돌선 좌표가 제외 후보와 일치하는지 검사한다.
    def test_skipped_candidates(self):
        board=(0,-1,-1,-1)
        self.assertEqual(conflict_segments(Step('skip_columns',board,1,-1)),[(1,0,0,0)])
        self.assertEqual(conflict_segments(Step('skip_diagonals',board,1,-1)),[(1,1,0,0)])
        self.assertEqual(set(conflict_segments(Step('mask',board,1,-1))),{(1,0,0,0),(1,1,0,0)})
    # 함수 기능: 행 생략의 충돌선과 안전 후보·완료 이벤트의 빈 충돌선 목록을 검사한다.
    def test_row_skip_and_safe(self):
        board=(0,-1,-1,-1)
        self.assertEqual(len(conflict_segments(Step('skip',board,0,0))),3)
        self.assertEqual(conflict_segments(Step('try',board,1,2)),[])
        self.assertEqual(conflict_segments(Step('done',board)),[])
