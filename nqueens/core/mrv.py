"""MRV: 미배치 행 중 안전한 후보가 가장 적은 행부터 탐색한다."""
from .solver import Solver, Step
from .candidates import safe_mask

class MRVSolver(Solver):
    def __init__(self,n,initial_board=None):
        super().__init__(n,initial_board)
        self.domain_checks = 0
        self.dead_ends = 0

    def steps(self):
        if self._used: raise RuntimeError('탐색기는 한 번만 실행할 수 있습니다.')
        self._used = True
        board = list(self.initial_board)

        def visit():
            remaining = [r for r,c in enumerate(board) if c < 0]
            if not remaining:
                self.count += 1
                yield Step('solution',tuple(board))
                return
            row,available,best_count = -1,0,self.n+1
            for r in remaining:
                mask = safe_mask(board,r,self.n)
                self.domain_checks += 1
                count = mask.bit_count()
                if count < best_count:
                    row,available,best_count = r,mask,count
                if count == 0: break
            yield Step('select_row',tuple(board),row,-1)
            if not available:
                self.dead_ends += 1
                yield Step('dead_end',tuple(board),row,-1)
                return
            while available:
                bit = available & -available
                available ^= bit
                col = bit.bit_length()-1
                self.attempts += 1
                yield Step('try',tuple(board),row,col)
                board[row] = col
                self.placements += 1
                yield Step('place',tuple(board),row,col)
                yield from visit()
                board[row] = -1
                self.backtracks += 1
                yield Step('remove',tuple(board),row,col)

        yield from visit()
        self.complete = True
        yield Step('done',tuple(board))
