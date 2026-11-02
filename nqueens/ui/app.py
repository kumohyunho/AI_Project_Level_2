# 파일 역할: 메인 창에서 탐색·실험·플레이 화면을 연결하고 사용자 입력과 결과 표시를 조정한다.
"""Tk 메인 스레드에서만 위젯 조작. 탐색은 짧은 after 작업으로 분할한다."""
from collections import deque
from .learning import Replay, SideBySide, SuccessAnalysis, conflicts
import csv
from .csv_files import open_numbered_csv
import queue
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from time import perf_counter
from .board import Board
from .theme import apply_theme, banner
from .play import PlayPanel
from .page_stack import PageStack
from .algorithm_dialog import AlgorithmDialog
from .comparison_window import ComparisonWindow
from .scroll_frame import ScrollFrame
from .symmetry_window import SymmetryWindow
from ..core.registry import ALGORITHMS
from ..core.candidates import safe_mask
from ..core.selection import closest_solution, matching_queens
from ..core.algorithm_modes import algorithm_session
from ..core.solver import MAX_N
from ..analysis.experiment import measure, predict

# 클래스 역할: Tk 메인 창으로 탐색 세션, 실험 작업, 화면 전환 및 종료를 관리한다.
class App(tk.Tk):
    # 함수 기능: 창 크기와 상태를 초기화하고 메뉴·화면·단축키·결과 큐 폴링을 연결한다.
    def __init__(self):
        super().__init__()
        self.title('N-Queens · 백트래킹 탐색 실험실')
        self.geometry('1240x880')
        self.minsize(1080, 780)
        self.configure(background='#f4f6fa')
        self.last_nonempty_board = None
        self.initial_board = [-1] * 8
        self.comparison_window = None
        self.algorithm_popup = None
        self.session = None
        self.solution_index = 0
        self.started_at = 0
        self.elapsed_seconds = 0
        self.timer_id = None
        self.experiment_running = False
        self.cancel_experiment = threading.Event()
        self.results_queue = queue.Queue()
        self.rows = []
        self.closing = False
        self.protocol('WM_DELETE_WINDOW', self.close)
        self._style()
        self._menu()
        self._build()
        self.after(50, self._poll)
        self.bind('<F5>', lambda _e: self._page_shortcut('start'))
        self.bind('<Escape>', lambda _e: self._page_shortcut('stop'))
        self._sync()
        self.n_var.trace_add('write', self._n_changed)

    # 함수 기능: 공통 테마를 메인 창에 적용한다.
    def _style(self):
        apply_theme(self)

    # 함수 기능: 파일·성능 비교·도움말·학습 확장 메뉴를 만들고 각 명령을 콜백에 연결한다.
    def _menu(self):
        menu = tk.Menu(self)
        file_menu = tk.Menu(menu, tearoff=False)
        file_menu.add_command(label='새 탐색 / 초기화', command=self.reset)
        file_menu.add_command(label='찾은 해 CSV 저장', command=self.export_solutions)
        file_menu.add_separator()
        file_menu.add_command(label='종료', command=self.close)
        menu.add_cascade(label='파일', menu=file_menu)
        performance_menu = tk.Menu(menu, tearoff=False)
        performance_menu.add_command(label='알고리즘 성능 그래프 비교', command=self.open_comparison)
        menu.add_cascade(label='성능 비교', menu=performance_menu)
        help_menu = tk.Menu(menu, tearoff=False)
        help_menu.add_command(label='사용 방법', command=self.help)
        menu.add_cascade(label='도움말', menu=help_menu)
        learning = tk.Menu(menu, tearoff=False)
        learning.add_command(label='탐색 기록 되감기', command=lambda: Replay(self))
        learning.add_command(label='알고리즘 나란히 실행', command=lambda: SideBySide(self))
        learning.add_command(label='최소 충돌 성공률 분석', command=lambda: SuccessAnalysis(self))
        menu.add_cascade(label='학습 확장', menu=learning)
        self.config(menu=menu)

    # 함수 기능: 탐색·성능 실험·퀸 플레이·혼합 체스 화면과 상단 이동 버튼을 구성한다.
    def _build(self):
        banner(self, 'N-Queens 탐색 실험실',
               '알고리즘의 움직임을 관찰하고, 직접 배치하며, 성능을 비교하세요.', 'ALGORITHM  /  PLAY')
        navigation = ttk.Frame(self, style='Background.TFrame', padding=(18, 14))
        navigation.pack(fill='x')
        self.tabs = PageStack(self)
        self.tabs.pack(fill='both', expand=True, padx=18, pady=(0, 18))
        self.search_tab = ttk.Frame(self.tabs, padding=12)
        self.experiment_tab = ttk.Frame(self.tabs, padding=16)
        self.tabs.add(self.search_tab)
        self.tabs.add(self.experiment_tab)
        self._search_ui()
        self._experiment_ui()
        self.play = PlayPanel(self.tabs, self)
        self.tabs.add(self.play)
        self.mixed = PlayPanel(self.tabs, self, mixed_only=True)
        self.tabs.add(self.mixed)
        self.navigation = tk.StringVar(value=str(self.search_tab))
        self.navigation_buttons = []
        for title, panel in (('탐색 & 모든 해', self.search_tab),
                             ('성능 측정 & 큰 N 예측', self.experiment_tab),
                             ('플레이 · 확장 모드', self.play),
                             ('혼합 체스말', self.mixed)):
            button = ttk.Radiobutton(navigation, text=title, style='Nav.TRadiobutton',
                                     variable=self.navigation, value=str(panel),
                                     command=lambda p=panel: self.tabs.select(p))
            button.pack(side='left', padx=(0, 6))
            self.navigation_buttons.append(button)
        self.mixed_button = self.navigation_buttons[-1]
        self.tabs.bind('<<PageChanged>>',
                       lambda _e: self.navigation.set(self.tabs.select()))

    # 함수 기능: 제외 대상으로 지정한 패널 이외에 문제 준비 또는 플레이 중인 패널이 있는지 반환한다.
    def play_busy(self, exclude=None):
        return any(p is not exclude and p.busy() for p in (self.play, self.mixed))

    # 함수 기능: 혼합 체스 화면을 선택한다. GUI 테스트에서도 화면 이동 진입점으로 사용한다.
    def open_mixed(self):
        self.tabs.select(self.mixed)

    # 함수 기능: 현재 화면에 맞춰 F5의 시작 또는 Esc의 중단 동작을 해당 패널에 전달한다.
    def _page_shortcut(self, action):
        current = self.tabs.select()
        if current in (str(self.play), str(self.mixed)):
            panel = self.play if current == str(self.play) else self.mixed
            (panel.new_game if action == 'start' else panel.stop)()
        elif current == str(self.experiment_tab):
            (self.start_experiment if action == 'start' else self.stop_experiment)()
        else:
            (self.start if action == 'start' else self.stop)()

    # 함수 기능: 탐색 중이 아니면 알고리즘 선택 창을 열거나 기존 창을 앞으로 가져온다.
    def open_algorithm_selector(self):
        if self.busy():
            return
        if self.algorithm_popup is None:
            self.algorithm_popup = AlgorithmDialog(self)
        else:
            self.algorithm_popup.lift()

    # 함수 기능: 알고리즘·N·속도 입력, 탐색 제어, 보드, 통계와 해 열람·저장 위젯을 배치한다.
    def _search_ui(self):
        self.algorithm = tk.StringVar(value='standard')
        self.algorithm_title = tk.StringVar(value='알고리즘 선택 · 기본 ▾')
        controls = ttk.Frame(self.search_tab, padding=(2, 8))
        controls.pack(fill='x')
        self.algorithm_select = ttk.Button(controls, textvariable=self.algorithm_title,
                                           command=self.open_algorithm_selector)
        self.algorithm_select.pack(side='left', padx=(0, 16))
        ttk.Label(controls, text='보드 N').pack(side='left')
        self.n_var = tk.StringVar(value='8')
        self.n_input = ttk.Spinbox(controls, from_=1, to=MAX_N, width=4, textvariable=self.n_var)
        self.n_input.pack(side='left', padx=8)
        self.mode = tk.StringVar(value='step')
        self.mode_step = ttk.Radiobutton(controls, text='단계별', variable=self.mode, value='step')
        self.mode_step.pack(side='left')
        self.mode_fast = ttk.Radiobutton(controls, text='빠른 탐색', variable=self.mode, value='fast')
        self.mode_fast.pack(side='left', padx=8)
        ttk.Label(controls, text='단계 간격(ms)').pack(side='left', padx=(16, 4))
        self.delay = tk.StringVar(value='80')
        ttk.Combobox(controls, textvariable=self.delay, values=['10', '30', '80', '200', '500'],
                     width=5, state='readonly').pack(side='left')
        buttons = ttk.Frame(self.search_tab)
        buttons.pack(fill='x', pady=(0, 10))
        ttk.Button(buttons,text='알고리즘 성능 비교',command=self.open_comparison).pack(side='right')
        self.start_button = ttk.Button(buttons, text='▶  탐색 시작 (F5)', style='Primary.TButton', command=self.start)
        self.start_button.pack(side='left')
        self.pause_button = ttk.Button(buttons, text='일시정지', command=self.pause_resume)
        self.pause_button.pack(side='left', padx=5)
        self.step_button = ttk.Button(buttons, text='한 단계', command=self.single_step)
        self.step_button.pack(side='left')
        self.stop_button = ttk.Button(buttons, text='중단 (Esc)', style='Danger.TButton', command=self.stop)
        self.stop_button.pack(side='left', padx=5)
        self.reset_button = ttk.Button(buttons, text='초기화', command=self.reset)
        self.reset_button.pack(side='left')
        self.algorithm_help = tk.StringVar(value='기본 알고리즘: 퀸이 있는 행도 남은 칸을 하나씩 확인합니다. 초기 퀸은 고정합니다. (클릭: 배치·삭제 / 같은 행 다른 칸: 이동)')
        ttk.Label(self.search_tab, textvariable=self.algorithm_help, wraplength=1150, style='Muted.TLabel').pack(anchor='w', pady=(0, 5))
        body = ttk.Frame(self.search_tab)
        body.pack(fill='both', expand=True)
        self.board = Board(body)
        self.board.pack(side='left', fill='both', expand=True)
        self.board.bind('<Button-1>', self._board_click)
        sidebar = ScrollFrame(body,width=320)
        sidebar.pack(side='right',fill='y')
        side = sidebar.content
        self.status = tk.StringVar(value='대기 · N과 탐색 방식을 선택하세요.')
        ttk.Label(side, textvariable=self.status, wraplength=270, style='Status.TLabel').pack(anchor='w', pady=(0, 14))
        self.stats = tk.StringVar()
        ttk.Label(side, textvariable=self.stats, wraplength=270, justify='left').pack(anchor='w')
        ttk.Separator(side).pack(fill='x', pady=14)
        ttk.Label(side, text='찾은 해 열람', style='Section.TLabel').pack(anchor='w')
        self.solution_label = tk.StringVar(value='0 / 0')
        ttk.Label(side, textvariable=self.solution_label).pack(anchor='w', pady=6)
        nav = ttk.Frame(side)
        nav.pack(fill='x')
        self.prev_button = ttk.Button(nav, text='◀ 이전', command=lambda: self.navigate(-1))
        self.prev_button.pack(side='left')
        self.next_button = ttk.Button(nav, text='다음 ▶', command=lambda: self.navigate(1))
        self.next_button.pack(side='left', padx=5)
        jump = ttk.Frame(side)
        jump.pack(fill='x', pady=8)
        self.jump_var = tk.StringVar(value='1')
        ttk.Entry(jump, textvariable=self.jump_var, width=8).pack(side='left')
        self.jump_button = ttk.Button(jump, text='번 해 보기', command=self.jump)
        self.jump_button.pack(side='left', padx=5)
        self.export_button = ttk.Button(side, text='찾은 해 전체 CSV 저장', command=self.export_solutions)
        self.export_button.pack(anchor='w', pady=4)
        self.symmetry_button = ttk.Button(side,text='대칭 해 묶어 보기',command=self.open_symmetry)
        self.symmetry_button.pack(anchor='w',pady=4)
        self.coordinates = tk.StringVar()
        ttk.Label(side, textvariable=self.coordinates, wraplength=270).pack(anchor='w', pady=10)

    # 함수 기능: 반복 측정의 범위와 중단·저장 버튼, 측정표 및 큰 N 예측 입력을 구성한다.
    def _experiment_ui(self):
        ttk.Label(self.experiment_tab, text='작은 N을 직접 측정하고, 큰 N으로 외삽합니다.',
                  style='Title.TLabel').pack(anchor='w', pady=(0, 10))
        ttk.Label(self.experiment_tab, text='N=4부터 선택한 N까지 각 3회 측정 → 중앙값 사용. 화면·애니메이션·해 저장 제외.\n'
                  '탐색과 동일한 알고리즘의 전체 해 개수 및 실행 시간입니다. 실험 중 다른 탐색은 시작할 수 없습니다.').pack(anchor='w')
        bar = ttk.Frame(self.experiment_tab)
        bar.pack(fill='x', pady=12)
        ttk.Label(bar, text='측정 최대 N').pack(side='left')
        self.bench_max = tk.StringVar(value='9')
        self.bench_input = ttk.Combobox(bar, textvariable=self.bench_max, values=['6','7','8','9','10'], width=4, state='readonly')
        self.bench_input.pack(side='left', padx=8)
        self.bench_button = ttk.Button(bar, text='실험 시작', style='Primary.TButton', command=self.start_experiment)
        self.bench_button.pack(side='left')
        self.bench_stop = ttk.Button(bar, text='실험 중단', command=self.stop_experiment)
        self.bench_stop.pack(side='left', padx=8)
        self.bench_export = ttk.Button(bar, text='측정값 CSV 저장', command=self.export_measurements)
        self.bench_export.pack(side='left')
        self.bench_status = tk.StringVar(value='아직 측정하지 않았습니다.')
        ttk.Label(self.experiment_tab, textvariable=self.bench_status).pack(anchor='w', pady=6)
        self.table = ttk.Treeview(self.experiment_tab, columns=('n','count','median','range'), show='headings', height=7)
        for key, label, width in [('n','N',80),('count','전체 해 개수',160),('median','중앙값 (초)',180),('range','최소 ~ 최대 (초)',300)]:
            self.table.heading(key, text=label)
            self.table.column(key, width=width, anchor='center')
        self.table.pack(fill='x')
        predict_bar = ttk.Frame(self.experiment_tab)
        predict_bar.pack(fill='x', pady=12)
        ttk.Label(predict_bar, text='예측할 큰 N (7~20)').pack(side='left')
        self.target = tk.StringVar(value='13')
        ttk.Spinbox(predict_bar, from_=7, to=20, textvariable=self.target, width=5).pack(side='left', padx=8)
        ttk.Button(predict_bar, text='측정 결과로 예측', command=self.show_prediction).pack(side='left')
        self.prediction = tk.StringVar(value='실험을 완료한 뒤 예측을 실행하세요.')
        ttk.Label(self.experiment_tab, textvariable=self.prediction, wraplength=970, justify='left').pack(anchor='w')
        ttk.Label(self.experiment_tab, text='주의: log(값) = a + b×N 가정의 단순 외삽입니다. 실제 해 개수나 실행 시간을 보장하지 않습니다.\n'
                  '홀수·짝수 변화, 비선형 증가, PC 성능에 따라 오차가 커집니다. R²는 측정 구간의 적합도이며 예측 정확도가 아닙니다.',
                  wraplength=970, foreground='#9b4424').pack(anchor='w', pady=14)

    # 함수 기능: 유효한 새 N 입력을 감지하면 초기 퀸 배열을 새 크기로 만들고 이전 탐색 결과를 비운다.
    def _n_changed(self, *_args):
        if self.busy(): return
        try: n = int(self.n_var.get())
        except ValueError: return
        if not 1 <= n <= MAX_N or n == len(self.initial_board): return
        self.initial_board = [-1] * n
        self._clear_search_result()

    # 함수 기능: 표시 이력과 예약 실행·세션·해 표시를 초기화하고 현재 초기 배치를 보드에 표시한다.
    def _clear_search_result(self):
        self.history = deque(maxlen=20000)
        self._cancel_tick()
        self.session = None
        self.last_nonempty_board = None
        self.board.show(len(self.initial_board), self.initial_board)
        self.solution_label.set('0 / 0')
        self.coordinates.set('')
        self.status.set('대기 · 초기 퀸을 배치하거나 바로 탐색하세요.')
        self._sync()

    # 함수 기능: 선택 알고리즘의 이름과 설명을 갱신하고 이전 탐색 결과를 초기화한다.
    def _algorithm_changed(self):
        if self.busy(): return
        descriptions = {
            'standard': '기본 알고리즘: 퀸이 있는 행도 남은 칸을 하나씩 확인합니다. 초기 퀸은 고정합니다.',
            'row_skip': '행 생략 알고리즘: 퀸이 있는 행의 남은 칸을 생략합니다. (하늘색: 행 생략)',
            'row_column_skip': '행열 생략: 점유 행 생략 + 사용 중인 열 제외. 남은 후보의 대각선을 검사합니다.',
            'diagonal_skip': '행·열·대각선 생략: 공격받는 칸을 후보에서 제외하고 안전한 칸만 배치합니다.',
            'min_conflicts': '최소 충돌: 행마다 퀸을 임의 배치한 뒤 충돌이 적은 열로 이동합니다. 해 하나를 찾으면 종료하며, 한도 내 미발견은 해 없음의 증명이 아닙니다. 초기 퀸은 고정합니다.',
            'bitmask': '비트마스크: 사용 열과 대각선 공격 상태를 누적·이동하며 안전 후보만 탐색합니다. 모든 해를 구합니다.',
            'mrv': '최소 후보 행 우선: 남은 행 중 안전한 칸이 가장 적은 행부터 탐색합니다. 동점은 위쪽 행 우선입니다.'
        }
        self.algorithm_title.set('알고리즘 선택 · '+ALGORITHMS[self.algorithm.get()][0]+' ▾')
        self.algorithm_help.set(descriptions[self.algorithm.get()])
        self._clear_search_result()

    # 함수 기능: 마우스 좌표를 보드의 행·열로 변환해 범위 안의 클릭을 초기 배치 처리로 전달한다.
    def _board_click(self, event):
        if self.busy(): return
        n = self.board.n
        size = max(80, min(self.board.winfo_width(), self.board.winfo_height()) - 56)
        cell = size / n
        left = (self.board.winfo_width() - size) / 2
        top = (self.board.winfo_height() - size) / 2
        row, col = int((event.y-top)//cell), int((event.x-left)//cell)
        if 0 <= row < n and 0 <= col < n:
            self._set_initial_cell(row, col)

    # 함수 기능: 대기 상태에서 해당 행의 퀸을 배치·이동·삭제하고 탐색 결과를 초기화한다.
    def _set_initial_cell(self, row, col):
        if self.busy(): return
        if self.session is not None:
            self.initial_board = list(self.board.board)
        if not (0 <= row < len(self.initial_board) and 0 <= col < len(self.initial_board)): return
        self.initial_board[row] = -1 if self.initial_board[row] == col else col
        self._clear_search_result()

    # 함수 기능: 성능 비교 창이 존재하고 측정 중인지 반환한다.
    def comparison_busy(self):
        return bool(self.comparison_window and self.comparison_window.running)

    # 함수 기능: 성능 비교 창을 새로 열거나 이미 열린 창을 앞으로 가져온다.
    def open_comparison(self):
        if self.comparison_window and self.comparison_window.winfo_exists():
            self.comparison_window.lift()
        else:
            self.comparison_window = ComparisonWindow(self)

    # 함수 기능: 현재 탐색 세션이 실행 중이거나 일시정지 중인지 반환한다.
    def busy(self):
        return self.session is not None and self.session.state in ('running', 'paused')

    # 함수 기능: 탐색·플레이·실험 상태에 따라 버튼과 입력 위젯의 사용 가능 여부를 갱신하고 통계를 표시한다.
    def _sync(self):
        busy = self.busy()
        state = self.session.state if self.session else 'idle'
        # 함수 기능: 조건에 따라 위젯을 normal 또는 disabled 상태로 설정한다.
        def enable(widget, yes):
            widget.configure(state='normal' if yes else 'disabled')
        enable(self.start_button, not busy and not self.experiment_running and not self.play_busy() and not self.comparison_busy())
        enable(self.n_input, not busy and not self.experiment_running)
        enable(self.algorithm_select, not busy)
        enable(self.pause_button, busy)
        self.pause_button.configure(text='재개' if state == 'paused' else '일시정지')
        enable(self.step_button, state == 'paused')
        enable(self.stop_button, busy)
        available = bool(self.session and self.session.solutions) and state != 'running'
        for widget in (self.prev_button, self.next_button, self.jump_button, self.export_button, self.symmetry_button):
            enable(widget, available)
        enable(self.bench_button, not busy and not self.experiment_running and not self.play_busy() and not self.comparison_busy())
        enable(self.bench_stop, self.experiment_running)
        enable(self.bench_export, bool(self.rows) and not self.experiment_running)
        self.bench_input.configure(state='disabled' if self.experiment_running else 'readonly')
        self._stats()

    # 함수 기능: 알고리즘별 의미가 다른 배치·생략·이동 통계와 발견 해 수, 계산 및 경과 시간을 표시한다.
    def _stats(self):
        if not self.session:
            self.stats.set('해 개수: 0\n배치 검사: 0\n유효 배치: 0\n백트래킹: 0\n누적 계산: 0초\n진행 경과: 0초')
            return
        s = self.session.solver
        elapsed = perf_counter() - self.started_at if self.busy() else self.elapsed_seconds
        prefix = ('전체 조건부 해' if any(c >= 0 for c in self.initial_board) else '전체 해') if self.session.state == 'completed' else '현재까지 찾은 해'
        extra = f'생략한 칸: {s.skipped_cells:,}' if hasattr(s, 'skipped_cells') else f'퀸이 있는 행의 칸 확인: {s.occupied_checks:,}'
        if hasattr(s, 'skipped_column_cells'):
            extra = f'행 생략: {s.skipped_cells:,}칸 / 열 생략: {s.skipped_column_cells:,}칸'
        if hasattr(s, 'skipped_diagonal_cells'):
            extra += f'\n대각선 제외: {s.skipped_diagonal_cells:,}'
        if hasattr(s, 'domain_checks'):
            extra += f'\n후보집합 계산: {s.domain_checks:,}'
        if hasattr(s, 'dead_ends'):
            extra = f'후보집합 계산: {s.domain_checks:,} / 막힌 분기: {s.dead_ends:,}'
        if hasattr(s, 'outcome'):
            prefix = '발견한 해 (최대 1개)'
            extra = f'충돌 쌍: {s.conflicts} / 이동: {s.moves}\n재시작: {s.restarts} / 최대 시도: {s.max_restarts}'
        operations = (f'초기 퀸 배치: {s.placements-s.moves:,}\n최소 충돌 이동: {s.moves:,}' if hasattr(s,'outcome')
                      else f'유효 배치: {s.placements:,}\n백트래킹: {s.backtracks:,}')
        self.stats.set(f'{extra}\n{prefix}: {s.count:,}\n배치 검사: {s.attempts:,}\n{operations}\n누적 계산: {self.session.compute_seconds:.4f}초\n진행 경과: {elapsed:.2f}초\n(경과에는 대기·일시정지 포함)')

    # 함수 기능: N과 초기 퀸을 검증하여 새 세션을 만들고 보드·시간·해 선택 상태를 초기화한 뒤 탐색을 예약한다.
    def start(self):
        if self.busy() or self.experiment_running or self.play_busy() or self.comparison_busy():
            return
        try:
            n = int(self.n_var.get())
            if not 1 <= n <= MAX_N:
                raise ValueError(f'N은 1~{MAX_N} 사이 정수여야 합니다.')
            if len(self.initial_board) != n:
                self.initial_board = [-1] * n
            session = algorithm_session(self.algorithm.get(), n, self.initial_board)
        except ValueError as exc:
            messagebox.showerror('입력 또는 초기 배치 확인', str(exc), parent=self)
            return
        self._cancel_tick()
        self.session = session
        self.last_nonempty_board = None
        self.solution_index = 0
        self.started_at = perf_counter()
        self.elapsed_seconds = 0
        self.solution_label.set('0 / 0')
        self.coordinates.set('')
        self.board.show(n, self.initial_board)
        self.status.set('탐색 중')
        self._sync()
        self._schedule(1)

    # 함수 기능: 기존 탐색 예약을 취소하고 지정한 밀리초 후 다음 탐색 작업을 실행하도록 예약한다.
    def _schedule(self, delay):
        self._cancel_tick()
        self.timer_id = self.after(delay, self._tick)

    # 함수 기능: 남아 있는 탐색 after 예약을 취소하고 예약 식별자를 비운다.
    def _cancel_tick(self):
        if self.timer_id is not None:
            self.after_cancel(self.timer_id)
            self.timer_id = None

    # 함수 기능: 단계별 모드는 한 이벤트, 빠른 모드는 약 8ms 범위의 이벤트를 처리한 뒤 마지막 상태를 표시하고 다음 작업을 예약한다.
    def _tick(self):
        self.timer_id = None
        if not self.session or self.session.state != 'running':
            return
        event = None
        deadline = perf_counter() + .008
        while True:
            event = self.session.advance()
            if self.session.state != 'running' or self.mode.get() == 'step' or perf_counter() >= deadline:
                break
        if event:
            self._display_event(event)
        self._sync()
        if self.session.state == 'running':
            self._schedule(int(self.delay.get()) if self.mode.get() == 'step' else 1)
        else:
            self._finish()

    # 함수 기능: 표시한 이벤트를 최근 이력에 저장하고 보드, 충돌 이유, 행·열 및 발견 해 수를 갱신한다.
    def _display_event(self, event):
        if not hasattr(self, "history"): self.history = deque(maxlen=20000)
        self.history.append(event)
        if event.kind != 'done':
            self.board.show(self.session.solver.n, event.board, event)
            if any(c >= 0 for c in event.board):
                self.last_nonempty_board = event.board
        descriptions = {'try':'배치 시도', 'reject':'충돌 → 가지치기', 'place':'퀸 배치',
                        'remove':'퀸 제거 → 백트래킹', 'solution':'유효한 해 발견', 'done':'탐색 완료', 'skip':'퀸 있음 → 남은 칸 생략, 다음 행으로', 'occupied':'퀸이 있는 행 · 이 칸 확인 후 다음 칸으로', 'skip_columns':'퀸이 있는 열을 후보에서 제외', 'skip_diagonals':'대각선 공격 칸 제외', 'mask':'누적 비트마스크로 안전 후보 계산', 'initialize':'행마다 임의 배치 · 충돌 허용', 'restart':'무작위 재시작', 'select_conflict':'충돌하는 퀸 선택', 'move':'최소 충돌 열로 이동', 'select_row':'후보가 가장 적은 행 선택', 'dead_end':'후보 없음 → 이 분기 종료'}
        if event.kind == 'skip_columns':
            used = ', '.join(str(c+1) for c in sorted(c for c in event.board if c >= 0))
            position = f' · {event.row+1}행에서 {used}열 생략'
        elif event.kind == 'select_row':
            count = safe_mask(event.board,event.row,len(event.board)).bit_count()
            position = f' · {event.row+1}행 / 후보 {count}개'
        elif event.row >= 0 and event.col < 0:
            position = f' · {event.row+1}행'
        else:
            position = f' · {event.row+1}행 {event.col+1}열' if event.row >= 0 else ''
        if hasattr(self.session.solver, 'outcome') and event.kind == 'try':
            cost = self.session.solver.conflicts_at(event.board,event.row,event.col)
            position += f' / 이 칸의 충돌 {cost}개'
        reasons = conflicts(event.board, event.row, event.col) if event.row >= 0 and event.col >= 0 else []
        if event.kind in ('reject', 'try', 'select_conflict') and reasons:
            position += ' / 충돌: ' + ', '.join(f'{r+1}행 {c+1}열 ({why})' for r,c,why in reasons)
        self.status.set(descriptions[event.kind] + position)
        self.solution_label.set(f'발견: {len(self.session.solutions):,}개')
        self.coordinates.set('')

    # 함수 기능: 완료·중단 결과를 구분해 안내하고 발견한 해 중 종료 직전 배치와 가장 비슷한 해를 선택한다.
    def _finish(self):
        self.elapsed_seconds = perf_counter() - self.started_at
        if self.session.state == 'completed' and hasattr(self.session.solver, 'outcome'):
            outcome = self.session.solver.outcome
            self.status.set({'solved':'최소 충돌 탐색 완료 · 해 1개 발견 (모든 해 열거 아님)',
                             'limit':'탐색 한도 도달 · 해 미발견 (해가 없다는 뜻은 아님)',
                             'no_solution':'N=2,3은 해가 없습니다.'}[outcome])
        elif self.session.state == 'completed':
            self.status.set(f'탐색 완료 · {"조건부 해" if any(c >= 0 for c in self.initial_board) else "전체 해"} {len(self.session.solutions):,}개')
        else:
            self.status.set(f'중단 · 현재까지 {len(self.session.solutions):,}개 (부분 결과)')
        if self.session.solutions:
            # 후보 해는 이미 초기 퀸을 만족한다. 유사도는 종료 직전 화면 기준이다.
            reference = tuple(self.board.board)
            if not any(c >= 0 for c in reference):
                reference = self.last_nonempty_board or tuple(self.initial_board)
            selected = closest_solution(self.session.solutions, reference)
            self.solution_index = self.session.solutions.index(selected)
            total = sum(c >= 0 for c in reference)
            if total:
                self.status.set(self.status.get() + f' · 기준 퀸 {total}개 중 {matching_queens(selected, reference)}개 일치')
            self.show_solution()
        elif self.session.state == 'completed' and not hasattr(self.session.solver, 'outcome'):
            self.board.show(self.session.solver.n, self.initial_board)
            self.status.set('탐색 완료 · 기존 퀸을 유지하는 해가 없습니다.')
        self._sync()

    # 함수 기능: 세션을 일시정지하거나 재개하고 예약 실행과 버튼 표시를 그 상태에 맞게 갱신한다.
    def pause_resume(self):
        if not self.busy():
            return
        if self.session.state == 'running':
            self.session.pause()
            self._cancel_tick()
            self.status.set('일시정지 · 한 단계 진행 또는 재개 가능')
        else:
            self.session.resume()
            self.status.set('탐색 재개')
            self._schedule(1)
        self._sync()

    # 함수 기능: 일시정지 상태에서 이벤트 하나만 진행하며 완료하면 종료 처리를 수행한다.
    def single_step(self):
        if not self.session or self.session.state != 'paused':
            return
        event = self.session.advance(single=True)
        if event:
            self._display_event(event)
        if self.session.state == 'completed':
            self._finish()
        else:
            self.status.set('일시정지 · ' + self.status.get())
        self._sync()

    # 함수 기능: 예약 실행과 탐색 반복자를 중단하고 현재까지 발견한 해를 부분 결과로 표시한다.
    def stop(self):
        if not self.busy():
            return
        self._cancel_tick()
        self.session.stop()
        self._finish()

    # 함수 기능: 필요한 사용자 확인 후 세션과 초기 퀸을 비우고 보드·통계 표시를 대기 상태로 돌린다.
    def reset(self):
        if self.busy() and not messagebox.askyesno('초기화', '진행 중 탐색과 찾은 해를 지울까요?', parent=self):
            return
        self._cancel_tick()
        if self.session:
            self.session.stop()
        self.session = None
        self.initial_board = [-1] * len(self.initial_board)
        self.board.show(len(self.initial_board), self.initial_board)
        self.status.set('대기 · N과 탐색 방식을 선택하세요.')
        self.solution_label.set('0 / 0')
        self.coordinates.set('')
        self._sync()

    # 함수 기능: 열람 가능한 발견 해가 있으면 완전탐색 완료 여부와 초기 조건을 대칭 분류 창에 전달한다.
    def open_symmetry(self):
        if self.session and self.session.solutions and self.session.state != 'running':
            complete = self.session.state == 'completed' and getattr(self.session.solver,'exhaustive',True)
            SymmetryWindow(self,tuple(self.session.solutions),complete,tuple(self.initial_board))

    # 함수 기능: 발견한 해 목록의 선택 번호를 앞뒤로 순환 이동하고 선택한 해를 표시한다.
    def navigate(self, delta):
        if self.session and self.session.solutions and self.session.state != 'running':
            self.solution_index = (self.solution_index + delta) % len(self.session.solutions)
            self.show_solution()

    # 함수 기능: 사용자가 입력한 1부터 시작하는 해 번호를 검증하고 해당 해를 표시한다.
    def jump(self):
        if not self.session or not self.session.solutions or self.session.state == 'running':
            return
        try:
            index = int(self.jump_var.get()) - 1
            if not 0 <= index < len(self.session.solutions):
                raise ValueError
        except ValueError:
            messagebox.showerror('해 번호', f'1~{len(self.session.solutions)} 사이 정수를 입력하세요.', parent=self)
            return
        self.solution_index = index
        self.show_solution()

    # 함수 기능: 선택된 정답 보드와 해 번호, 행별 퀸의 열 번호를 화면에 표시한다.
    def show_solution(self):
        solution = self.session.solutions[self.solution_index]
        self.board.show(self.session.solver.n, solution)
        self.solution_label.set(f'{self.solution_index+1:,} / {len(self.session.solutions):,}')
        self.jump_var.set(str(self.solution_index+1))
        self.coordinates.set('각 행의 퀸 열 번호:\n' + ', '.join(str(c+1) for c in solution))

    # 함수 기능: 저장 경로를 선택받아 UTF-8 BOM CSV에 헤더와 행들을 쓰고 성공 또는 파일 오류를 안내한다.
    def _save_csv(self, name, header, rows):
        path = filedialog.asksaveasfilename(parent=self, defaultextension='.csv',confirmoverwrite=False,
                    initialfile=name, filetypes=[('CSV 파일', '*.csv')])
        if not path:
            return
        try:
            with open_numbered_csv(path) as file:
                path = file.name
                writer = csv.writer(file)
                writer.writerow(header)
                writer.writerows(rows)
        except OSError as exc:
            messagebox.showerror('저장 실패', str(exc), parent=self)
            return
        messagebox.showinfo('저장 완료', f'저장했습니다.\n{path}', parent=self)

    # 함수 기능: 전체·부분·단일 해 여부와 알고리즘·초기 조건·1부터 시작하는 좌표를 포함해 발견 해 CSV를 저장한다.
    def export_solutions(self):
        if not self.session or not self.session.solutions or self.session.state == 'running':
            messagebox.showinfo('해 저장', '해를 찾은 뒤 일시정지하거나 탐색을 종료하세요.', parent=self)
            return
        s = self.session
        complete = s.state == 'completed' and getattr(s.solver,'exhaustive',True)
        result_status = 'single_solution' if not getattr(s.solver,'exhaustive',True) else ('complete' if complete else 'partial')
        self._save_csv(f'queens_N{s.solver.n}_{result_status}.csv',
             ['result_status','N','solution_index','algorithm','initial_columns_1based_0empty'] + [f'row_{i+1}_column' for i in range(s.solver.n)],
             [(result_status, s.solver.n, i+1, self.algorithm.get(), ' '.join(str(c+1) for c in self.initial_board), *[c+1 for c in sol])
              for i, sol in enumerate(s.solutions)])

    # 함수 기능: 동시 작업 여부를 확인하고 이전 측정값을 비운 뒤 측정 전용 작업 스레드를 시작한다.
    def start_experiment(self):
        if self.busy() or self.experiment_running or self.play_busy() or self.comparison_busy():
            return
        maximum = int(self.bench_max.get())
        self.rows.clear()
        self.table.delete(*self.table.get_children())
        self.prediction.set('실험 중입니다. 완료 후 예측하세요.')
        self.cancel_experiment.clear()
        self.experiment_running = True
        self.bench_status.set('측정 준비 중')
        self._sync()
        # 함수 기능: N=4부터 선택한 최댓값까지 측정하고 진행·결과·종료·오류 메시지를 큐로 전달한다. Tk 위젯은 직접 갱신하지 않는다.
        def worker():
            try:
                for n in range(4, maximum+1):
                    self.results_queue.put(('progress', n))
                    row = measure(n, self.cancel_experiment)
                    if row is None:
                        break
                    self.results_queue.put(('row', row))
                self.results_queue.put(('end', self.cancel_experiment.is_set()))
            except Exception as exc:
                self.results_queue.put(('error', str(exc)))
        threading.Thread(target=worker, daemon=True, name='nqueens-experiment').start()

    # 함수 기능: 실험 취소 이벤트를 설정하고 계산 정리 중임을 표시한다.
    def stop_experiment(self):
        if self.experiment_running:
            self.cancel_experiment.set()
            self.bench_status.set('중단 요청 · 현재 계산 정리 중')

    # 함수 기능: 메인 스레드에서 실험 메시지 큐를 비우며 측정표와 상태를 갱신하고 다음 폴링을 예약한다.
    def _poll(self):
        if self.closing:
            return
        try:
            while True:
                kind, value = self.results_queue.get_nowait()
                if kind == 'progress':
                    self.bench_status.set(f'N={value} 측정 중 (3회 반복)')
                elif kind == 'row':
                    self.rows.append(value)
                    self.table.insert('', 'end', values=(value['n'], f"{value['count']:,}",
                        f"{value['seconds']:.6f}", f"{value['min_seconds']:.6f} ~ {value['max_seconds']:.6f}"))
                elif kind in ('end', 'error'):
                    self.experiment_running = False
                    self.bench_status.set(('오류: ' + value) if kind == 'error' else
                         ('실험 중단 · 완료된 N의 측정만 유지' if value else '실험 완료 · 예측을 실행할 수 있습니다.'))
                    self._sync()
        except queue.Empty:
            pass
        self.after(50, self._poll)

    # 함수 기능: 예측 N과 측정 조건을 검증한 뒤 해 수·시간 추정값, 회귀식과 결정계수를 표시한다.
    def show_prediction(self):
        if self.experiment_running:
            return
        try:
            target = int(self.target.get())
            if not 7 <= target <= 20:
                raise ValueError('예측 N은 7~20입니다.')
            result = predict(self.rows, target)
        except ValueError as exc:
            messagebox.showerror('예측 조건', str(exc), parent=self)
            return
        c, t = result['count'], result['seconds']
        self.prediction.set(f"[추정값] N={target}: 해 약 {round(c['value']):,}개 / 계산 시간 약 {t['value']:,.4f}초\n"
            f"사용한 N: {', '.join(map(str, result['fit_ns']))} (최근 최대 5개 측정값)\n"
            f"해 개수 모델: ln(Q) = {c['intercept']:.4f} + {c['slope']:.4f}×N, R²={c['r2']:.4f}\n"
            f"시간 모델: ln(T) = {t['intercept']:.4f} + {t['slope']:.4f}×N, R²={t['r2']:.4f}\n"
            '모든 해를 실제 탐색한 결과가 아닙니다. 큰 N일수록 외삽 오차가 커질 수 있습니다.')

    # 함수 기능: 실험이 끝난 측정 행들을 공통 CSV 저장 기능으로 내보낸다.
    def export_measurements(self):
        if not self.rows or self.experiment_running:
            return
        keys = ['n','count','seconds','min_seconds','max_seconds','repeats']
        self._save_csv('nqueens_measurements.csv', keys, ([r[k] for k in keys] for r in self.rows))

    # 함수 기능: 탐색 제어·해 열람·플레이와 측정 범위를 설명하는 도움말 창을 표시한다.
    def help(self):
        messagebox.showinfo('사용 방법',
            '1. N=1~12 선택 → 단계별 또는 빠른 탐색 → 시작\n'
            '2. 일시정지 중 한 단계 진행, 재개, 해 열람 가능\n'
            '3. 중단 결과는 부분 결과입니다. 다시 시작하면 처음부터 탐색합니다.\n'
            '4. 완료 후 이전·다음·번호 입력으로 모든 해 열람 및 CSV 저장\n'
            '5. 성능 탭에서 작은 N 측정 후 큰 N 예측\n\n'
            'N=2,3은 해가 없습니다. 회전·반사도 서로 다른 해로 셉니다.\n'
            '최소 충돌은 해 하나를 찾는 지역 탐색입니다. 한도 미발견은 해 없음의 증명이 아닙니다.\n'
            '탐색 탭에서 7가지 알고리즘을 선택하고 초기 퀸을 클릭 배치합니다.\n'
            '확장 모드는 플레이 탭에서 선택합니다. 칸 클릭으로 배치합니다.\n'
            '누적 계산 시간은 탐색 진행 및 해 저장 구간의 합입니다.\n'
            '성능 비교 메뉴에서 실제 측정값과 그래프를 확인하세요.', parent=self)

    # 함수 기능: 진행 작업이 있으면 종료 의사를 확인하고 플레이·측정·탐색의 예약과 작업을 종료한 뒤 창을 닫는다.
    def close(self):
        if (self.busy() or self.experiment_running or self.play_busy() or self.comparison_busy()) and not messagebox.askyesno(
                '종료', '진행 중인 작업을 중단하고 종료할까요?', parent=self):
            return
        self.closing = True
        self.play.shutdown()
        self.mixed.shutdown()
        if self.comparison_window:
            self.comparison_window.shutdown()
        self.cancel_experiment.set()
        self._cancel_tick()
        if self.session:
            self.session.stop()
        self.destroy()
