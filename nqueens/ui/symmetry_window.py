# 파일 역할: 발견 해를 대칭 그룹으로 분류하여 열람하고 CSV로 저장한다.
"""발견한 해의 대칭 그룹을 독립된 보드에서 열람한다."""
import csv
from .csv_files import open_numbered_csv
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from .board import Board
from ..core.symmetry import symmetry_key,transforms

# 클래스 역할: 원래 해 목록을 보존하면서 대칭 그룹과 그룹별 정답을 별도 보드에 표시하는 창이다.
class SymmetryWindow(tk.Toplevel):
    # 함수 기능: 해 목록과 완료·초기 조건을 저장하고 그룹 표·보드·이동·내보내기 UI를 만든 뒤 분류 작업을 예약한다.
    def __init__(self,host,solutions,complete,initial):
        super().__init__(host)
        self.title('회전·반사 대칭 해 묶어 보기')
        self.geometry('960x700')
        self.solutions = tuple(solutions)
        self.complete = complete
        self.initial = initial
        self.groups = {}
        self.keys = []
        self.index = self.member = 0
        self.pending = None
        self.closed = False
        self.protocol('WM_DELETE_WINDOW',self.close)
        self.status = tk.StringVar(value='대칭 그룹 계산 중')
        ttk.Label(self,textvariable=self.status,wraplength=900,padding=10).pack(fill='x')
        body = ttk.Frame(self);body.pack(fill='both',expand=True)
        side = ttk.Frame(body);side.pack(side='left',fill='y',padx=10)
        self.table = ttk.Treeview(side,columns=('group','members','orbit'),show='headings',height=18)
        for k,t in zip(('group','members','orbit'),('그룹','발견 해 수','전체 대칭 수')):
            self.table.heading(k,text=t);self.table.column(k,width=95,anchor='center')
        bar = ttk.Scrollbar(side,command=self.table.yview)
        self.table.configure(yscrollcommand=bar.set)
        self.table.pack(side='left',fill='y');bar.pack(side='right',fill='y')
        self.table.bind('<<TreeviewSelect>>',self.select)
        self.board = Board(body);self.board.pack(side='left',fill='both',expand=True)
        controls = ttk.Frame(self,padding=10);controls.pack(fill='x')
        ttk.Button(controls,text='◀ 그룹 내 이전 해',command=lambda:self.navigate(-1)).pack(side='left')
        ttk.Button(controls,text='그룹 내 다음 해 ▶',command=lambda:self.navigate(1)).pack(side='left',padx=8)
        self.detail = tk.StringVar()
        ttk.Label(controls,textvariable=self.detail).pack(side='left',padx=8)
        self.export_button = ttk.Button(controls,text='그룹 CSV 저장',command=self.export,state='disabled')
        self.export_button.pack(side='right')
        self.pending = self.after(1,self.build)

    # 함수 기능: 한 번에 최대 150개 해를 그룹으로 묶고 완료 시 그룹별 발견 해 수와 대칭 수를 표시한다.
    def build(self):
        self.pending = None
        if self.closed:return
        end = min(self.index+150,len(self.solutions))
        for board in self.solutions[self.index:end]:
            self.groups.setdefault(symmetry_key(board),[]).append(board)
        self.index = end
        if end < len(self.solutions):
            self.status.set(f'대칭 그룹 계산 중 {end:,}/{len(self.solutions):,}')
            self.pending = self.after(1,self.build)
            return
        self.keys = list(self.groups)
        for i,key in enumerate(self.keys):
            self.table.insert('','end',iid=str(i),values=(i+1,len(self.groups[key]),len(transforms(key))))
        qualifier = '전체 빈 보드의 기본 해' if self.complete and not any(c>=0 for c in self.initial) else '발견한 해 범위의 그룹 (전체 기본 해 수 아님)'
        self.status.set(f'발견 해 {len(self.solutions):,}개 → {len(self.groups):,}그룹 · {qualifier}\n회전·반사는 그룹 분류용입니다. 고정 퀸 조건을 만족한 원래 해만 표시합니다.')
        if self.keys:
            self.table.selection_set('0');self.select()
            self.export_button.configure(state='normal')

    # 함수 기능: 선택된 그룹의 첫 정답으로 이동하여 표시한다.
    def select(self,_event=None):
        if not self.table.selection():return
        self.member = 0
        self.show()

    # 함수 기능: 선택 그룹 안의 정답을 앞뒤로 순환 이동한다.
    def navigate(self,delta):
        if not self.table.selection():return
        key = self.keys[int(self.table.selection()[0])]
        self.member = (self.member+delta)%len(self.groups[key]);self.show()

    # 함수 기능: 현재 그룹의 선택 정답을 보드에 표시하고 그룹·정답 번호를 갱신한다.
    def show(self):
        idx = int(self.table.selection()[0]);members = self.groups[self.keys[idx]]
        board = members[self.member]
        self.board.show(len(board),board)
        self.detail.set(f'그룹 {idx+1} · {self.member+1}/{len(members)}')

    # 함수 기능: 그룹 번호·구성원 번호·발견 그룹 크기·전체 대칭 수·1기반 열 좌표를 CSV로 저장한다.
    def export(self):
        if not self.keys:return
        path=filedialog.asksaveasfilename(parent=self,defaultextension='.csv',confirmoverwrite=False,initialfile='symmetry_groups.csv',filetypes=[('CSV','*.csv')])
        if not path:return
        try:
            with open_numbered_csv(path) as f:
                path = f.name
                w=csv.writer(f);w.writerow(['group','member','found_group_size','full_orbit_size','columns_1based'])
                for i,key in enumerate(self.keys,1):
                    for j,b in enumerate(self.groups[key],1):w.writerow([i,j,len(self.groups[key]),len(transforms(key)),' '.join(str(c+1) for c in b)])
        except OSError as exc:messagebox.showerror('저장 실패',str(exc),parent=self)

    # 함수 기능: 진행 중인 그룹 분류 예약을 취소하고 창을 닫는다.
    def close(self):
        self.closed=True
        if self.pending is not None:self.after_cancel(self.pending)
        self.destroy()
