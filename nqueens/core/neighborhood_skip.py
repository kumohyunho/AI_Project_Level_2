"""3×3 먼저 제외 후 열·대각선 제외. 3×3은 기존 공격 범위의 부분집합이다."""
from .diagonal_skip import DiagonalSkipSolver
from .solver import Step
from .candidates import attack_masks

class NeighborhoodSkipSolver(DiagonalSkipSolver):
    def candidate_events(self,board,row):
        self.domain_checks += 1
        columns,diagonals,neighbors = attack_masks(board,row,self.n)
        available = (1 << self.n)-1
        # 먼저 제외된 칸을 다음 단계에서 중복 집계하지 않는다.
        for mask,kind,attribute in ((neighbors,'skip_neighbors','skipped_neighbor_cells'),
                                    (columns,'skip_columns','skipped_column_cells'),
                                    (diagonals,'skip_diagonals','skipped_diagonal_cells')):
            excluded = available & mask
            if excluded:
                setattr(self,attribute,getattr(self,attribute)+excluded.bit_count())
                yield Step(kind,tuple(board),row,-1)
                available &= ~excluded
        return available
