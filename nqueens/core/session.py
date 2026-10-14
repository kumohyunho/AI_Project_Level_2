"""GUI와 분리된 탐색 상태 및 계산 시간. 한 이벤트씩 진행해 취소 가능."""
from time import perf_counter
from .solver import Solver
from .row_skip import RowSkipSolver
from .row_column_skip import RowColumnSkipSolver

class SearchSession:
    def __init__(self, n, initial_board=None, algorithm=None):
        mode = algorithm or ('standard' if initial_board is None else 'row_skip')
        if mode not in ('standard', 'row_skip', 'row_column_skip'):
            raise ValueError('지원하지 않는 알고리즘입니다.')
        solver_type = {'standard': Solver, 'row_skip': RowSkipSolver, 'row_column_skip': RowColumnSkipSolver}[mode]
        self.solver = solver_type(n, [-1]*n if initial_board is None else initial_board)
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
