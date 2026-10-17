"""확장 탭. 문제 준비/AI 응답/시계는 모두 Tk after로 예약한다."""
import tkinter as tk
import random
from tkinter import ttk, messagebox
from time import perf_counter
from ..core.session import SearchSession
from ..game.model import Game, MODES, create_puzzle
from .play_board import PlayBoard
from .scroll_frame import ScrollFrame
from ..game.mixed import MixedGame, MixedPuzzle, MIXED_MODE
from ..game.chess import PIECES
from ..game.storage import MixedStore,problem_code,parse_problem
from ..game.hints import recommend_move

RULES = {
 'mixed': '무작위 말을 놓아 점수를 쌓으세요. 서로 공격하는 배치는 금지하고 빈칸의 경로 교차는 허용합니다. 현재 말을 놓을 곳이 없으면 종료합니다. 폰은 위쪽 대각선만 공격하며 승격은 없습니다.',
 'challenge': '빈 보드에서 N개 퀸을 놓으세요. 완료 시간과 수정 횟수로 점수를 계산합니다.',
 'fixed': '금색 퀸은 이동할 수 없습니다. 나머지 행에 퀸을 놓으세요. 정답에서 추출하여 해결 가능합니다.',
 'blocked': '× 칸에는 놓을 수 없습니다. 공격선은 금지 칸을 그대로 통과합니다. 벽이 아닙니다.',
 'weighted': '각 칸의 숫자가 점수입니다. 유효한 N개 퀸의 점수 합을 최대화하세요. 완료 후 최적값과 비교합니다.',
 'coop': '사용자(파랑)와 AI(초록)가 번갈아 빈 행에 배치합니다. 완성 불가능한 수는 취소됩니다. 되돌리기는 사용자+AI 한 턴을 복구합니다.'}

class PlayPanel(ttk.Frame):
    def __init__(self, master, host, *, mixed_only=False):
        super().__init__(master,padding=12)
        self.host = host
        self.mixed_only = mixed_only
        self.available_modes = {"mixed": MIXED_MODE} if mixed_only else MODES
        self.store = MixedStore()
        self.best_scores = {"solo":0,"hint":0}
        self.game = None
        self.preparation = None
        self.preparing = False
        self.prepare_id = self.ai_id = self.clock_id = None
        self.started = self.elapsed = self.first_seconds = 0.0
        self._build()
        self.refresh()

    def busy(self):
        return self.preparing or bool(self.game and self.game.state in ('playing','waiting_ai'))

    def _build(self):
        controls = ttk.Frame(self)
        controls.pack(fill='x')
        ttk.Label(controls,text='확장 모드').pack(side='left')
        self.mode_var = tk.StringVar(value=MIXED_MODE if self.mixed_only else MODES['challenge'])
        self.mode_input = ttk.Combobox(controls,textvariable=self.mode_var,values=list(self.available_modes.values()),state='readonly',width=25)
        self.mode_input.pack(side='left',padx=8)
        ttk.Label(controls,text='N').pack(side='left')
        self.n_var = tk.StringVar(value='8')
        self.n_input = ttk.Combobox(controls,textvariable=self.n_var,values=list(range(4,11)),state='readonly',width=4)
        self.n_input.pack(side='left',padx=8)
        self.new_button = ttk.Button(controls,text='새 문제 시작',command=self.new_game)
        self.new_button.pack(side='left')
        self.retry_button = ttk.Button(controls,text='같은 문제 재도전',command=self.retry)
        self.retry_button.pack(side='left',padx=8)
        self.stop_button = ttk.Button(controls,text='플레이 중단',command=self.stop)
        self.stop_button.pack(side='left')
        self.problem_var = tk.StringVar()
        if self.mixed_only:
            mixed_controls = ttk.Frame(self)
            mixed_controls.pack(fill='x',pady=(8,0))
            ttk.Label(mixed_controls,text='혼합 문제 번호').pack(side='left')
            ttk.Entry(mixed_controls,textvariable=self.problem_var,width=27).pack(side='left',padx=6)
            ttk.Button(mixed_controls,text='번호로 시작',command=self.start_problem).pack(side='left')
            ttk.Button(mixed_controls,text='번호 복사',command=self.copy_problem).pack(side='left',padx=4)
            self.save_button = ttk.Button(mixed_controls,text='혼합 저장',command=self.save_mixed)
            self.save_button.pack(side='left',padx=4)
            self.load_button = ttk.Button(mixed_controls,text='혼합 이어하기',command=self.load_mixed)
            self.load_button.pack(side='left',padx=4)
        self.rule_var = tk.StringVar(value='모드와 N을 선택한 뒤 새 문제를 시작하세요.')
        ttk.Label(self,textvariable=self.rule_var,wraplength=1030).pack(anchor='w',pady=10)
        body = ttk.Frame(self)
        body.pack(fill='both',expand=True)
        self.board = PlayBoard(body,self.click)
        self.board.pack(side='left',fill='both',expand=True)
        sidebar = ScrollFrame(body,width=320)
        sidebar.pack(side='right',fill='y')
        side = sidebar.content
        self.status = tk.StringVar(value='시작 대기')
        ttk.Label(side,textvariable=self.status,wraplength=275,font=('맑은 고딕',12,'bold')).pack(anchor='w',pady=(0,12))
        self.piece_preview = tk.StringVar()
        if self.mixed_only:
            ttk.Label(side,textvariable=self.piece_preview,wraplength=275,font=('맑은 고딕',13,'bold'),foreground='#233c64').pack(anchor='w',pady=(0,10))
        self.stats = tk.StringVar()
        ttk.Label(side,textvariable=self.stats,wraplength=275).pack(anchor='w')
        ttk.Separator(side).pack(fill='x',pady=12)
        self.undo_button = ttk.Button(side,text='되돌리기',command=self.undo)
        self.undo_button.pack(fill='x',pady=3)
        self.reveal_button = ttk.Button(side,text='유사한 정답 보기 (점수 제외)',command=self.reveal)
        if not self.mixed_only:
            self.reveal_button.pack(fill='x',pady=3)
        self.paths_var = tk.BooleanVar(value=False)
        self.paths_button = ttk.Checkbutton(side,text='체스말 경로 표시',variable=self.paths_var,command=self.toggle_paths)
        self.paths_button.pack(fill='x',pady=5)
        ttk.Label(side,text='주황: 공격 범위 (중복 칠하기 없음)\n초록 테두리: 새 말을 추가할 수 있는 칸',wraplength=275).pack(anchor='w')
        if self.mixed_only:
            self.hint_button = ttk.Button(side,text='혼합 배치 힌트',command=self.show_hint)
            self.hint_button.pack(fill='x',pady=5)
        self.hint_text = tk.StringVar(value='초록 테두리는 현재 배치 가능 위치이며 이후 완성·고득점을 보장하지 않습니다.')
        if self.mixed_only:
            ttk.Label(side,textvariable=self.hint_text,wraplength=275,foreground='#7c469c').pack(anchor='w')
        self.storage_notice = tk.StringVar()
        if self.mixed_only:
            ttk.Label(side,textvariable=self.storage_notice,wraplength=275,foreground='#9a3412').pack(anchor='w',pady=4)
        self.result = tk.StringVar()
        ttk.Label(side,textvariable=self.result,wraplength=275,foreground='#176c56').pack(anchor='w',pady=10)
        self.instructions = tk.StringVar()
        ttk.Label(side,textvariable=self.instructions,wraplength=275).pack(anchor='w',pady=5)

    def other_work(self):
        return (self.host.busy() or self.host.experiment_running or self.host.comparison_busy()
                or self.host.play_busy(exclude=self))

    def start_problem(self):
        if self.other_work():
            messagebox.showinfo('작업 진행 중','다른 탐색이나 측정을 종료하세요.',parent=self);return
        try:puzzle=parse_problem(self.problem_var.get())
        except ValueError as exc:messagebox.showerror('문제 번호',str(exc),parent=self);return
        if self.busy() and not messagebox.askyesno('문제 변경','현재 플레이를 끝내고 입력한 문제를 시작할까요?',parent=self):return
        self.shutdown()
        self.mode_var.set(MIXED_MODE);self.n_var.set(str(puzzle.n))
        self._begin(puzzle)

    def copy_problem(self):
        if not self.game or self.game.puzzle.mode!='mixed':return
        self.clipboard_clear();self.clipboard_append(problem_code(self.game.puzzle))
        self.status.set('현재 혼합 문제 번호를 복사했습니다.')

    def save_mixed(self):
        if not self.game or self.game.puzzle.mode!='mixed' or self.preparing:return
        elapsed=perf_counter()-self.started if self.game.state=='playing' else self.elapsed
        try:self.store.save(self.game,elapsed)
        except (OSError,ValueError) as exc:
            messagebox.showerror('저장 실패',str(exc),parent=self);return
        self.storage_notice.set(f'저장 완료: {self.store.save_path}')
        self.refresh()

    def load_mixed(self):
        if self.other_work():
            messagebox.showinfo('작업 진행 중','다른 탐색이나 측정을 종료하세요.',parent=self);return
        try:game,elapsed=self.store.load()
        except (OSError,ValueError) as exc:
            messagebox.showerror('이어하기 실패',str(exc),parent=self);return
        if self.busy() and not messagebox.askyesno('이어하기','현재 플레이를 끝내고 저장한 상태를 불러올까요?',parent=self):return
        self.shutdown()
        self.mode_var.set(MIXED_MODE);self.n_var.set(str(game.puzzle.n))
        self._begin(game.puzzle,game,elapsed)
        self.status.set('저장 상태 복원 · 종료된 문제입니다.' if game.state=='completed' else '저장 상태 복원 · 이어서 배치하세요.')

    def record_best(self):
        if not self.game or self.game.puzzle.mode!='mixed':return
        try:self.best_scores=self.store.record(self.game)
        except (OSError,ValueError) as exc:self.storage_notice.set(f'최고 기록 저장 실패: {exc}')

    def show_hint(self):
        if not self.game or self.game.puzzle.mode!='mixed' or self.game.state!='playing' or self.other_work():return
        suggestion=recommend_move(self.game)
        if suggestion is None:return
        self.game.hints_used+=1
        self.board.hint_position=suggestion['position']
        self.board.redraw()
        r,c=suggestion['position']
        self.hint_text.set(f'추천: {r+1}행 {c+1}열 (보라 원) / 배치 후 다음 말 후보 {suggestion["next_candidates"]}칸.\n다음 말 후보 수, 남은 비공격 빈칸 순으로 선택한 휴리스틱입니다. 최적 점수 보장 없음.')
        self.refresh_stats()

    def clear_hint(self):
        self.board.hint_position=None
        self.hint_text.set('초록 테두리는 현재 배치 가능 위치이며 이후 완성·고득점을 보장하지 않습니다.')

    def toggle_paths(self):
        self.board.paths_visible = self.paths_var.get()
        self.board.redraw()

    def _cancel(self, name):
        timer = getattr(self,name)
        if timer is not None:
            self.after_cancel(timer)
            setattr(self,name,None)

    def shutdown(self):
        for name in ('prepare_id','ai_id','clock_id'): self._cancel(name)
        if self.preparation: self.preparation.stop()
        self.preparing = False
        self.preparation = None

    def new_game(self):
        if self.other_work():
            messagebox.showinfo('작업 진행 중','기본 탐색이나 성능 실험을 먼저 종료하세요.',parent=self)
            return
        if self.busy() and not messagebox.askyesno('새 문제','진행 중인 플레이를 끝내고 새 문제를 만들까요?',parent=self): return
        mode = next(k for k,v in self.available_modes.items() if v == self.mode_var.get())
        n = int(self.n_var.get())
        self.shutdown()
        self.game = None
        self.board.game = None
        self.board.show(n)
        if mode == 'mixed':
            self._begin(MixedPuzzle(n,random.SystemRandom().randrange(2**63)))
            return
        self.preparing = True
        self.pending_mode = mode
        self.preparation = SearchSession(n)
        self.first_seconds = 0.0
        self.result.set('')
        self.rule_var.set(RULES[mode])
        self.status.set('문제 준비 · 모든 기본 해 탐색 중')
        self.refresh()
        self.host._sync()
        self.prepare_id = self.after(1,self._prepare)

    def _prepare(self):
        self.prepare_id = None
        if not self.preparing: return
        deadline = perf_counter()+.008
        while self.preparation.state == 'running' and perf_counter()<deadline:
            event = self.preparation.advance()
            if event.kind == 'solution' and not self.first_seconds:
                self.first_seconds = self.preparation.compute_seconds
        if self.preparation.state == 'running':
            self.prepare_id = self.after(1,self._prepare)
            return
        puzzle = create_puzzle(self.preparation.solver.n,self.pending_mode,self.preparation.solutions)
        self.preparation = None
        self.preparing = False
        self._begin(puzzle)

    def _begin(self,puzzle,game=None,elapsed=0.0):
        self.game = game if game is not None else (MixedGame(puzzle) if puzzle.mode == 'mixed' else Game(puzzle))
        self.started = perf_counter()-elapsed
        self.elapsed = elapsed
        self.clear_hint()
        self.storage_notice.set('')
        if puzzle.mode == 'mixed':
            self.problem_var.set(problem_code(puzzle))
            self.best_scores = {'solo':0,'hint':0}
            try:self.best_scores=self.store.best(puzzle)
            except (OSError,ValueError) as exc:self.storage_notice.set(f'최고 기록 읽기 실패: {exc}')
        self.result.set('')
        self.status.set('사용자 차례' if puzzle.mode == 'coop' else '퀸을 배치하세요.')
        self.rule_var.set(RULES[puzzle.mode])
        self.instructions.set('P 폰 1점 · R 룩 5점 · B 비숍 3점\nK 킹 4점 · Q 퀸 9점 · N 나이트 3점\n킹 점수는 퍼즐 전용입니다.\n폰 공격: 위쪽 대각선 두 칸\n빈칸 클릭: 배치 / 수정: 되돌리기\n같은 문제 재도전은 말 순서도 같습니다.' if puzzle.mode == 'mixed' else
            '클릭: 배치 / 같은 퀸: 삭제\n같은 행 다른 칸: 이동\n금색: 고정 / 초록: AI\n경로 표시는 기존 퀸을 유지한 추가 자리 기준\n시계는 탭 이동 시간도 포함합니다.')
        if puzzle.mode == 'mixed': self.status.set('현재 말을 초록 테두리 칸에 놓으세요. 경로 표시를 켜면 확인할 수 있습니다.')
        self.board.set_game(self.game)
        self.refresh()
        self.host._sync()
        self._clock()

    def _clock(self):
        self.clock_id = None
        if self.game and self.game.state in ('playing','waiting_ai'):
            self.elapsed = perf_counter()-self.started
            self.refresh_stats()
            self.clock_id = self.after(100,self._clock)

    def retry(self):
        if not self.game or self.preparing or self.other_work(): return
        if self.busy() and not messagebox.askyesno('재도전','현재 플레이를 끝내고 같은 문제를 다시 시작할까요?',parent=self): return
        puzzle = self.game.puzzle
        self.shutdown()
        self._begin(puzzle)

    def click(self,row,col):
        if not self.game or self.game.state != 'playing': return
        try: self.game.click(row,col)
        except ValueError as exc:
            self.status.set(str(exc))
            return
        self.clear_hint()
        self.record_best()
        self.board.set_game(self.game)
        if self.game.state == 'completed':
            self._complete()
        elif self.game.state == 'waiting_ai':
            self.status.set('AI 차례 · 완성 가능한 해에서 다음 위치 선택')
            self.ai_id = self.after(350,self._ai)
        else:
            self.status.set('배치 반영 · 계속 진행하세요.')
        self.refresh()

    def _ai(self):
        self.ai_id = None
        if not self.game or self.game.state != 'waiting_ai': return
        position = self.game.ai_move()
        self.clear_hint()
        self.record_best()
        self.board.set_game(self.game)
        if self.game.state == 'completed': self._complete()
        else: self.status.set(f'AI: {position[0]+1}행 {position[1]+1}열 배치 → 사용자 차례')
        self.refresh()

    def _complete(self):
        self.elapsed = perf_counter()-self.started
        self._cancel('clock_id')
        p = self.game.puzzle
        if p.mode == 'mixed':
            name = PIECES[self.game.current][0]
            self.status.set(f'종료 · {name}을 놓을 수 있는 칸이 없습니다.')
            self.result.set(f'최종 점수: {self.game.points}점 / {len(self.game.pieces)}개 배치\n전역 최대 점수를 보장하는 결과는 아닙니다.\n되돌리기 또는 같은 문제 재도전으로 개선하세요.')
        elif p.mode == 'weighted':
            value = p.value(self.game.board)
            self.status.set('최적 배치 달성!' if value == p.optimum else '유효한 배치 완성')
            self.result.set(f'배치 점수: {value}점\n최적값: {p.optimum}점\n최적값과 차이: {p.optimum-value}점\n같은 문제 재도전으로 개선할 수 있습니다.')
        else:
            self.status.set('공동 완성!' if p.mode == 'coop' else '도전 완료!')
            self.result.set(f'완료 점수: {self.game.score(self.elapsed):,}점\n10,000 − 시간(초)×10 − 수정×100\n(시간 감점은 정수, 최저 0점)')
        self.host._sync()

    def undo(self):
        if self.other_work(): return
        was_completed = bool(self.game and self.game.state == 'completed')
        if self.game and self.game.undo():
            self.clear_hint()
            self.result.set('')
            if was_completed:
                self.started = perf_counter()-self.elapsed
                self._clock()
            self.host._sync()
            self.board.set_game(self.game)
            self.status.set('되돌렸습니다. 수정 횟수 +1')
            self.refresh()

    def reveal(self):
        if not self.game or self.game.puzzle.mode == 'mixed' or self.game.state not in ('playing','completed','stopped'): return
        if self.game.state == 'playing' and not messagebox.askyesno('정답 공개','플레이를 종료하고 정답을 볼까요? 점수는 집계하지 않습니다.',parent=self): return
        self._cancel('clock_id')
        self.elapsed = perf_counter()-self.started if self.game.state == 'playing' else self.elapsed
        self.game.reveal()
        self.board.set_game(self.game)
        self.status.set('정답 공개 · 점수 집계 제외')
        self.result.set(f'기존 퀸 {self.game.reveal_total}개 중 {self.game.reveal_matches}개 위치 보존\n' + (f'이 정답: {self.game.puzzle.value(self.game.board)}점 / 최적값: {self.game.puzzle.optimum}점' if self.game.puzzle.weights else '현재 배치와 가장 유사한 정답입니다.'))
        self.refresh()
        self.host._sync()

    def stop(self):
        if not self.busy(): return
        self.shutdown()
        if self.game:
            self.elapsed = perf_counter()-self.started
            self.game.state = 'stopped'
        self.status.set(f'중단 · 현재 점수 {self.game.points}점' if self.game and self.game.puzzle.mode == 'mixed' else '중단 · 점수 집계 제외')
        self.refresh()
        self.host._sync()

    def refresh_stats(self):
        if not self.game:
            self.piece_preview.set('')
            self.stats.set('문제 준비 시간은 플레이 시간에 포함되지 않습니다.')
            return
        g,p = self.game,self.game.puzzle
        if p.mode == 'mixed':
            name,symbol,points = PIECES[g.current]
            next_name,next_symbol,next_points = PIECES[g.next_piece]
            self.piece_preview.set(f'현재 말: {name} ({symbol}) · {points}점\n다음 말: {next_name} ({next_symbol}) · {next_points}점')
            self.stats.set(f'같은 문제 최고: {self.best_scores["solo"]}점 (힌트 없음)\n힌트 사용 최고: {self.best_scores["hint"]}점 / 이번 힌트: {g.hints_used}회\n누적 점수: {g.points}점 / 배치: {len(g.pieces)}개\n현재 말의 가능 칸: {len(g.legal_cells())}개\n플레이 시간: {self.elapsed:.1f}초\n배치 조작: {g.moves}회 / 되돌리기: {g.corrections}회')
            return
        self.piece_preview.set('')
        text = f'N={p.n} / 배치: {sum(c >= 0 for c in g.board)}/{p.n}\n플레이 시간: {self.elapsed:.1f}초\n사용자 조작: {g.moves}회\n수정·되돌리기: {g.corrections}회'
        if p.weights: text += f'\n현재 칸 점수 합: {p.value(g.board)}점'
        if p.mode == 'challenge': text += f'\n기본 탐색 첫 해 계산: {self.first_seconds:.6f}초\n(사람의 플레이 시간과 측정 범위가 다름)'
        self.stats.set(text)

    def refresh(self):
        active = self.game and self.game.state == 'playing'
        mixed = bool(self.game and self.game.puzzle.mode=='mixed')
        if self.mixed_only:
            self.save_button.configure(state='normal' if mixed and not self.preparing else 'disabled')
            self.load_button.configure(state='disabled' if self.preparing else 'normal')
            self.hint_button.configure(state='normal' if mixed and active else 'disabled')
        for widget in (self.mode_input,self.n_input): widget.configure(state='disabled' if self.preparing else 'readonly')
        self.new_button.configure(state='disabled' if self.preparing else 'normal')
        self.retry_button.configure(state='normal' if self.game and not self.preparing else 'disabled')
        self.stop_button.configure(state='normal' if self.busy() else 'disabled')
        undoable = active or bool(self.game and self.game.puzzle.mode == 'mixed' and self.game.state == 'completed')
        self.undo_button.configure(state='normal' if undoable and self.game.history else 'disabled')
        self.reveal_button.configure(state='normal' if self.game and self.game.puzzle.mode != 'mixed' and self.game.state in ('playing','completed','stopped') else 'disabled')
        self.refresh_stats()
