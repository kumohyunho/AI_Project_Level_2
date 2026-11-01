# 파일 역할: 5종 퀸 퍼즐 규칙·협동·점수을 자동 검증한다.
import random
import unittest
from nqueens.core.solver import Solver, valid_solution
from nqueens.game.model import Game, Puzzle, MODES, create_puzzle

# 클래스 역할: 5종 퀸 퍼즐 규칙·협동·점수에 대한 unittest 검사 사례를 묶는다.
class GameTests(unittest.TestCase):
    # 함수 기능: 여러 퍼즐 검사에서 공유할 N=4~10의 전체 정답 목록을 미리 계산한다.
    @classmethod
    def setUpClass(cls):
        cls.solutions = {n:tuple(e.board for e in Solver(n).steps() if e.kind == 'solution') for n in range(4,11)}

    # 함수 기능: 지정 크기·모드·시드로 재현 가능한 테스트 퍼즐을 생성한다.
    def puzzle(self,n=8,mode='challenge',seed=11):
        return create_puzzle(n,mode,self.solutions[n],random.Random(seed))

    # 함수 기능: N=4~10의 모든 퀸 퍼즐 모드가 조건을 만족하는 정답 집합을 유지하는지 검사한다.
    def test_all_modes_all_sizes_solvable(self):
        for n in range(4,11):
            for mode in MODES:
                with self.subTest(n=n,mode=mode):
                    p = self.puzzle(n,mode)
                    self.assertTrue(p.solutions)
                    expected = tuple(s for s in self.solutions[n] if all(s[r]==c for r,c in p.fixed)
                                     and all((r,c) not in p.blocked for r,c in enumerate(s)))
                    self.assertEqual(p.solutions,expected)
                    for solution in p.solutions: self.assertTrue(valid_solution(solution))

    # 함수 기능: 고정 퀸의 삭제·이동을 거부하면서 나머지 퀸을 놓아 완성할 수 있는지 검사한다.
    def test_fixed_constraints_cannot_be_modified(self):
        g = Game(self.puzzle(mode='fixed'))
        self.assertTrue(g.puzzle.fixed)
        for r,c in g.puzzle.fixed:
            with self.assertRaises(ValueError): g.click(r,c)
            with self.assertRaises(ValueError): g.click(r,(c+1)%8)
            self.assertEqual(g.board[r],c)
        target = g.puzzle.solutions[0]
        for r,c in enumerate(target):
            if g.board[r] < 0: g.click(r,c)
        self.assertEqual(g.state,'completed')

    # 함수 기능: 금지 칸 배치는 거부하지만 금지 칸이 공격 경로를 막는 벽으로 작동하지 않는지 검사한다.
    def test_blocked_has_no_wall_effect(self):
        p = Puzzle(4,'blocked',self.solutions[4],blocked=frozenset({(1,1)}))
        g = Game(p)
        with self.assertRaises(ValueError): g.click(1,1)
        g.click(0,0)
        with self.assertRaises(ValueError): g.click(2,2)
        self.assertEqual(g.board,[0,-1,-1,-1])

    # 함수 기능: 클릭 배치·이동·삭제·되돌리기 통계와 충돌 입력 거부 시 상태 보존을 검사한다.
    def test_click_move_delete_undo_and_conflict_rollback(self):
        g = Game(self.puzzle(4))
        g.click(0,1)
        before = g.board.copy()
        with self.assertRaises(ValueError): g.click(1,1)
        self.assertEqual(g.board,before)
        self.assertEqual(g.moves,1)
        g.click(0,2)
        self.assertEqual(g.corrections,1)
        g.click(0,2)
        self.assertEqual(g.board,[-1]*4)
        self.assertTrue(g.undo())
        self.assertEqual(g.board,[2,-1,-1,-1])
        self.assertEqual(g.corrections,3)

    # 함수 기능: 모든 유효한 8-Queens 정답을 완료로 인정하고 시간 감점과 최저 점수를 계산하는지 검사한다.
    def test_any_valid_solution_accepted(self):
        for solution in self.solutions[8]:
            g = Game(self.puzzle())
            for r,c in enumerate(solution): g.click(r,c)
            self.assertEqual(g.state,'completed')
            self.assertTrue(g.is_solved())
            self.assertEqual(g.score(12.39),9877)
            self.assertEqual(g.score(2000),0)

    # 함수 기능: 가중치 최대 점수와 정답 공개 결과를 검사하고 공개 상태가 점수 집계에서 제외되는지 확인한다.
    def test_weighted_optimum_and_reveal(self):
        p = Puzzle(4,'weighted',self.solutions[4],weights=((1,9,1,1),(1,1,1,9),(9,1,1,1),(1,1,9,1)))
        self.assertEqual(p.optimum,36)
        g = Game(p)
        g.reveal()
        self.assertEqual(tuple(g.board),(1,3,0,2))
        self.assertEqual(p.value(g.board),36)
        self.assertIsNone(g.score(0))
        self.assertEqual(g.state,'revealed')

    # 함수 기능: 최적 점수가 아닌 유효 배치도 완료로 인정하고 최적값을 별도로 계산하는지 검사한다.
    def test_weighted_suboptimal_is_valid_completion(self):
        p = self.puzzle(mode='weighted')
        target = min(p.solutions,key=p.value)
        g = Game(p)
        for r,c in enumerate(target): g.click(r,c)
        self.assertEqual(g.state,'completed')
        self.assertLessEqual(p.value(g.board),p.optimum)
        self.assertEqual(p.optimum,max(sum(p.weights[r][c] for r,c in enumerate(s)) for s in p.solutions))

    # 함수 기능: 협동 모드에서 완성 불가능한 수를 거부하며 보드·통계·이력을 변경하지 않는지 검사한다.
    def test_coop_dead_end_rejected_atomically(self):
        g = Game(self.puzzle(4,'coop'))
        with self.assertRaisesRegex(ValueError,'완성할 수 없는'): g.click(0,0)
        self.assertEqual(g.board,[-1]*4)
        self.assertEqual(g.moves,0)
        self.assertFalse(g.history)
        self.assertEqual(g.state,'playing')

    # 함수 기능: 사용자·AI 차례 전환과 AI 대기 중 입력 제한, 한 턴 단위 되돌리기를 검사한다.
    def test_coop_turn_and_pair_undo(self):
        g = Game(self.puzzle(8,'coop'))
        target = g.puzzle.solutions[0]
        g.click(3,target[3])
        self.assertEqual(g.state,'waiting_ai')
        with self.assertRaises(ValueError): g.click(4,target[4])
        self.assertFalse(g.undo())
        g.ai_move()
        self.assertEqual(g.board[3],target[3])
        self.assertEqual(g.owners.count('ai'),1)
        self.assertEqual(g.owners.count('user'),1)
        self.assertTrue(g.undo())
        self.assertEqual(g.board,[-1]*8)
        self.assertEqual(g.owners,['']*8)

    # 함수 기능: 홀수·짝수 크기의 협동 퍼즐이 기존 퀸을 보존하며 정상 완료되는지 검사한다.
    def test_coop_completes_odd_and_even_sizes(self):
        for n in range(4,11):
            g = Game(self.puzzle(n,'coop'))
            while g.state != 'completed':
                if g.state == 'playing':
                    s = g.compatible()[0]
                    r = next(r for r in reversed(range(n)) if g.board[r] < 0)
                    g.click(r,s[r])
                else:
                    old = g.board.copy()
                    g.ai_move()
                    self.assertTrue(all(c < 0 or g.board[r] == c for r,c in enumerate(old)))
            self.assertTrue(g.is_solved())
            self.assertEqual(g.moves,(n+1)//2)
            self.assertIsNone(g.ai_move())

    # 함수 기능: 정답 공개 또는 중단 후 추가 배치와 점수 집계가 제한되는지 검사한다.
    def test_no_play_after_reveal_or_stop(self):
        g = Game(self.puzzle())
        g.reveal()
        with self.assertRaises(ValueError): g.click(0,1)
        self.assertFalse(g.undo())
        g.state = 'stopped'
        self.assertIsNone(g.score(0))
        with self.assertRaises(ValueError): g.click(0,1)

    # 함수 기능: 지원하지 않는 퍼즐 모드·크기·정답 및 범위 밖 클릭을 거부하는지 검사한다.
    def test_input_validation(self):
        for n,mode,solutions in [(3,'challenge',()),(4,'unknown',self.solutions[4]),(4,'challenge',[(0,0,0,0)])]:
            with self.assertRaises(ValueError): create_puzzle(n,mode,solutions)
        g = Game(self.puzzle())
        for r,c in [(-1,0),(8,0),(0,8)]:
            with self.assertRaises(ValueError): g.click(r,c)
