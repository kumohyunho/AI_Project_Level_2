"""기존 알고리즘: 행 우선으로 모든 칸을 순서대로 확인하는 DFS 백트래킹."""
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
    def __init__(self, n: int, initial_board=None):
        if isinstance(n, bool) or not isinstance(n, int) or not MIN_N <= n <= MAX_N:
            raise ValueError(f'N은 {MIN_N}~{MAX_N} 사이 정수여야 합니다.')
        initial_board = [-1] * n if initial_board is None else initial_board
        if len(initial_board) != n or any(type(c) is not int or not -1 <= c < n for c in initial_board):
            raise ValueError('각 행은 빈 칸(-1) 또는 유효한 열 번호여야 합니다.')
        fixed = [(r,c) for r,c in enumerate(initial_board) if c >= 0]
        for i,(r,c) in enumerate(fixed):
            for rr,cc in fixed[i+1:]:
                if c == cc or abs(r-rr) == abs(c-cc):
                    raise ValueError(f'기존 퀸 충돌: {r+1}행 {c+1}열 / {rr+1}행 {cc+1}열')
        self.initial_board = tuple(initial_board)
        self.occupied_checks = 0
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
        board = list(self.initial_board)
        fixed = [(r,c) for r,c in enumerate(board) if c >= 0]
        columns = {c for r,c in fixed}
        rising = {r+c for r,c in fixed}
        falling = {r-c for r,c in fixed}

        def visit(index):
            # 한 행이 비어 있는 채 끝났다면 N개의 퀸으로 완성할 수 없다.
            if index > 0 and index % self.n == 0 and board[index//self.n-1] < 0:
                return
            if index == self.n*self.n:
                self.count += 1
                yield Step('solution',tuple(board))
                return
            row,col = divmod(index,self.n)
            self.attempts += 1
            yield Step('try',tuple(board),row,col)
            if board[row] >= 0:
                # 퀸이 있어도 다음 행으로 점프하지 않는다. 바로 다음 칸을 검사한다.
                self.occupied_checks += 1
                yield Step('occupied',tuple(board),row,col)
                yield from visit(index+1)
                return
            if col in columns or row+col in rising or row-col in falling:
                yield Step('reject',tuple(board),row,col)
            else:
                board[row] = col
                columns.add(col)
                rising.add(row+col)
                falling.add(row-col)
                self.placements += 1
                yield Step('place',tuple(board),row,col)
                yield from visit(index+1)
                columns.remove(col)
                rising.remove(row+col)
                falling.remove(row-col)
                board[row] = -1
                self.backtracks += 1
                yield Step('remove',tuple(board),row,col)
            # 이 칸에 놓지 않는 분기: 같은 행의 바로 다음 열을 확인한다.
            yield from visit(index+1)

        yield from visit(0)
        self.complete = True
        yield Step('done',tuple(board))


def valid_solution(board):
    n = len(board)
    return (n > 0 and all(isinstance(c, int) and 0 <= c < n for c in board)
            and len(set(board)) == n
            and len({r + c for r, c in enumerate(board)}) == n
            and len({r - c for r, c in enumerate(board)}) == n)
