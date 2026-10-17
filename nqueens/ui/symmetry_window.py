"""발견한 해의 대칭 그룹을 독립된 보드에서 열람한다."""
import csv
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from .board import Board
from ..core.symmetry import symmetry_key,transforms

class SymmetryWindow(tk.Toplevel):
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

    def select(self,_event=None):
        if not self.table.selection():return
        self.member = 0
        self.show()

    def navigate(self,delta):
        if not self.table.selection():return
        key = self.keys[int(self.table.selection()[0])]
        self.member = (self.member+delta)%len(self.groups[key]);self.show()

    def show(self):
        idx = int(self.table.selection()[0]);members = self.groups[self.keys[idx]]
        board = members[self.member]
        self.board.show(len(board),board)
        self.detail.set(f'그룹 {idx+1} · {self.member+1}/{len(members)}')

    def export(self):
        if not self.keys:return
        path=filedialog.asksaveasfilename(parent=self,defaultextension='.csv',initialfile='symmetry_groups.csv',filetypes=[('CSV','*.csv')])
        if not path:return
        try:
            with open(path,'w',newline='',encoding='utf-8-sig') as f:
                w=csv.writer(f);w.writerow(['group','member','found_group_size','full_orbit_size','columns_1based'])
                for i,key in enumerate(self.keys,1):
                    for j,b in enumerate(self.groups[key],1):w.writerow([i,j,len(self.groups[key]),len(transforms(key)),' '.join(str(c+1) for c in b)])
        except OSError as exc:messagebox.showerror('저장 실패',str(exc),parent=self)

    def close(self):
        self.closed=True
        if self.pending is not None:self.after_cancel(self.pending)
        self.destroy()
