# 파일 역할: 작은 창에서 통계와 조작 버튼을 세로 스크롤로 볼 수 있게 한다.
"""작은 창에서도 통계·결과 버튼이 잘리지 않도록 세로 스크롤 제공."""
import tkinter as tk
from tkinter import ttk

# 클래스 역할: Canvas 안에 내용 프레임을 배치하고 해당 영역의 마우스 휠만 처리하는 스크롤 컨테이너이다.
class ScrollFrame(ttk.Frame):
    # 함수 기능: 스크롤바와 내용 프레임, 크기 동기화, 운영체제별 휠 입력 및 파괴 시 정리 콜백을 연결한다.
    def __init__(self,master,width=320):
        super().__init__(master,width=width)
        self.pack_propagate(False)
        self.canvas = canvas = tk.Canvas(self,width=width-20,background='#ffffff',highlightthickness=1,highlightbackground='#dce5f0')
        scrollbar = ttk.Scrollbar(self,orient='vertical',command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side='right',fill='y')
        canvas.pack(side='left',fill='both',expand=True)
        self.content = ttk.Frame(canvas,padding=(14,12))
        window = canvas.create_window(0,0,window=self.content,anchor='nw')
        self.content.bind('<Configure>',lambda _e:canvas.configure(scrollregion=canvas.bbox('all')))
        canvas.bind('<Configure>',lambda e:canvas.itemconfigure(window,width=e.width))

        self._wheel_remainder = 0.0
        self._window_system = self.tk.call('tk', 'windowingsystem')
        self._wheel_host = self.winfo_toplevel()
        self._wheel_bindings = {
            sequence: self._wheel_host.bind(sequence, self._on_mousewheel, add='+')
            for sequence in ('<MouseWheel>', '<Button-4>', '<Button-5>')
        }
        self.bind('<Destroy>', self._cleanup_wheel, add='+')

    # 함수 기능: 포인터가 이 패널 위에 있을 때만 휠 입력을 스크롤 단위로 변환한다. 작은 입력은 누적하고 다른 패널은 움직이지 않는다.
    def _on_mousewheel(self, event):
        # 최상위 창 바인딩은 내부 라벨과 버튼에서 발생한 휠 이벤트도 받는다.
        # 포인터 위치로 대상 패널을 구분하여 숨겨진 페이지나 다른 패널은 움직이지 않게 한다.
        target = self.winfo_containing(event.x_root, event.y_root)
        while target is not None and target is not self:
            target = getattr(target, 'master', None)
        if target is None or getattr(event, 'state', 0) & 1:
            return
        first, last = self.canvas.yview()
        if last-first >= 0.999999:
            self._wheel_remainder = 0.0
            return
        number = getattr(event, 'num', None)
        if number in (4, 5):
            steps = -1 if number == 4 else 1
        else:
            delta = getattr(event, 'delta', 0)
            if not delta:
                return
            amount = -delta if self._window_system == 'aqua' else -delta/120.0
            if amount*self._wheel_remainder < 0:
                self._wheel_remainder = 0.0
            self._wheel_remainder += amount
            steps = int(self._wheel_remainder)
            self._wheel_remainder -= steps
        if steps:
            self.canvas.yview_scroll(steps, 'units')
        return 'break'

    # 함수 기능: 자신이 파괴될 때 최상위 창에 등록했던 휠 이벤트 바인딩을 해제한다.
    def _cleanup_wheel(self, event):
        if event.widget is not self:
            return
        for sequence, binding in self._wheel_bindings.items():
            try:
                self._wheel_host.unbind(sequence, binding)
            except tk.TclError:
                pass
        self._wheel_bindings.clear()
