# 파일 역할: 퀸이 배치된 행의 나머지 칸을 생략하는 백트래킹 탐색기를 구현한다.
"""행 생략 알고리즘: 초기 퀸 또는 탐색 중 배치한 퀸이 있는 행의 남은 칸을 건너뛴다."""
from .solver import Solver, Step

# 클래스 역할: 퀸이 배치된 행의 나머지 칸을 생략하는 백트래킹 탐색기이며 공통 Solver의 입력 검증과 통계를 사용한다.
class RowSkipSolver(Solver):
    # 함수 기능: 기본 탐색기의 초기 배치를 검증하고 이 알고리즘에서 사용하는 추가 통계 카운터를 초기화한다.
    def __init__(self, n, initial_board):
        super().__init__(n, initial_board)
        self.skips = 0
        self.skipped_cells = 0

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

        # 함수 기능: 행을 순서대로 탐색하며 고정 행은 건너뛰고, 안전한 배치 후 재귀 호출과 원상 복구를 수행한다.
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
            for col in range(self.n):
                self.attempts += 1
                yield Step('try',tuple(board),row,col)
                if col in columns or row+col in rising or row-col in falling:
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
