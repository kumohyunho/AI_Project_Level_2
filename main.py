# 파일 역할: 프로그램 진입점: Tk 환경을 확인하고 메인 창의 이벤트 루프를 실행한다.
"""프로젝트 폴더에서 python main.py 또는 VS Code F5로 실행."""
import sys


# 함수 기능: GUI 모듈과 Tk 초기화 오류를 안내하고, 정상 실행 시 메인 이벤트 루프 종료 후 0을 반환한다.
def main():
    try:
        from nqueens.ui.app import App
    except ImportError as exc:
        print(f'GUI 모듈을 불러올 수 없습니다: {exc}\n'
              'Python 설치 시 Tcl/Tk 구성 요소를 포함하세요. tkinter는 pip로 설치하지 않습니다.', file=sys.stderr)
        return 1
    import tkinter as tk
    try:
        app = App()
    except tk.TclError as exc:
        print(f'GUI를 시작할 수 없습니다: {exc}\n'
              '그래픽 화면이 있는 로컬 PC에서 실행하고 python -m tkinter로 설치를 확인하세요.', file=sys.stderr)
        return 1
    app.mainloop()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
