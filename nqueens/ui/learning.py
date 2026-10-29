"""독립적인 학습 창: 기록 재생, 동기 단계 비교, 반복 실험."""
import tkinter as tk
from tkinter import ttk, messagebox
from time import perf_counter
from .board import Board
from ..core.registry import ALGORITHMS, make_solver
from ..core.min_conflicts import MinConflictsSolver


def conflicts(board, row, col):
    return [(r, c, '행' if r == row else '열' if c == col else '대각선')
            for r, c in enumerate(board) if c >= 0 and (r, c) != (row, col)
            and (r == row or c == col or abs(r-row) == abs(c-col))]


class Replay(tk.Toplevel):
    def __init__(self, host):
        super().__init__(host)
        self.title('탐색 기록 되감기 · 기록 재생은 실제 탐색에 영향 없음')
        self.events = list(getattr(host, 'history', []))
        self.board = Board(self); self.board.pack(fill='both', expand=True)
        self.label = ttk.Label(self); self.label.pack()
        self.index = 0; self.playing = False
        bar = ttk.Frame(self); bar.pack()
        for label, command in [('처음', lambda: self.show(0)), ('이전', lambda: self.show(self.index-1)), ('다음', lambda: self.show(self.index+1)), ('재생/멈춤', self.toggle)]:
            ttk.Button(bar, text=label, command=command).pack(side='left')
        self.show(0)
    def show(self, index):
        if not self.events:
            self.label.config(text='기록 없음: 먼저 탐색을 실행하세요.'); return
        self.index = max(0, min(index, len(self.events)-1))
        e = self.events[self.index]; self.board.show(len(e.board), e.board, e)
        self.label.config(text=f'최근 기록 {self.index+1}/{len(self.events)} · {e.kind} · 최대 20,000단계')
    def toggle(self):
        self.playing = not self.playing
        if self.playing: self.tick()
    def tick(self):
        if not self.winfo_exists() or not self.playing: return
        if self.index >= len(self.events)-1: self.playing = False; return
        self.show(self.index+1); self.after(100, self.tick)


class SideBySide(tk.Toplevel):
    def __init__(self, host):
        super().__init__(host); self.title('알고리즘 나란히 실행 · 이벤트 단위 비교 (성능 측정 아님)')
        self.geometry('1100x650'); self.running = False; self.streams = []
        self.initial = tuple(host.initial_board); self.keys = list(ALGORITHMS)
        bar = ttk.Frame(self); bar.pack(fill='x'); self.choices = []
        for default in (0, 6):
            cb = ttk.Combobox(bar, state='readonly', values=[ALGORITHMS[k][0] for k in self.keys], width=27)
            cb.current(default); cb.pack(side='left'); self.choices.append(cb)
        ttk.Button(bar, text='새 실행', command=self.start).pack(side='left')
        ttk.Button(bar, text='멈춤/재개', command=self.toggle).pack(side='left')
        ttk.Button(bar, text='한 단계', command=self.single).pack(side='left')
        body = ttk.Frame(self); body.pack(fill='both', expand=True)
        self.boards=[]; self.labels=[]; self.counts=[0,0]
        for i in range(2):
            pane=ttk.Frame(body); pane.pack(side='left', fill='both', expand=True)
            b=Board(pane); b.pack(fill='both', expand=True); b.show(len(self.initial),self.initial); self.boards.append(b)
            label=ttk.Label(pane); label.pack(); self.labels.append(label)
        self.after(80,self.tick)
    def start(self):
        self.streams=[make_solver(self.keys[c.current()],len(self.initial),self.initial).steps() for c in self.choices]
        self.counts=[0,0]; self.running=True
    def toggle(self): self.running=not self.running
    def single(self):
        self.running=False; self.advance()
    def advance(self):
        for i, stream in enumerate(self.streams):
            if stream is None: continue
            e=next(stream,None)
            if e is None: self.streams[i]=None; continue
            self.boards[i].show(len(e.board),e.board,e)
            self.counts[i]+= e.kind=='solution'
            self.labels[i].config(text=f'{e.kind} · 발견 {self.counts[i]}개')
            if e.kind=='done': self.streams[i]=None
    def tick(self):
        if not self.winfo_exists(): return
        if self.running: self.advance()
        self.after(80,self.tick)


class SuccessAnalysis(tk.Toplevel):
    def __init__(self, host):
        super().__init__(host); self.title('최소 충돌 성공률 분석')
        ttk.Label(self, text='분석 대상 알고리즘: 최소 충돌 탐색 (Min-Conflicts)', font=('', 12, 'bold')).pack(anchor='w', padx=12, pady=(12, 4))
        ttk.Label(self, text='무작위 재시작으로 해 하나를 찾는 알고리즘의 성공률입니다.').pack(anchor='w', padx=12, pady=(0, 8))
        self.running=False; self.iterator=None; self.results=[]
        bar=ttk.Frame(self); bar.pack()
        ttk.Label(bar,text='N (4~12)').pack(side='left')
        self.n=tk.IntVar(value=8); ttk.Spinbox(bar,from_=4,to=12,textvariable=self.n,width=5).pack(side='left')
        ttk.Label(bar,text='반복 (1~100)').pack(side='left')
        self.repeats=tk.IntVar(value=20); ttk.Spinbox(bar,from_=1,to=100,textvariable=self.repeats,width=5).pack(side='left')
        ttk.Button(bar,text='시작',command=self.start).pack(side='left')
        ttk.Button(bar,text='중단',command=self.stop).pack(side='left')
        self.text=tk.Text(self,width=85,height=22); self.text.pack(fill='both',expand=True)
        self.after(10,self.tick)
    def start(self):
        if self.running: return
        try:
            self.size=self.n.get(); self.total=self.repeats.get()
            if not 4<=self.size<=12 or not 1<=self.total<=100: raise ValueError()
        except (ValueError,tk.TclError): messagebox.showerror('입력 오류','N 4~12, 반복 1~100',parent=self); return
        self.results=[]; self.iterator=None; self.running=True
        self.text.delete('1.0','end'); self.text.insert('end','시드 0부터 순서대로 · 각 시드 최대 20회 시도, 회당 100×N 이동\n시간은 이벤트 계산만 포함 · 실패는 해 없음의 증명이 아닙니다.\n')
    def stop(self):
        if self.iterator: self.iterator.close()
        self.iterator=None; self.running=False
    def tick(self):
        if not self.winfo_exists(): return
        deadline=perf_counter()+.008
        while self.running and perf_counter()<deadline:
            if self.iterator is None:
                self.solver=MinConflictsSolver(self.size,seed=len(self.results)); self.iterator=self.solver.steps(); self.seconds=0
            start=perf_counter(); e=next(self.iterator,None); self.seconds+=perf_counter()-start
            if e is None or e.kind=='done':
                self.results.append((self.solver.outcome=='solved',self.solver.moves,self.seconds))
                success=sum(r[0] for r in self.results); count=len(self.results)
                self.text.insert('end',f'시드 {count-1}: {self.solver.outcome}, 이동 {self.solver.moves}, {self.seconds:.6f}초\n완료 {count}/{self.total} · 성공률 {success/count:.1%} · 평균 이동 {sum(r[1] for r in self.results)/count:.1f} · 평균 시간 {sum(r[2] for r in self.results)/count:.6f}초\n')
                self.text.see('end'); self.iterator=None
                if count>=self.total: self.running=False
        self.after(10,self.tick)
