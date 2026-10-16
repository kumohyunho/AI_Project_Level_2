"""작은 창에서도 통계·결과 버튼이 잘리지 않도록 세로 스크롤 제공."""
import tkinter as tk
from tkinter import ttk

class ScrollFrame(ttk.Frame):
    def __init__(self,master,width=320):
        super().__init__(master,width=width)
        self.pack_propagate(False)
        canvas = tk.Canvas(self,width=width-20,background='#f4f6fa',highlightthickness=0)
        scrollbar = ttk.Scrollbar(self,orient='vertical',command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side='right',fill='y')
        canvas.pack(side='left',fill='both',expand=True)
        self.content = ttk.Frame(canvas,padding=(12,5))
        window = canvas.create_window(0,0,window=self.content,anchor='nw')
        self.content.bind('<Configure>',lambda _e:canvas.configure(scrollregion=canvas.bbox('all')))
        canvas.bind('<Configure>',lambda e:canvas.itemconfigure(window,width=e.width))
