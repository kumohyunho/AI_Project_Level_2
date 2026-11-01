# 파일 역할: 탐색 보드와 이벤트 강조색 및 충돌선을 Canvas에 표시한다.
import tkinter as tk

# 클래스 역할: 보드 크기·퀸 배치·현재 이벤트를 보관하는 공통 탐색 표시 Canvas이다.
class Board(tk.Canvas):
    # 함수 기능: 기본 8×8 빈 보드와 Canvas를 준비하고 크기 변경 시 다시 그리도록 연결한다.
    def __init__(self, master):
        super().__init__(master, background='#f5f8fc', highlightthickness=0,
                         width=560, height=560)
        self.n = 8
        self.board = (-1,) * 8
        self.event = None
        self.bind('<Configure>', lambda _e: self.redraw())

    # 함수 기능: 보드 크기와 배치 스냅샷·이벤트를 저장한 후 화면을 다시 그린다.
    def show(self, n, board=None, event=None):
        self.n = n
        self.board = tuple(board) if board is not None else (-1,) * n
        self.event = event
        self.redraw()

    # 함수 기능: 창 크기에 맞춰 격자·좌표·퀸·이벤트 강조색을 그리고 이벤트의 충돌 관계를 빨간 점선으로 표시한다.
    def redraw(self):
        self.delete('all')
        size = max(80, min(self.winfo_width(), self.winfo_height()) - 56)
        cell = size / self.n
        left = (self.winfo_width() - size) / 2
        top = (self.winfo_height() - size) / 2
        for r in range(self.n):
            for c in range(self.n):
                x, y = left + c * cell, top + r * cell
                color = '#e9f0f8' if (r + c) % 2 == 0 else '#a8bdd6'
                if self.event and self.event.kind in ('select_row', 'dead_end') and r == self.event.row:
                    color = '#b9dfd2' if self.event.kind == 'select_row' else '#ed9292'
                if self.event and (r, c) == (self.event.row, self.event.col):
                    color = {'try': '#f8ce69', 'reject': '#ed9292',
                             'place': '#88d2ba', 'remove': '#c5aff0', 'skip': '#8dd9ec', 'occupied': '#efb778', 'select_conflict': '#ed9292', 'move': '#88d2ba'}.get(self.event.kind, color)
                self.create_rectangle(x, y, x + cell, y + cell, fill=color, outline='white')
                if self.board[r] == c:
                    self.create_oval(x + cell*.18, y + cell*.18, x + cell*.82,
                                     y + cell*.82, fill='#233c64', outline='')
                    self.create_text(x + cell/2, y + cell/2, text='Q', fill='white',
                                     font=('Arial', max(10, int(cell*.32)), 'bold'))
            self.create_text(left - 16, top + (r+.5)*cell, text=str(r+1), fill='#334155', font=('Arial', 11, 'bold'))
            self.create_text(left + (r+.5)*cell, top - 16, text=str(r+1), fill='#334155', font=('Arial', 11, 'bold'))

        if self.event:
            from .conflict_display import conflict_segments
            for row, col, r, c in conflict_segments(self.event):
                self.create_line(left+(col+.5)*cell, top+(row+.5)*cell,
                                 left+(c+.5)*cell, top+(r+.5)*cell,
                                 fill='#dc2626', width=3, dash=(5,3))
