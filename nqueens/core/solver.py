"""행별 DFS 백트래킹. UI, 파일, 시간 측정에 의존하지 않는 탐색기."""
from dataclasses import dataclass
from collections.abc import Iterator

MIN_N = 1
MAX_N = 12

@dataclass(frozen=True)
class Step:
    kind: str
    board: tuple[int, ...]
    row: int = -1
    col: int = -1

class Solver:
    def __init__(self, n: int):
        if isinstance(n, bool) or not isinstance(n, int) or not MIN_N <= n <= MAX_N:
            raise ValueError(f'N은 {MIN_N}~{MAX_N} 사이 정수여야 합니다.')
        self.n = n
        self.attempts = 0
        self.placements = 0
        self.backtracks = 0
        self.count = 0
        self.complete = False
        self._used = False

    def steps(self) -> Iterator[Step]:
        if self._used:
            raise RuntimeError('탐색기는 한 번만 실행할 수 있습니다.')
        self._used = True
        board = [-1] * self.n
        columns, rising, falling = set(), set(), set()

        def visit(row):
            if row == self.n:
                self.count += 1
                yield Step('solution', tuple(board))
                return
            for col in range(self.n):
                self.attempts += 1
                yield Step('try', tuple(board), row, col)
                if col in columns or row + col in rising or row - col in falling:
                    yield Step('reject', tuple(board), row, col)
                    continue
                board[row] = col
                columns.add(col)
                rising.add(row + col)
                falling.add(row - col)
                self.placements += 1
                yield Step('place', tuple(board), row, col)
                yield from visit(row + 1)
                columns.remove(col)
                rising.remove(row + col)
                falling.remove(row - col)
                board[row] = -1
                self.backtracks += 1
                yield Step('remove', tuple(board), row, col)

        yield from visit(0)
        self.complete = True
        yield Step('done', tuple(board))


def valid_solution(board):
    n = len(board)
    return (n > 0 and all(isinstance(c, int) and 0 <= c < n for c in board)
            and len(set(board)) == n
            and len({r + c for r, c in enumerate(board)}) == n
            and len({r - c for r, c in enumerate(board)}) == n)
