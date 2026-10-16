"""행·열·대각선 생략: 안전한 칸만 배치 후보로 열거한다."""
from .solver import Solver, Step
from .candidates import attack_masks

class DiagonalSkipSolver(Solver):
    def __init__(self,n,initial_board=None):
        super().__init__(n,initial_board)
        self.skips = self.skipped_cells = 0
        self.skipped_column_cells = self.skipped_diagonal_cells = 0
        self.domain_checks = 0

    def candidate_events(self,board,row):
        self.domain_checks += 1
        columns,diagonals = attack_masks(board,row,self.n)
        available = (1 << self.n)-1
        for mask,kind,attribute in ((columns,'skip_columns','skipped_column_cells'),
                                    (diagonals,'skip_diagonals','skipped_diagonal_cells')):
            excluded = available & mask
            if excluded:
                setattr(self,attribute,getattr(self,attribute)+excluded.bit_count())
                yield Step(kind,tuple(board),row,-1)
                available &= ~excluded
        return available

    def steps(self):
        if self._used: raise RuntimeError('탐색기는 한 번만 실행할 수 있습니다.')
        self._used = True
        board = list(self.initial_board)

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
            available = yield from self.candidate_events(board,row)
            while available:
                bit = available & -available
                available ^= bit
                col = bit.bit_length()-1
                self.attempts += 1
                yield Step('try',tuple(board),row,col)
                board[row] = col
                self.placements += 1
                yield Step('place',tuple(board),row,col)
                if col < self.n-1:
                    self.skips += 1
                    self.skipped_cells += self.n-col-1
                    yield Step('skip',tuple(board),row,col)
                yield from visit(row+1)
                board[row] = -1
                self.backtracks += 1
                yield Step('remove',tuple(board),row,col)

        yield from visit(0)
        self.complete = True
        yield Step('done',tuple(board))
