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

class BitmaskSymmetryTests(unittest.TestCase):
    def test_eight_queens_groups_cover_exactly_92(self):
        answers=[e.board for e in BitmaskSolver(8).steps() if e.kind=='solution']
        groups=group_solutions(answers)
        self.assertEqual(len(groups),12)
        self.assertEqual(sum(map(len,groups.values())),92)
        self.assertEqual(sorted(map(len,groups.values())),[4]+[8]*11)
        for key,members in groups.items():
            self.assertEqual(set(members),set(transforms(key)))
            self.assertTrue(all(valid_solution(b) for b in transforms(key)))

    def test_fixed_groups_only_contain_actual_answers(self):
        initial=[-1]*8;initial[5]=3
        s=BitmaskSolver(8,initial)
        answers=[e.board for e in s.steps() if e.kind=='solution']
        flattened=[a for members in group_solutions(answers).values() for a in members]
        self.assertEqual(set(flattened),set(answers))
        self.assertTrue(all(a[5]==3 for a in flattened))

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

class MixedPersistenceTests(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory();self.addCleanup(self.directory.cleanup)
        self.store=MixedStore(self.directory.name)
        self.game=MixedGame(MixedPuzzle(8,123))

    def play(self,count=3):
        for _ in range(count):
            if self.game.state!='playing':break
            self.game.click(*sorted(self.game.legal_cells())[0])

    def test_problem_code_and_invalid_codes(self):
        self.assertEqual(parse_problem(problem_code(self.game.puzzle)),self.game.puzzle)
        for code in ('M1-2-123','M2-8-123','M1-8-FFFFFFFFFFFFFFFF','../file','M1-8-no'):
            with self.assertRaises(ValueError):parse_problem(code)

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

    def test_invalid_file_does_not_mutate_game(self):
        self.play();data=snapshot(self.game,1)
        original=copy.deepcopy(data)
        for key,value in [('current','bad'),('elapsed',float('nan')),('moves',-1),('placements',[[99,99,'pawn']]),('version',99)]:
            malformed=copy.deepcopy(data);malformed[key]=value
            with self.assertRaises(ValueError):restore(malformed)
        self.assertEqual(snapshot(self.game,1),original)
        self.store.save_path.write_text('{ broken',encoding='utf-8')
        with self.assertRaises(ValueError):self.store.load()

    def test_atomic_failure_preserves_old_save(self):
        self.store.save(self.game,1);before=self.store.save_path.read_bytes()
        self.play()
        with patch('nqueens.game.storage.os.replace',side_effect=OSError('disk error')):
            with self.assertRaises(OSError):self.store.save(self.game,2)
        self.assertEqual(self.store.save_path.read_bytes(),before)
        self.assertFalse(list(Path(self.directory.name).glob('*.tmp')))

    def test_records_same_problem_and_assistance_separated(self):
        self.play(1);score=self.game.points
        self.assertEqual(self.store.record(self.game)['solo'],score)
        self.game.undo();self.assertEqual(self.store.record(self.game)['solo'],score)
        self.assertEqual(self.store.best(MixedPuzzle(8,124)),{'solo':0,'hint':0})
        self.game.hints_used=1;self.play(1)
        self.assertEqual(self.store.record(self.game),{'solo':score,'hint':score})
        self.assertEqual(MixedStore(self.directory.name).best(self.game.puzzle),{'solo':score,'hint':score})

    def test_stopped_load_resumes_and_completed_stays_finished(self):
        self.play(1);self.game.state='stopped';self.store.save(self.game,10)
        loaded,_=self.store.load();self.assertEqual(loaded.state,'playing')
        while loaded.state=='playing':loaded.click(*sorted(loaded.legal_cells())[0])
        self.store.save(loaded,20);done,_=self.store.load()
        self.assertEqual(done.state,'completed');self.assertTrue(done.undo())

    def test_hint_is_legal_and_does_not_mutate_or_draw(self):
        self.play(2)
        before=snapshot(self.game,0);rng=self.game.rng.getstate()
        hint=recommend_move(self.game)
        self.assertIn(hint['position'],self.game.legal_cells())
        for pos in self.game.legal_cells():
            trial={**self.game.pieces,pos:self.game.current}
            self.assertLessEqual(len(legal_cells_for(trial,8,self.game.next_piece)),hint['next_candidates'])
        self.assertEqual(snapshot(self.game,0),before);self.assertEqual(self.game.rng.getstate(),rng)
