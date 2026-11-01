# 파일 역할: 실제 Tk 창의 입력·탐색·플레이·저장·화면 구성을 자동 검증한다.
"""디스플레이가 있는 로컬 PC에서는 실제 Tk 창으로 동작 검사."""
import time
import os
import tempfile
import unittest
from unittest.mock import patch
import tkinter as tk
from nqueens.ui.app import App

# 클래스 역할: 실제 Tk 창의 입력·탐색·플레이·저장·화면 구성에 대한 unittest 검사 사례를 묶는다.
class GuiTests(unittest.TestCase):
    # 함수 기능: 임시 저장 경로와 실제 Tk 앱을 준비한다. 디스플레이가 없으면 해당 GUI 테스트를 건너뛴다.
    def setUp(self):
        directory=tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        env=patch.dict(os.environ,{'NQUEENS_DATA_DIR':directory.name})
        env.start();self.addCleanup(env.stop)
        try: self.app = App()
        except tk.TclError as exc:
            if 'no display name' in str(exc) or "couldn't connect to display" in str(exc):
                self.skipTest(f'GUI 디스플레이 미지원: {exc}')
            raise
        self.app.withdraw()
        self.app.update()

    # 함수 기능: 생성한 앱의 예약·세션·실험을 중단하고 Tk 창을 정리한다.
    def tearDown(self):
        if hasattr(self,'app'):
            self.app.play.shutdown()
            self.app.mixed.shutdown()
            if self.app.comparison_window: self.app.comparison_window.shutdown()
            self.app.cancel_experiment.set()
            if self.app.session: self.app.session.stop()
            self.app.closing = True
            self.app._cancel_tick()
            self.app.destroy()

    # 함수 기능: 최대 10초 동안 Tk 이벤트를 처리하며 지정 조건이 충족되는지 확인한다.
    def pump(self,predicate):
        deadline = time.perf_counter()+10
        while not predicate() and time.perf_counter()<deadline:
            self.app.update()
            time.sleep(.002)
        self.assertTrue(predicate())

    # 함수 기능: 실제 Tk 창에서 시작·일시정지·한 단계·중단·초기화·해 이동을 검사한다.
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

    # 함수 기능: 잘못된 N 입력에 오류를 알리고 탐색 세션을 만들지 않는지 검사한다.
    def test_invalid_input(self):
        self.app.n_var.set('abc')
        with patch('nqueens.ui.app.messagebox.showerror') as error:
            self.app.start()
            error.assert_called_once()
        self.assertIsNone(self.app.session)

    # 함수 기능: 실제 화면에서 N=4~6 측정값과 예측 결과 표시를 검사한다.
    def test_experiment_prediction(self):
        a = self.app
        a.bench_max.set('6')
        a.start_experiment()
        self.pump(lambda:not a.experiment_running)
        self.assertEqual([r['count'] for r in a.rows],[2,10,4])
        a.show_prediction()
        self.assertIn('[추정값]',a.prediction.get())

    # 함수 기능: 협동 문제 준비·AI 턴·되돌리기·중단과 다른 탐색의 동시 실행 제한을 검사한다.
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

    # 함수 기능: 퍼즐용 전체 해 준비 중 중단하면 세션과 예약 상태가 정리되는지 검사한다.
    def test_cancel_preparation(self):
        p = self.app.play
        p.n_var.set('10')
        p.new_game()
        p.stop()
        self.assertFalse(p.preparing)
        self.assertIsNone(p.prepare_id)
        self.assertFalse(p.busy())

    # 함수 기능: 탐색 화면의 기본·행·행열 생략 모드가 같은 초기 퀸의 해를 표시하는지 검사한다.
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

    # 함수 기능: 잘못된 N 입력 후에도 초기 보드 크기와 초기화 동작이 보존되는지 검사한다.
    def test_invalid_n_does_not_damage_initial_board(self):
        a = self.app
        a.n_var.set('0')
        with patch('nqueens.ui.app.messagebox.showerror'):
            a.start()
        self.assertEqual(len(a.initial_board),8)
        a.reset()
        self.assertEqual(a.board.n,8)

    # 함수 기능: 현재 화면에 표시된 발견 해가 탐색 중단 후에도 선택되는지 검사한다.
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

    # 함수 기능: 7종 선택과 첫 해 비교 결과, 모든 지표의 선형·로그 그래프 생성 및 동시 실행 제한을 검사한다.
    def test_six_modes_and_comparison_graph(self):
        from nqueens.core.registry import ALGORITHMS
        from nqueens.ui.comparison_window import METRICS
        a=self.app
        a.open_algorithm_selector()
        self.assertEqual(len(a.algorithm_popup.buttons),7)
        a.algorithm_popup.close()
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

    # 함수 기능: 최소 충돌의 단일 해 상태·CSV 표시와 모든 해 비교에서의 선택 제외를 검사한다.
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

    # 함수 기능: 혼합 화면의 말 예고·공격 경로·점수·되돌리기·완료·같은 문제 재도전을 검사한다.
    def test_mixed_paths_score_undo_and_retry(self):
        from nqueens.game.mixed import MIXED_MODE
        from nqueens.game.chess import PIECES,attack_union
        self.app.open_mixed()
        p=self.app.mixed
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

    # 함수 기능: 실제 Tk에서 혼합 힌트·저장 복원과 8-Queens의 12개 대칭 그룹 표시를 검사한다.
    def test_v3_save_hint_problem_and_symmetry(self):
        from nqueens.game.mixed import MixedPuzzle
        from nqueens.core.bitmask import BitmaskSolver
        from nqueens.ui.symmetry_window import SymmetryWindow
        self.app.open_mixed()
        p=self.app.mixed
        p._begin(MixedPuzzle(8,123))
        puzzle=p.game.puzzle
        p.show_hint()
        self.assertTrue(p.board.find_withtag('hint'))
        self.assertEqual(p.game.hints_used,1)
        p.click(*sorted(p.game.legal_cells())[0]);p.save_mixed()
        before=dict(p.game.pieces);preview=p.game.next_piece
        p.stop();p.load_mixed()
        self.assertEqual(p.game.pieces,before);self.assertEqual(p.game.next_piece,preview)
        self.assertEqual(p.game.puzzle,puzzle)
        p.stop()
        answers=[e.board for e in BitmaskSolver(8).steps() if e.kind=='solution']
        w=SymmetryWindow(self.app,answers,True,[-1]*8)
        self.pump(lambda:len(w.keys)==12)
        self.assertEqual(len(w.table.get_children()),12)
        w.close()

    # 함수 기능: 4개 화면과 이동 버튼 배치, 혼합 페이지 전환 시 상태 보존 및 동시 작업 제한을 검사한다.
    def test_mixed_page_navigation_and_guard(self):
        a=self.app
        self.assertFalse(hasattr(a.play, 'save_button'))
        self.assertFalse(hasattr(a.play, 'hint_button'))
        self.assertEqual(len(a.tabs.tabs()),4)
        self.assertEqual(len(a.navigation_buttons),4)
        a.deiconify();a.update()
        play_nav=a.navigation_buttons[2]
        self.assertIs(play_nav.master,a.mixed_button.master)
        self.assertEqual(a.mixed_button.winfo_x()-(play_nav.winfo_x()+play_nav.winfo_width()),6)
        a.mixed_button.invoke();a.update()
        self.assertEqual(a.tabs.select(),str(a.mixed))
        self.assertFalse(any(isinstance(w,tk.Toplevel) for w in a.winfo_children()))
        p=a.mixed
        p.new_game()
        self.assertTrue(a.play_busy())
        self.assertTrue(a.play.other_work())
        self.assertFalse(p.other_work())
        before=p.game
        a.navigation_buttons[2].invoke();a.update()
        self.assertEqual(a.tabs.select(),str(a.play))
        a.mixed_button.invoke();a.update()
        self.assertIs(p.game,before)
        p.stop()

    # 함수 기능: 선택 팝업의 취소·적용과 비트마스크 탐색 결과 표시를 검사한다.
    def test_algorithm_popup_apply_cancel_and_search(self):
        a=self.app
        a.algorithm_select.invoke()
        popup=a.algorithm_popup
        self.assertEqual(len(popup.buttons),7)
        popup.choice.set('bitmask');popup.close()
        self.assertEqual(a.algorithm.get(),'standard')
        a.algorithm_select.invoke()
        popup=a.algorithm_popup
        popup.choice.set('bitmask');popup.apply()
        self.assertIsNone(a.algorithm_popup)
        self.assertEqual(a.algorithm.get(),'bitmask')
        self.assertIn('비트마스크',a.algorithm_title.get())
        a.n_var.set('4');a.mode.set('fast');a.start()
        self.pump(lambda:a.session.state=='completed')
        self.assertEqual(len(a.session.solutions),2)

    # 함수 기능: 자식 위젯 위의 휠은 패널을 움직이고 바깥 휠은 무시하며 삭제 시 바인딩을 해제하는지 검사한다.
    def test_sidebar_mousewheel_over_child_and_outside(self):
        from tkinter import ttk
        from nqueens.ui.scroll_frame import ScrollFrame
        from types import SimpleNamespace
        a=self.app
        window=tk.Toplevel(a)
        window.geometry('500x300')
        panel=ScrollFrame(window,width=320)
        panel.pack(side='right',fill='y')
        label=ttk.Label(panel.content,text='설명\n'*100)
        label.pack()
        outside=ttk.Label(window,text='바깥 영역')
        outside.pack(side='left')
        a.update()
        event=SimpleNamespace(x_root=label.winfo_rootx()+5,y_root=label.winfo_rooty()+5,
                              delta=-120,num=0,state=0)
        self.assertEqual(panel.canvas.yview()[0],0)
        label.event_generate('<MouseWheel>',delta=-120,rootx=event.x_root,rooty=event.y_root)
        a.update()
        self.assertGreater(panel.canvas.yview()[0],0)
        position=panel.canvas.yview()
        event.x_root=outside.winfo_rootx()+2;event.y_root=outside.winfo_rooty()+2
        panel._on_mousewheel(event)
        self.assertEqual(panel.canvas.yview(),position)
        panel.destroy()
        self.assertFalse(panel._wheel_bindings)
        window.destroy()
