"""GUI와 성능 비교에서 사용하는 알고리즘 목록."""
from .solver import Solver
from .row_skip import RowSkipSolver
from .row_column_skip import RowColumnSkipSolver
from .diagonal_skip import DiagonalSkipSolver
from .min_conflicts import MinConflictsSolver
from .mrv import MRVSolver
from .bitmask import BitmaskSolver

ALGORITHMS = {
    'standard': ('기존', Solver),
    'row_skip': ('행 생략', RowSkipSolver),
    'row_column_skip': ('행·열 생략', RowColumnSkipSolver),
    'diagonal_skip': ('행·열·대각선 생략', DiagonalSkipSolver),
    'min_conflicts': ('최소 충돌 탐색', MinConflictsSolver),
    'mrv': ('최소 후보 행 우선 (MRV)', MRVSolver),
    'bitmask': ('비트마스크 백트래킹', BitmaskSolver),
}


def make_solver(mode,n,initial_board=None):
    if mode not in ALGORITHMS: raise ValueError('지원하지 않는 알고리즘입니다.')
    return ALGORITHMS[mode][1](n,[-1]*n if initial_board is None else initial_board)
