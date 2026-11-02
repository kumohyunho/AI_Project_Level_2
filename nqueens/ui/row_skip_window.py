"""별도 알고리즘 창: 클릭으로 초기 퀸을 지정하고 점유 행을 건너뛴다."""
import csv
from .csv_files import open_numbered_csv
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from time import perf_counter
from .board import Board
from ..core.session import SearchSession
from ..core.selection import closest_solution

# 클래스 역할: 초기 퀸을 편집하고 탐색·정답 열람·CSV 저장을 제공하는 별도 창이다.
class RowSkipWindow(tk.Toplevel):
    # 함수 기능: 보드와 초기 배치, 탐색 상태를 준비하고 입력·탐색·결과 버튼을 연결한다.
    def __init__(self, host):
        super().__init__(host)
        self.host = host
        self.title('알고리즘 · 기존 퀸 행 건너뛰기')
        self.geometry('1000x760')
        self.minsize(950,700)
        self.n = 8
        self.initial = [-1]*8
        self.session = None
        self.timer = None
        self.index = 0
        self.protocol('WM_DELETE_WINDOW',self.close)
        top = ttk.Frame(self,padding=12)
        top.pack(fill='x')
        ttk.Label(top,text='N').pack(side='left')
        self.n_var = tk.StringVar(value='8')
        ttk.Combobox(top,textvariable=self.n_var,values=list(range(1,13)),state='readonly',width=4).pack(side='left',padx=5)
        ttk.Button(top,text='새 보드 / 초기화',command=self.reset).pack(side='left',padx=5)
        ttk.Button(top,text='플레이 보드 가져오기',command=self.import_board).pack(side='left',padx=5)
        self.fast = tk.BooleanVar(value=False)
        ttk.Checkbutton(top,text='빠른 전체 탐색',variable=self.fast).pack(side='left',padx=8)
        bar = ttk.Frame(self,padding=(12,0))
        bar.pack(fill='x')
        self.start_button = ttk.Button(bar,text='행 건너뛰기 탐색',command=self.start)
        self.start_button.pack(side='left')
        self.pause_button = ttk.Button(bar,text='일시정지 / 재개',command=self.pause)
        self.pause_button.pack(side='left',padx=5)
        self.step_button = ttk.Button(bar,text='한 단계',command=self.step)
        self.step_button.pack(side='left')
        self.stop_button = ttk.Button(bar,text='중단',command=self.stop)
        self.stop_button.pack(side='left',padx=5)
        ttk.Label(self,text='먼저 칸을 클릭해 초기 퀸을 배치하세요. 같은 퀸 클릭: 삭제 / 같은 행 다른 칸: 이동\n'
                  '기존 퀸은 끝까지 고정합니다. 그 행은 건너뛰고 빈 행만 탐색합니다. 금지 칸·칸 점수는 적용하지 않습니다.',wraplength=950).pack(anchor='w',padx=14,pady=10)
        body = ttk.Frame(self)
        body.pack(fill='both',expand=True,padx=10)
        self.board = Board(body)
        self.board.pack(side='left',fill='both',expand=True)
        self.board.bind('<Button-1>',self.click)
        side = ttk.Frame(body,width=290,padding=10)
        side.pack(side='right',fill='y')
        side.pack_propagate(False)
        self.status = tk.StringVar(value='초기 퀸을 배치한 뒤 탐색하세요. 빈 보드로도 실행할 수 있습니다.')
        ttk.Label(side,textvariable=self.status,wraplength=265).pack(anchor='w',pady=10)
        self.stats = tk.StringVar()
        ttk.Label(side,textvariable=self.stats,wraplength=265).pack(anchor='w',pady=10)
        self.initial_text = tk.StringVar()
        ttk.Label(side,textvariable=self.initial_text,wraplength=265).pack(anchor='w',pady=10)
        nav = ttk.Frame(side)
        nav.pack(fill='x',pady=10)
        self.prev = ttk.Button(nav,text='◀ 이전 해',command=lambda:self.navigate(-1))
        self.prev.pack(side='left')
        self.next = ttk.Button(nav,text='다음 해 ▶',command=lambda:self.navigate(1))
        self.next.pack(side='left',padx=5)
        self.export_button = ttk.Button(side,text='조건을 만족한 해 CSV 저장',command=self.export)
        self.export_button.pack(fill='x',pady=5)
        ttk.Label(side,text='완료 후 초기 배치를 바꾸려면\n새 보드 또는 가져오기를 사용하세요.\n\n일반 정답 보기는 유사도를 최대화하지만,\n이 알고리즘은 초기 퀸을 반드시 보존합니다.',wraplength=265).pack(anchor='w',pady=16)
        self.board.show(self.n,self.initial)
        self.sync()

    # 함수 기능: 탐색 세션이 실행 중이거나 일시정지 상태인지 반환한다.
    def busy(self):
        return bool(self.session and self.session.state in ('running','paused'))

    # 함수 기능: 세션 상태에 따라 버튼 활성화와 고정 퀸·해 개수·탐색 통계를 갱신한다.
    def sync(self):
        busy = self.busy()
        self.start_button.configure(state='disabled' if busy else 'normal')
        self.pause_button.configure(state='normal' if busy else 'disabled')
        self.step_button.configure(state='normal' if self.session and self.session.state == 'paused' else 'disabled')
        self.stop_button.configure(state='normal' if busy else 'disabled')
        available = bool(self.session and self.session.solutions and self.session.state != 'running')
        for w in (self.prev,self.next,self.export_button): w.configure(state='normal' if available else 'disabled')
        self.initial_text.set('고정 초기 퀸:'+'\n'+(', '.join(f'{r+1}행 {c+1}열' for r,c in enumerate(self.initial) if c >= 0) or '없음'))
        if self.session:
            s = self.session.solver
            label = '전체 조건부 해' if self.session.state == 'completed' else '현재까지 찾은 해'
            self.stats.set(f'{label}: {s.count}개\n배치 검사: {s.attempts:,}\n고정 행 건너뛰기: {s.skips:,}회\n백트래킹: {s.backtracks:,}회\n계산 시간: {self.session.compute_seconds:.4f}초')
        else:
            self.stats.set('탐색 전 · 충돌 검사는 시작할 때 수행합니다.')

    # 함수 기능: 예약된 다음 탐색 콜백을 취소하고 예약 식별자를 비운다.
    def _cancel(self):
        if self.timer is not None:
            self.after_cancel(self.timer)
            self.timer = None

    # 함수 기능: 예약 실행을 취소하고 현재 탐색 세션을 중단한다.
    def shutdown(self):
        self._cancel()
        if self.session: self.session.stop()

    # 함수 기능: 진행 중이면 확인 후 탐색을 종료하고 선택한 N의 빈 초기 보드를 만든다.
    def reset(self):
        if self.busy() and not messagebox.askyesno('초기화','진행 중 탐색을 종료하고 지울까요?',parent=self): return
        self.shutdown()
        self.n = int(self.n_var.get())
        self.initial = [-1]*self.n
        self.session = None
        self.status.set('초기 퀸을 배치하세요.')
        self.board.show(self.n,self.initial)
        self.sync()
        self.host._sync()

    # 함수 기능: 중단된 플레이 보드의 퀸 위치와 크기를 가져온다. 금지 칸과 점수 조건은 가져오지 않는다.
    def import_board(self):
        game = self.host.play.game
        if not game:
            messagebox.showinfo('가져오기','플레이 탭에서 먼저 보드를 만드세요.',parent=self)
            return
        if self.host.play.busy():
            messagebox.showinfo('가져오기','플레이를 먼저 중단한 뒤 가져오세요. 퀸 배치는 유지됩니다.',parent=self)
            return
        if self.busy() and not messagebox.askyesno('가져오기','현재 탐색을 중단하고 가져올까요?',parent=self): return
        self.shutdown()
        self.n = game.puzzle.n
        self.n_var.set(str(self.n))
        self.initial = list(game.board)
        self.session = None
        self.board.show(self.n,self.initial)
        self.status.set('퀸 위치를 가져왔습니다. 금지 칸·점수 규칙은 가져오지 않습니다.')
        self.sync()
        self.host._sync()

    # 함수 기능: 탐색 시작 전에 클릭 좌표를 칸으로 바꾸어 해당 행의 퀸을 추가·삭제·이동한다.
    def click(self,event):
        if self.session is not None: return
        size = max(80,min(self.board.winfo_width(),self.board.winfo_height())-56)
        cell = size/self.n
        left,top = (self.board.winfo_width()-size)/2,(self.board.winfo_height()-size)/2
        row,col = int((event.y-top)//cell),int((event.x-left)//cell)
        if 0 <= row < self.n and 0 <= col < self.n:
            self.initial[row] = -1 if self.initial[row] == col else col
            self.board.show(self.n,self.initial)
            self.sync()

    # 함수 기능: 다른 작업과 보드 크기를 확인하고 SearchSession을 생성해 탐색 콜백을 예약한다.
    def start(self):
        if self.busy(): return
        if self.host.busy() or self.host.play.busy() or self.host.experiment_running:
            messagebox.showinfo('작업 진행 중','기본 탐색·플레이·실험을 먼저 종료하세요.',parent=self)
            return
        if int(self.n_var.get()) != self.n:
            messagebox.showinfo('N 변경','새 보드 / 초기화를 눌러 선택한 N을 적용하세요.',parent=self)
            return
        try: session = SearchSession(self.n,initial_board=self.initial)
        except ValueError as exc:
            messagebox.showerror('초기 배치 충돌',str(exc),parent=self)
            return
        self.session = session
        self.board.show(self.n,self.initial)
        self.status.set('기존 퀸을 고정하고 탐색 중')
        self.sync()
        self.host._sync()
        self.timer = self.after(1,self.tick)

    # 함수 기능: 탐색 이벤트의 보드를 그린 뒤 이벤트 종류와 행·열을 상태 문구로 표시한다.
    def display(self,event):
        if event.kind == 'done': return
        self.board.show(self.n,event.board,event)
        names = {'try':'배치 시도','reject':'충돌 → 가지치기','place':'배치','remove':'제거 → 백트래킹','solution':'조건부 해 발견','skip':'기존 퀸 있음 → 이 행 건너뛰기'}
        self.status.set(names[event.kind]+(f' · {event.row+1}행 {event.col+1}열' if event.row >= 0 else ''))

    # 함수 기능: 세션을 진행하고 빠른 모드에서는 약 8ms 단위로 묶어 처리한 뒤 완료 또는 다음 실행을 예약한다.
    def tick(self):
        self.timer = None
        if not self.session or self.session.state != 'running': return
        deadline = perf_counter()+.008
        while True:
            event = self.session.advance()
            if not self.fast.get() or self.session.state != 'running' or perf_counter() >= deadline: break
        self.display(event)
        if self.session.state == 'completed': self.finish()
        else:
            self.sync()
            self.timer = self.after(1 if self.fast.get() else 180,self.tick)

    # 함수 기능: 실행 중이면 세션과 예약을 멈추고, 일시정지 중이면 재개하여 다음 실행을 예약한다.
    def pause(self):
        if not self.busy(): return
        if self.session.state == 'running':
            self.session.pause()
            self._cancel()
            self.status.set('일시정지')
        else:
            self.session.resume()
            self.timer = self.after(1,self.tick)
        self.sync()

    # 함수 기능: 일시정지된 세션을 한 이벤트만 진행해 표시하고 완료 여부를 반영한다.
    def step(self):
        if not self.session or self.session.state != 'paused': return
        self.display(self.session.advance(single=True))
        if self.session.state == 'completed': self.finish()
        else: self.sync()

    # 함수 기능: 진행 중인 세션과 예약을 중단한 뒤 현재까지의 결과를 표시한다.
    def stop(self):
        if not self.busy(): return
        self.shutdown()
        self.finish()

    # 함수 기능: 현재 화면 배치와 가장 유사한 발견 해를 고르거나 완료·중단에 맞는 결과 문구를 표시한다.
    def finish(self):
        full = self.session.state == 'completed'
        if self.session.solutions:
            reference = self.board.board
            solution = closest_solution(self.session.solutions,reference)
            self.index = self.session.solutions.index(solution)
            self.show_solution()
        elif full:
            self.board.show(self.n,self.initial)
            self.status.set('완성 가능한 해가 없습니다. 기존 퀸 위치를 변경하세요.')
        else:
            self.status.set('중단 · 아직 해를 찾지 못했습니다. 해가 없다고 확정한 것은 아닙니다.')
        self.sync()
        self.host._sync()

    # 함수 기능: 선택한 해를 체스판에 그리고 전체 또는 부분 결과와 해 번호를 표시한다.
    def show_solution(self):
        self.board.show(self.n,self.session.solutions[self.index])
        label = '전체 조건부 해' if self.session.state == 'completed' else '부분 결과'
        self.status.set(f'{label} · {self.index+1}/{len(self.session.solutions)}번 해 · 초기 퀸 모두 유지')

    # 함수 기능: 발견 해 목록의 인덱스를 순환 이동하고 선택한 해를 표시한다.
    def navigate(self,delta):
        if self.session and self.session.solutions and self.session.state != 'running':
            self.index = (self.index+delta)%len(self.session.solutions)
            self.show_solution()

    # 함수 기능: 저장 경로를 선택받아 번호가 붙는 CSV에 상태·초기 배치·발견 해를 기록한다.
    def export(self):
        if not self.session or not self.session.solutions or self.session.state == 'running': return
        state = 'complete' if self.session.state == 'completed' else 'partial'
        path = filedialog.asksaveasfilename(parent=self,defaultextension='.csv',confirmoverwrite=False,initialfile=f'row_skip_N{self.n}_{state}.csv',filetypes=[('CSV','*.csv')])
        if not path: return
        try:
            with open_numbered_csv(path) as f:
                path = f.name
                writer = csv.writer(f)
                writer.writerow(['status','initial_columns_1based_0empty','solution_index']+[f'row_{r+1}_column' for r in range(self.n)])
                for i,s in enumerate(self.session.solutions):
                    writer.writerow([state,' '.join(str(c+1) for c in self.initial),i+1,*[c+1 for c in s]])
        except OSError as exc: messagebox.showerror('저장 실패',str(exc),parent=self)

    # 함수 기능: 탐색 중이면 종료를 확인한 뒤 세션을 정리하고 창을 닫아 부모의 참조와 버튼을 갱신한다.
    def close(self):
        if self.busy() and not messagebox.askyesno('닫기','진행 중 탐색을 종료하고 창을 닫을까요?',parent=self): return
        self.shutdown()
        self.host.row_window = None
        self.destroy()
        self.host._sync()
