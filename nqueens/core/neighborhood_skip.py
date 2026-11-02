"""3×3 먼저 제외 후 열·대각선 제외. 3×3은 기존 공격 범위의 부분집합이다."""
from .diagonal_skip import DiagonalSkipSolver
from .solver import Step
from .candidates import attack_masks

# 클래스 역할: 대각선 생략 탐색기의 후보 생성을 바꾼 예전 3×3 생략 구현이다. 현재 등록 목록에는 없다.
class NeighborhoodSkipSolver(DiagonalSkipSolver):
    # 함수 기능: 인접·열·대각선 공격 마스크를 순서대로 제외하며 중복 없이 집계한다. 현재 attack_masks 반환 규격과 맞지 않는 예전 코드이므로 등록해 실행하지 않는다.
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
