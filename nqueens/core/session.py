# 파일 역할: 탐색 반복자, 진행 상태, 발견한 해와 누적 계산 시간을 관리한다.
"""GUI와 분리된 탐색 상태 및 계산 시간. 한 이벤트씩 진행해 취소 가능."""
from time import perf_counter
from .registry import make_solver

# 클래스 역할: GUI와 독립적으로 탐색기의 실행·일시정지·중단 및 발견 해 목록을 관리한다.
class SearchSession:
    # 함수 기능: 알고리즘 기본값을 결정하고 탐색기·반복자·상태·해 목록·시간 통계를 초기화한다.
    def __init__(self, n, initial_board=None, algorithm=None):
        mode = algorithm or ('standard' if initial_board is None else 'row_skip')
        self.solver = make_solver(mode,n,initial_board)
        self.iterator = self.solver.steps()
        self.state = 'running'
        self.solutions = []
        self.compute_seconds = 0.0
        self.last = None

    # 함수 기능: 실행 중인 탐색을 일시정지 상태로 바꾸되 반복자의 실행 위치는 보존한다.
    def pause(self):
        if self.state == 'running':
            self.state = 'paused'

    # 함수 기능: 일시정지된 세션을 실행 상태로 바꾸어 다음 이벤트부터 이어갈 수 있게 한다.
    def resume(self):
        if self.state == 'paused':
            self.state = 'running'

    # 함수 기능: 실행 또는 일시정지 중인 반복자를 닫고 중단 상태로 바꾸며 이미 발견한 해는 유지한다.
    def stop(self):
        if self.state in ('running', 'paused'):
            self.iterator.close()
            self.state = 'stopped'

    # 함수 기능: 실행 중 또는 일시정지의 한 단계 요청에서 다음 이벤트를 가져와 해·완료 상태와 계산 시간을 갱신한다.
    def advance(self, single=False):
        if self.state != 'running' and not (single and self.state == 'paused'):
            return None
        start = perf_counter()
        try:
            event = next(self.iterator)
            self.last = event
            if event.kind == 'solution':
                self.solutions.append(event.board)
            if event.kind == 'done':
                self.state = 'completed'
            return event
        finally:
            self.compute_seconds += perf_counter() - start
