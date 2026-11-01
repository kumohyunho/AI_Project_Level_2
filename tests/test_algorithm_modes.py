# 파일 역할: 알고리즘별 이벤트·탐색량·초기 조건 일치을 자동 검증한다.
import unittest
from nqueens.core.algorithm_modes import algorithm_session

# 클래스 역할: 알고리즘별 이벤트·탐색량·초기 조건 일치에 대한 unittest 검사 사례를 묶는다.
class AlgorithmModeTests(unittest.TestCase):
    # 함수 기능: 선택 알고리즘을 완료까지 실행하여 세션과 수집한 이벤트 목록을 반환한다.
    def run_mode(self,mode,n,initial):
        session = algorithm_session(mode,n,initial)
        events = []
        while session.state == 'running': events.append(session.advance())
        return session,events

    # 함수 기능: 기본 탐색과 행 생략이 같은 해를 반환하고 후보 확인·생략 횟수가 대응하는지 검사한다.
    def test_same_answers_different_work_on_empty_board(self):
        for n in range(4,9):
            normal,ne = self.run_mode('standard',n,[-1]*n)
            skip,se = self.run_mode('row_skip',n,[-1]*n)
            self.assertEqual(normal.solutions,skip.solutions)
            self.assertGreater(normal.solver.attempts,skip.solver.attempts)
            self.assertGreater(normal.solver.occupied_checks,0)
            self.assertEqual(normal.solver.attempts-skip.solver.attempts,skip.solver.skipped_cells)
            self.assertTrue(any(e.kind=='occupied' for e in ne))
            self.assertTrue(any(e.kind=='skip' for e in se))

    # 함수 기능: 배치 후 기본 탐색은 다음 칸을 검사하고 행 생략은 다음 행으로 넘어가는지 검사한다.
    def test_after_placement_next_cell_vs_row_jump(self):
        for mode in ('standard','row_skip'):
            session = algorithm_session(mode,4,[-1]*4)
            while session.advance().kind != 'place': pass
            following = session.advance()
            if mode == 'standard':
                self.assertEqual((following.kind,following.row,following.col),('try',0,1))
                self.assertEqual(session.advance().kind,'occupied')
            else:
                self.assertEqual(following.kind,'skip')
                following = session.advance()
                self.assertEqual((following.kind,following.row),('try',1))

    # 함수 기능: 같은 고정 퀸 조건에서 두 탐색기의 해 목록과 개수가 일치하는지 검사한다.
    def test_fixed_input_same_problem(self):
        for initial,count in [([-1,0,-1,-1],1),([0,-1,-1,-1],0)]:
            normal,_ = self.run_mode('standard',4,initial)
            skip,_ = self.run_mode('row_skip',4,initial)
            self.assertEqual(normal.solutions,skip.solutions)
            self.assertEqual(len(normal.solutions),count)

    # 함수 기능: 등록되지 않은 알고리즘 키가 거부되는지 검사한다.
    def test_unknown_mode_rejected(self):
        with self.assertRaises(ValueError): algorithm_session('unknown',4,[-1]*4)
