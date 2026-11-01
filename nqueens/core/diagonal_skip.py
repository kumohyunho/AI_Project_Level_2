# 파일 역할: 열과 대각선의 공격 칸을 후보에서 제외하는 백트래킹 탐색기를 구현한다.
"""행·열·대각선 생략: 안전한 칸만 배치 후보로 열거한다."""
from .solver import Solver, Step
from .candidates import attack_masks

# 클래스 역할: 열과 대각선의 공격 칸을 후보에서 제외하는 백트래킹 탐색기이며 공통 Solver의 입력 검증과 통계를 사용한다.
class DiagonalSkipSolver(Solver):
    # 함수 기능: 기본 탐색기의 초기 배치를 검증하고 이 알고리즘에서 사용하는 추가 통계 카운터를 초기화한다.
    def __init__(self,n,initial_board=None):
        super().__init__(n,initial_board)
        self.skips = self.skipped_cells = 0
        self.skipped_column_cells = self.skipped_diagonal_cells = 0
        self.domain_checks = 0

    # 함수 기능: 열·대각선 공격 마스크로 후보를 제외하며 생략 이벤트를 내보내고, 최종 안전 후보 마스크를 반환한다.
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

    # 함수 기능: 고정 퀸을 보존하며 모든 해를 열거하고 공통 Step 이벤트로 탐색 진행과 완료를 전달한다.
    def steps(self):
        if self._used: raise RuntimeError('탐색기는 한 번만 실행할 수 있습니다.')
        self._used = True
        board = list(self.initial_board)

        # 함수 기능: 안전 후보 비트만 꺼내 배치하고 재귀 탐색 후 제거하며, 고정 행은 변경하지 않는다.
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
