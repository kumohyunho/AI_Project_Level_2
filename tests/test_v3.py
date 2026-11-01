# 파일 역할: 비트마스크 대칭 분류·혼합 저장·힌트을 자동 검증한다.
import copy
import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
from nqueens.core.bitmask import BitmaskSolver
from nqueens.core.solver import valid_solution
from nqueens.core.symmetry import transforms,group_solutions
from nqueens.game.mixed import MixedGame,MixedPuzzle,legal_cells_for
from nqueens.game.storage import MixedStore,problem_code,parse_problem,snapshot,restore
from nqueens.game.hints import recommend_move
from nqueens.analysis.comparison import compare_n

# 클래스 역할: 비트마스크 대칭 분류·혼합 저장·힌트에 대한 unittest 검사 사례를 묶는다.
class BitmaskSymmetryTests(unittest.TestCase):
    # 함수 기능: 8-Queens 92개 해가 12개 대칭 그룹으로 빠짐없이 분류되고 변환 해도 유효한지 검사한다.
    def test_eight_queens_groups_cover_exactly_92(self):
        answers=[e.board for e in BitmaskSolver(8).steps() if e.kind=='solution']
        groups=group_solutions(answers)
        self.assertEqual(len(groups),12)
        self.assertEqual(sum(map(len,groups.values())),92)
        self.assertEqual(sorted(map(len,groups.values())),[4]+[8]*11)
        for key,members in groups.items():
            self.assertEqual(set(members),set(transforms(key)))
            self.assertTrue(all(valid_solution(b) for b in transforms(key)))

    # 함수 기능: 고정 퀸 조건의 대칭 분류에 실제 발견 해만 포함되어 고정 위치가 보존되는지 검사한다.
    def test_fixed_groups_only_contain_actual_answers(self):
        initial=[-1]*8;initial[5]=3
        s=BitmaskSolver(8,initial)
        answers=[e.board for e in s.steps() if e.kind=='solution']
        flattened=[a for members in group_solutions(answers).values() for a in members]
        self.assertEqual(set(flattened),set(answers))
        self.assertTrue(all(a[5]==3 for a in flattened))

    # 함수 기능: 완전탐색과 최소 충돌에서 해당하는 통계만 채우고 의미가 다른 지표는 None으로 구분하는지 검사한다.
    def test_counter_semantics(self):
        rows=compare_n(['bitmask','min_conflicts'],8,threading.Event(),1,scope='first')
        backtrack,local=rows
        self.assertGreater(backtrack['valid_placements'],0)
        self.assertIsNone(backtrack['moves'])
        self.assertIsNone(backtrack['initial_assignments'])
        self.assertIsNone(local['valid_placements'])
        self.assertIsNone(local['backtracks'])
        self.assertGreaterEqual(local['initial_assignments'],8)
        self.assertEqual(local['count'],1)

# 클래스 역할: 비트마스크 대칭 분류·혼합 저장·힌트에 대한 unittest 검사 사례를 묶는다.
class MixedPersistenceTests(unittest.TestCase):
    # 함수 기능: 임시 저장소와 시드 123의 혼합 게임을 준비한다.
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory();self.addCleanup(self.directory.cleanup)
        self.store=MixedStore(self.directory.name)
        self.game=MixedGame(MixedPuzzle(8,123))

    # 함수 기능: 지정 횟수만큼 첫 합법 칸에 말을 놓아 저장·복원 검사용 진행 상태를 만든다.
    def play(self,count=3):
        for _ in range(count):
            if self.game.state!='playing':break
            self.game.click(*sorted(self.game.legal_cells())[0])

    # 함수 기능: 문제 번호의 왕복 변환과 잘못된 버전·크기·시드·형식 거부를 검사한다.
    def test_problem_code_and_invalid_codes(self):
        self.assertEqual(parse_problem(problem_code(self.game.puzzle)),self.game.puzzle)
        for code in ('M1-2-123','M2-8-123','M1-8-FFFFFFFFFFFFFFFF','../file','M1-8-no'):
            with self.assertRaises(ValueError):parse_problem(code)

    # 함수 기능: 저장 복원 후 스냅샷·경과 시간·난수 상태·되돌리기와 이후 말 순서가 유지되는지 검사한다.
    def test_save_restart_preserves_preview_history_and_next_draw(self):
        self.play();self.game.hints_used=2
        self.game.undo();self.game.click(*sorted(self.game.legal_cells())[0])
        self.store.save(self.game,45.5)
        loaded,elapsed=MixedStore(self.directory.name).load()
        self.assertEqual(elapsed,45.5)
        self.assertEqual(snapshot(loaded,elapsed),snapshot(self.game,45.5))
        self.assertEqual(loaded.rng.getstate(),self.game.rng.getstate())
        self.assertTrue(loaded.undo());self.assertTrue(self.game.undo())
        pos=sorted(self.game.legal_cells())[0]
        loaded.click(*pos);self.game.click(*pos)
        self.assertEqual(loaded.current,self.game.current)
        self.assertEqual(loaded.next_piece,self.game.next_piece)
        self.assertEqual(loaded.points,self.game.points)

    # 함수 기능: 잘못된 JSON 내용과 상태를 거부하며 기존 게임 스냅샷을 변경하지 않는지 검사한다.
    def test_invalid_file_does_not_mutate_game(self):
        self.play();data=snapshot(self.game,1)
        original=copy.deepcopy(data)
        for key,value in [('current','bad'),('elapsed',float('nan')),('moves',-1),('placements',[[99,99,'pawn']]),('version',99)]:
            malformed=copy.deepcopy(data);malformed[key]=value
            with self.assertRaises(ValueError):restore(malformed)
        self.assertEqual(snapshot(self.game,1),original)
        self.store.save_path.write_text('{ broken',encoding='utf-8')
        with self.assertRaises(ValueError):self.store.load()

    # 함수 기능: 파일 교체 실패 시 기존 저장 내용을 보존하고 임시 파일을 정리하는지 검사한다.
    def test_atomic_failure_preserves_old_save(self):
        self.store.save(self.game,1);before=self.store.save_path.read_bytes()
        self.play()
        with patch('nqueens.game.storage.os.replace',side_effect=OSError('disk error')):
            with self.assertRaises(OSError):self.store.save(self.game,2)
        self.assertEqual(self.store.save_path.read_bytes(),before)
        self.assertFalse(list(Path(self.directory.name).glob('*.tmp')))

    # 함수 기능: 최고 기록을 같은 문제와 힌트 사용 조건별로 분리하고 낮은 점수로 덮지 않는지 검사한다.
    def test_records_same_problem_and_assistance_separated(self):
        self.play(1);score=self.game.points
        self.assertEqual(self.store.record(self.game)['solo'],score)
        self.game.undo();self.assertEqual(self.store.record(self.game)['solo'],score)
        self.assertEqual(self.store.best(MixedPuzzle(8,124)),{'solo':0,'hint':0})
        self.game.hints_used=1;self.play(1)
        self.assertEqual(self.store.record(self.game),{'solo':score,'hint':score})
        self.assertEqual(MixedStore(self.directory.name).best(self.game.puzzle),{'solo':score,'hint':score})

    # 함수 기능: 중단 저장은 플레이로 이어지고 완료 저장은 완료 상태로 복원되는지 검사한다.
    def test_stopped_load_resumes_and_completed_stays_finished(self):
        self.play(1);self.game.state='stopped';self.store.save(self.game,10)
        loaded,_=self.store.load();self.assertEqual(loaded.state,'playing')
        while loaded.state=='playing':loaded.click(*sorted(loaded.legal_cells())[0])
        self.store.save(loaded,20);done,_=self.store.load()
        self.assertEqual(done.state,'completed');self.assertTrue(done.undo())

    # 함수 기능: 추천 칸이 합법적이고 다음 말 후보 수가 최대이며 게임·난수 상태를 변경하지 않는지 검사한다.
    def test_hint_is_legal_and_does_not_mutate_or_draw(self):
        self.play(2)
        before=snapshot(self.game,0);rng=self.game.rng.getstate()
        hint=recommend_move(self.game)
        self.assertIn(hint['position'],self.game.legal_cells())
        for pos in self.game.legal_cells():
            trial={**self.game.pieces,pos:self.game.current}
            self.assertLessEqual(len(legal_cells_for(trial,8,self.game.next_piece)),hint['next_candidates'])
        self.assertEqual(snapshot(self.game,0),before);self.assertEqual(self.game.rng.getstate(),rng)
