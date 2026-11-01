# 파일 역할: 상단 이동 버튼에 연결되는 여러 화면을 하나씩 표시한다.
"""상단 메뉴만 사용하는 화면 컨테이너. 별도의 회색 탭을 만들지 않는다."""
from tkinter import ttk


# 클래스 역할: 별도 탭 표시 없이 등록된 페이지 중 선택한 페이지만 보이게 하는 컨테이너이다.
class PageStack(ttk.Frame):
    # 함수 기능: 페이지 사전과 현재 선택을 초기화하고 화면이 컨테이너 크기에 맞게 늘어나도록 설정한다.
    def __init__(self, master):
        super().__init__(master)
        self.pages = {}
        self.current = ''
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

    # 함수 기능: 페이지를 등록하고 첫 페이지이면 즉시 선택한다.
    def add(self, page):
        self.pages[str(page)] = page
        if not self.current:
            self.select(page)

    # 함수 기능: 인수가 없으면 현재 페이지 키를 반환하고, 페이지를 받으면 기존 화면을 숨긴 뒤 새 화면과 변경 이벤트를 표시한다.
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

    # 함수 기능: 등록된 페이지 키들을 튜플로 반환한다. GUI 테스트에서 화면 구성 확인에 사용한다.
    def tabs(self):
        return tuple(self.pages)
