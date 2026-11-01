# 파일 역할: 점유 행과 사용 중인 열을 생략하는 백트래킹 탐색기를 구현한다.
"""행열 생략 알고리즘: 점유 행을 건너뛰고 사용 중인 열은 후보에서 제외한다."""
from .solver import Solver, Step

# 클래스 역할: 점유 행과 사용 중인 열을 생략하는 백트래킹 탐색기이며 공통 Solver의 입력 검증과 통계를 사용한다.
class RowColumnSkipSolver(Solver):
    # 함수 기능: 기본 탐색기의 초기 배치를 검증하고 이 알고리즘에서 사용하는 추가 통계 카운터를 초기화한다.
    def __init__(self, n, initial_board):
        super().__init__(n, initial_board)
        self.skips = 0
        self.skipped_cells = 0
        self.skipped_column_cells = 0

    # 함수 기능: 고정 퀸을 보존하며 모든 해를 열거하고 공통 Step 이벤트로 탐색 진행과 완료를 전달한다.
    def steps(self):
        if self._used:
            raise RuntimeError('탐색기는 한 번만 실행할 수 있습니다.')
        self._used = True
        board = list(self.initial_board)
        fixed = [(r,c) for r,c in enumerate(board) if c >= 0]
        columns = {c for r,c in fixed}
        rising = {r+c for r,c in fixed}
        falling = {r-c for r,c in fixed}

        full_mask = (1 << self.n) - 1

        # 함수 기능: 사용 열을 비트마스크로 제외하고 남은 열의 대각선 충돌을 검사하여 재귀 탐색한다.
        def visit(row):
            if row == self.n:
                self.count += 1
                yield Step('solution',tuple(board))
                return
            if self.initial_board[row] >= 0:
                self.skips += 1
                self.skipped_cells += self.n
                yield Step('skip',tuple(board),row,board[row])
                yield from visit(row+1)
                return
            # 사용 중인 열의 비트를 제거하여 후보 열만 순회한다.
            used_mask = sum(1 << c for c in columns)
            available = full_mask & ~used_mask
            if columns:
                self.skipped_column_cells += len(columns)
                yield Step('skip_columns',tuple(board),row,-1)
            while available:
                bit = available & -available
                available ^= bit
                col = bit.bit_length()-1
                self.attempts += 1
                yield Step('try',tuple(board),row,col)
                if row+col in rising or row-col in falling:
                    yield Step('reject',tuple(board),row,col)
                    continue
                board[row] = col
                columns.add(col)
                rising.add(row+col)
                falling.add(row-col)
                self.placements += 1
                yield Step('place',tuple(board),row,col)
                if col < self.n-1:
                    self.skips += 1
                    self.skipped_cells += self.n-col-1
                    yield Step('skip',tuple(board),row,col)
                yield from visit(row+1)
                columns.remove(col)
                rising.remove(row+col)
                falling.remove(row-col)
                board[row] = -1
                self.backtracks += 1
                yield Step('remove',tuple(board),row,col)

        yield from visit(0)
        self.complete = True
        yield Step('done',tuple(board))
