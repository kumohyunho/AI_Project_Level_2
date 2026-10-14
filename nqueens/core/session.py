"""GUI와 분리된 탐색 상태 및 계산 시간. 한 이벤트씩 진행해 취소 가능."""
from time import perf_counter
from .solver import Solver

class SearchSession:
    def __init__(self, n):
        self.solver = Solver(n)
        self.iterator = self.solver.steps()
        self.state = 'running'
        self.solutions = []
        self.compute_seconds = 0.0
        self.last = None

    def pause(self):
        if self.state == 'running':
            self.state = 'paused'

    def resume(self):
        if self.state == 'paused':
            self.state = 'running'

    def stop(self):
        if self.state in ('running', 'paused'):
            self.iterator.close()
            self.state = 'stopped'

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
