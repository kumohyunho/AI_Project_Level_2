# 파일 역할: 충돌 이유 표시·난수 재현을 자동 검증한다.
import unittest
from nqueens.ui.learning import conflicts
from nqueens.core.min_conflicts import MinConflictsSolver
# 클래스 역할: 충돌 이유 표시·난수 재현에 대한 unittest 검사 사례를 묶는다.
class LearningTests(unittest.TestCase):
    # 함수 기능: 행·열·대각선의 충돌 이유를 구분하고 같은 퀸 자신은 제외하는지 검사한다.
    def test_reasons(self):
        self.assertEqual(conflicts((0,-1,3,-1),1,1),[(0,0,'대각선')])
        self.assertEqual(conflicts((0,-1),0,1),[(0,0,'행')])
        self.assertEqual(conflicts((0,-1),1,0),[(0,0,'열')])
        self.assertEqual(conflicts((0,-1),0,0),[])
    # 함수 기능: 동일 난수 시드의 최소 충돌 탐색이 같은 이벤트 순서를 재현하는지 검사한다.
    def test_seed_repeat(self):
        a=MinConflictsSolver(8,seed=7); b=MinConflictsSolver(8,seed=7)
        self.assertEqual(list(a.steps()),list(b.steps()))
