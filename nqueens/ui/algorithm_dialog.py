"""탐색 알고리즘을 선택하고 적용하는 팝업."""
import tkinter as tk
from tkinter import ttk
from ..core.registry import ALGORITHMS

DETAILS = {
    'standard': '행과 열의 칸을 하나씩 확인하는 기본 탐색',
    'row_skip': '퀸을 놓은 행의 나머지 칸 생략',
    'row_column_skip': '점유 행과 이미 사용한 열 생략',
    'diagonal_skip': '행·열·대각선의 공격 칸을 후보에서 제외',
    'min_conflicts': '충돌 수를 줄이며 해 하나 탐색 · 모든 해 탐색 불가',
    'mrv': '안전한 후보가 가장 적은 행부터 선택',
    'bitmask': '비트 연산으로 열·대각선 후보 계산',
}


class AlgorithmDialog(tk.Toplevel):
    def __init__(self, host):
        super().__init__(host)
        self.host = host
        self.title('탐색 알고리즘 선택')
        self.resizable(False, False)
        self.transient(host)
        self.choice = tk.StringVar(value=host.algorithm.get())
        content = ttk.Frame(self, padding=20)
        content.pack(fill='both', expand=True)
        ttk.Label(content, text='탐색 알고리즘 선택', style='Section.TLabel').pack(anchor='w')
        ttk.Label(content, text='알고리즘을 고른 뒤 선택 적용을 누르세요.', style='Muted.TLabel').pack(anchor='w', pady=(6, 12))
        self.buttons = []
        for key, (label, _) in ALGORITHMS.items():
            row = ttk.Frame(content)
            row.pack(fill='x', pady=3)
            button = ttk.Radiobutton(row, text=label, value=key, variable=self.choice,
                                     style='Algorithm.TRadiobutton')
            button.pack(fill='x')
            self.buttons.append(button)
            ttk.Label(row, text=DETAILS[key], style='Muted.TLabel').pack(anchor='w', padx=12, pady=(3, 1))
        actions = ttk.Frame(content)
        actions.pack(fill='x', pady=(14, 0))
        ttk.Button(actions, text='선택 적용', style='Primary.TButton', command=self.apply).pack(side='right')
        ttk.Button(actions, text='취소', command=self.close).pack(side='right', padx=8)
        self.protocol('WM_DELETE_WINDOW', self.close)
        self.bind('<Escape>', lambda _e: self.close())
        self.bind('<Return>', lambda _e: self.apply())
        self.update_idletasks()
        x = max(0, host.winfo_rootx()+(host.winfo_width()-self.winfo_reqwidth())//2)
        y = max(0, host.winfo_rooty()+(host.winfo_height()-self.winfo_reqheight())//2)
        self.geometry(f'+{x}+{y}')
        self.grab_set()
        self.buttons[list(ALGORITHMS).index(host.algorithm.get())].focus_set()

    def apply(self):
        if self.host.busy():
            return
        selected = self.choice.get()
        if selected != self.host.algorithm.get():
            self.host.algorithm.set(selected)
            self.host._algorithm_changed()
        self.close()

    def close(self):
        self.grab_release()
        self.host.algorithm_popup = None
        self.destroy()
        self.host.algorithm_select.focus_set()
