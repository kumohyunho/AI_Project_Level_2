"""디스플레이가 있는 로컬 PC에서는 실제 Tk 창으로 동작 검사."""
import time
import os
import tempfile
import unittest
from unittest.mock import patch
import tkinter as tk
from nqueens.ui.app import App

class GuiTests(unittest.TestCase):
    def setUp(self):
        directory=tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        env=patch.dict(os.environ,{'NQUEENS_DATA_DIR':directory.name})
        env.start();self.addCleanup(env.stop)
        try: self.app = App()
        except tk.TclError as exc: self.skipTest(f'GUI 디스플레이 미지원: {exc}')
        self.app.withdraw()
        self.app.update()

    def tearDown(self):
        if hasattr(self,'app'):
            self.app.play.shutdown()
            if self.app.mixed_window: self.app.mixed_window.panel.shutdown()
            if self.app.comparison_window: self.app.comparison_window.shutdown()
            self.app.cancel_experiment.set()
            if self.app.session: self.app.session.stop()
            self.app.closing = True
            self.app._cancel_tick()
            self.app.destroy()

    def pump(self,predicate):
        deadline = time.perf_counter()+10
        while not predicate() and time.perf_counter()<deadline:
            self.app.update()
            time.sleep(.002)
        self.assertTrue(predicate())

    def test_controls(self):
        a = self.app
        a.n_var.set('4')
        a.start()
        a.pause_resume()
        self.assertEqual(a.session.state,'paused')
        a.single_step()
        self.assertEqual(a.session.solver.attempts,1)
        a.stop()
        self.assertEqual(a.session.state,'stopped')
        a.reset()
        self.assertIsNone(a.session)
        a.mode.set('fast')
        a.start()
        self.pump(lambda:a.session.state=='completed')
        self.assertEqual(len(a.session.solutions),2)
        a.navigate(1)
        self.assertEqual(a.solution_index,1)
        a.jump_var.set('1')
        a.jump()
        self.assertEqual(a.solution_index,0)

    def test_invalid_input(self):
        self.app.n_var.set('abc')
        with patch('nqueens.ui.app.messagebox.showerror') as error:
            self.app.start()
            error.assert_called_once()
        self.assertIsNone(self.app.session)

    def test_experiment_prediction(self):
        a = self.app
        a.bench_max.set('6')
        a.start_experiment()
        self.pump(lambda:not a.experiment_running)
        self.assertEqual([r['count'] for r in a.rows],[2,10,4])
        a.show_prediction()
        self.assertIn('[추정값]',a.prediction.get())

    def test_play_generation_coop_and_stop(self):
        a = self.app
        p = a.play
        p.mode_var.set('사용자 · AI 교대 협동')
        p.n_var.set('4')
        p.new_game()
        self.pump(lambda:not p.preparing)
        self.assertTrue(p.game.compatible())
        a.start()
        self.assertIsNone(a.session)
        p.click(0,1)
        self.pump(lambda:p.game.state != 'waiting_ai')
        self.assertEqual(sum(c>=0 for c in p.game.board),2)
        p.undo()
        self.assertEqual(p.game.board,[-1]*4)
        p.stop()
        self.assertEqual(p.game.state,'stopped')
        self.assertIsNone(p.clock_id)

    def test_cancel_preparation(self):
        p = self.app.play
        p.n_var.set('10')
        p.new_game()
        p.stop()
        self.assertFalse(p.preparing)
        self.assertIsNone(p.prepare_id)
        self.assertFalse(p.busy())

    def test_algorithms_on_search_tab(self):
        a = self.app
        a.n_var.set('4')
        a._set_initial_cell(1,0)
        for mode,count in [('standard',1),('row_skip',1),('row_column_skip',1)]:
            a.algorithm.set(mode)
            a._algorithm_changed()
            a.mode.set('fast')
            a.start()
            self.pump(lambda:a.session.state=='completed')
            self.assertEqual(len(a.session.solutions),count)
            self.assertEqual(a.board.board,(2,0,3,1))
        self.assertEqual(len(a.play.mode_input['values']),5)

    def test_invalid_n_does_not_damage_initial_board(self):
        a = self.app
        a.n_var.set('0')
        with patch('nqueens.ui.app.messagebox.showerror'):
            a.start()
        self.assertEqual(len(a.initial_board),8)
        a.reset()
        self.assertEqual(a.board.n,8)

    def test_stop_chooses_current_solution(self):
        a = self.app
        a.n_var.set('8')
        a.start()
        a._cancel_tick()
        while len(a.session.solutions)<2:
            a.session.advance()
        reference = a.session.solutions[1]
        a.board.show(8,reference)
        a.stop()
        self.assertEqual(a.board.board,reference)

    def test_six_modes_and_comparison_graph(self):
        from nqueens.core.registry import ALGORITHMS
        from nqueens.ui.comparison_window import METRICS
        a=self.app
        self.assertEqual(len(a.algorithm_buttons),7)
        a.open_comparison()
        w=a.comparison_window
        w.maximum.set('4'); w.repeats.set('1')
        w.start()
        self.assertTrue(a.comparison_busy())
        a.start()
        self.assertIsNone(a.session)
        self.pump(lambda:not w.running)
        self.assertEqual(len(w.rows),len(ALGORITHMS))
        self.assertTrue(all(r['count']==1 for r in w.rows))
        for metric in METRICS:
            for log in (False,True):
                w.metric.set(metric); w.logarithmic.set(log); w.draw()
                self.assertTrue(w.canvas.find_all())
        w.close()
        self.assertIsNone(a.comparison_window)

    def test_min_conflicts_status_and_export(self):
        a=self.app
        a.algorithm.set('min_conflicts');a._algorithm_changed()
        a.n_var.set('4');a.mode.set('fast');a.start()
        self.pump(lambda:a.session.state=='completed')
        self.assertEqual(len(a.session.solutions),1)
        self.assertIn('해 1개',a.status.get())
        with patch.object(a,'_save_csv') as save:
            a.export_solutions()
            self.assertIn('single_solution',save.call_args.args[0])
            self.assertEqual(save.call_args.args[2][0][0],'single_solution')
        a.open_comparison();w=a.comparison_window
        w.scope.set('모든 해 탐색 (6종)');w._scope_changed()
        self.assertFalse(w.selected['min_conflicts'].get())
        self.assertEqual(str(w.check_by_mode['min_conflicts']['state']),'disabled')
        w.close()

    def test_mixed_paths_score_undo_and_retry(self):
        from nqueens.game.mixed import MIXED_MODE
        from nqueens.game.chess import PIECES,attack_union
        self.app.open_mixed()
        p=self.app.mixed_window.panel
        p.mode_var.set(MIXED_MODE);p.n_var.set('8');p.new_game()
        self.assertFalse(p.preparing)
        g=p.game;original=g.current;preview=g.next_piece
        self.assertIn('현재 말:',p.piece_preview.get())
        self.assertIn('다음 말:',p.piece_preview.get())
        self.assertIn(PIECES[preview][0],p.piece_preview.get())
        p.paths_var.set(True);p.toggle_paths()
        self.assertEqual(len(p.board.find_withtag('legal')),64)
        position=sorted(g.legal_cells())[0]
        p.click(*position)
        self.assertEqual(g.points,PIECES[original][2])
        self.assertEqual(len(p.board.find_withtag('attack')),len(attack_union(g.pieces,8)))
        second=g.current
        self.assertEqual(second,preview)
        p.undo();self.assertEqual(g.points,0);self.assertEqual(g.current,original)
        p.click(*position);self.assertEqual(g.current,second)
        while g.state=='playing':p.click(*sorted(g.legal_cells())[0])
        self.assertIn('최종 점수',p.result.get())
        p.undo();self.assertEqual(g.state,'playing')
        p.stop();p.retry();self.assertEqual(p.game.current,original)
        p.paths_var.set(False);p.toggle_paths()
        self.assertFalse(p.board.find_withtag('attack'))
        p.stop()

    def test_v3_save_hint_problem_and_symmetry(self):
        from nqueens.game.mixed import MixedPuzzle
        from nqueens.core.bitmask import BitmaskSolver
        from nqueens.ui.symmetry_window import SymmetryWindow
        self.app.open_mixed()
        p=self.app.mixed_window.panel
        p._begin(MixedPuzzle(8,123))
        code=p.problem_var.get()
        p.show_hint()
        self.assertTrue(p.board.find_withtag('hint'))
        self.assertEqual(p.game.hints_used,1)
        p.click(*sorted(p.game.legal_cells())[0]);p.save_mixed()
        before=dict(p.game.pieces);preview=p.game.next_piece
        p.stop();p.load_mixed()
        self.assertEqual(p.game.pieces,before);self.assertEqual(p.game.next_piece,preview)
        self.assertEqual(p.problem_var.get(),code)
        p.stop()
        answers=[e.board for e in BitmaskSolver(8).steps() if e.kind=='solution']
        w=SymmetryWindow(self.app,answers,True,[-1]*8)
        self.pump(lambda:len(w.keys)==12)
        self.assertEqual(len(w.table.get_children()),12)
        w.close()

    def test_mixed_window_separation_lifecycle_and_guard(self):
        a=self.app
        self.assertFalse(hasattr(a.play, 'save_button'))
        self.assertFalse(hasattr(a.play, 'hint_button'))
        self.assertNotIn('혼합', ' '.join(a.play.mode_input['values']))
        a.mixed_button.invoke()
        w=a.mixed_window
        a.open_mixed()
        self.assertIs(a.mixed_window,w)
        p=w.panel
        p.new_game()
        self.assertTrue(a.play_busy())
        self.assertTrue(a.play.other_work())
        self.assertFalse(p.other_work())
        self.assertIsNone(a.play.game)
        p.stop()
        w.close()
        self.assertIsNone(a.mixed_window)
        self.assertIsNone(p.clock_id)
        a.open_mixed()
        self.assertIsNone(a.mixed_window.panel.game)
        a.mixed_window.close()
