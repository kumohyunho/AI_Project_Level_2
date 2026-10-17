"""혼합 체스말 전용 창. 퀸 플레이 탭과 별도의 상태를 가진다."""
import tkinter as tk
from tkinter import messagebox
from .play import PlayPanel
from .theme import banner


class MixedWindow(tk.Toplevel):
    def __init__(self, host):
        super().__init__(host)
        self.host = host
        self.title('혼합 체스말 · 점수 퍼즐')
        self.geometry('1240x880')
        self.minsize(1080, 780)
        banner(self, '혼합 체스말 퍼즐',
               '현재 말과 다음 말을 확인하고, 서로 공격하지 않는 칸에 배치하세요.', 'MIXED CHESS')
        self.panel = PlayPanel(self, host, mixed_only=True)
        self.panel.pack(fill='both', expand=True)
        self.protocol('WM_DELETE_WINDOW', self.close)
        self.bind('<F5>', lambda _event: self.panel.new_game())
        self.bind('<Escape>', lambda _event: self.panel.stop())

    def close(self):
        if self.panel.busy() and not messagebox.askyesno(
                '혼합 체스말 닫기',
                '진행 중인 혼합 체스를 종료하고 창을 닫을까요?\n'
                '이어하려면 취소 후 먼저 혼합 저장을 누르세요.', parent=self):
            return
        self.panel.shutdown()
        self.host.mixed_window = None
        self.destroy()
        self.host._sync()
