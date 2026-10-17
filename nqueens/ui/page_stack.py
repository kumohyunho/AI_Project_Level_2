"""상단 메뉴만 사용하는 화면 컨테이너. 별도의 회색 탭을 만들지 않는다."""
from tkinter import ttk


class PageStack(ttk.Frame):
    def __init__(self, master):
        super().__init__(master)
        self.pages = {}
        self.current = ''
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

    def add(self, page, **_options):
        self.pages[str(page)] = page
        if not self.current:
            self.select(page)

    def select(self, page=None):
        if page is None:
            return self.current
        key = str(page)
        if key not in self.pages:
            raise ValueError('등록되지 않은 화면입니다.')
        if self.current == key:
            return self.current
        if self.current:
            self.pages[self.current].grid_remove()
        self.pages[key].grid(row=0, column=0, sticky='nsew')
        self.current = key
        self.event_generate('<<PageChanged>>')
        return self.current

    def tabs(self):
        return tuple(self.pages)
