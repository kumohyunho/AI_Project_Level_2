# 파일 역할: 사용 열과 대각선 공격 마스크를 누적·이동하는 백트래킹 탐색기를 구현한다.
"""공격 마스크를 재귀 호출마다 이동·누적하는 완전탐색."""
from .solver import Solver, Step

# 클래스 역할: 사용 열과 대각선 공격 마스크를 누적·이동하는 백트래킹 탐색기이며 공통 Solver의 입력 검증과 통계를 사용한다.
class BitmaskSolver(Solver):
    # 함수 기능: 기본 탐색기의 초기 배치를 검증하고 이 알고리즘에서 사용하는 추가 통계 카운터를 초기화한다.
    def __init__(self,n,initial_board=None):
        super().__init__(n,initial_board)
        self.domain_checks = self.skips = self.skipped_cells = 0

    # 함수 기능: 고정 퀸을 보존하며 모든 해를 열거하고 공통 Step 이벤트로 탐색 진행과 완료를 전달한다.
    def steps(self):
        if self._used: raise RuntimeError('탐색기는 한 번만 실행할 수 있습니다.')
        self._used = True
        board = list(self.initial_board)
        full = (1 << self.n)-1
        # 뒤쪽 행의 고정 퀸도 시작부터 제약으로 적용한다.
        allowed = [full]*self.n
        for row in range(self.n):
            for r,c in enumerate(self.initial_board):
                if c < 0 or r == row: continue
                mask = 1 << c
                distance = abs(row-r)
                if c-distance >= 0: mask |= 1 << (c-distance)
                if c+distance < self.n: mask |= 1 << (c+distance)
                allowed[row] &= ~mask

        # 함수 기능: 안전 비트를 하나씩 선택하고 사용 열 및 좌우 대각선 마스크를 갱신해 다음 행을 탐색한다.
        def visit(row,columns,left,right):
            if row == self.n:
                self.count += 1
                yield Step('solution',tuple(board))
                return
            if self.initial_board[row] >= 0:
                self.skips += 1; self.skipped_cells += self.n
                yield Step('skip',tuple(board),row,board[row])
                yield from visit(row+1,columns,(left<<1)&full,right>>1)
                return
            self.domain_checks += 1
            available = allowed[row] & ~(columns|left|right) & full
            yield Step('mask',tuple(board),row,-1)
            while available:
                bit = available & -available
                available ^= bit
                col = bit.bit_length()-1
                self.attempts += 1
                yield Step('try',tuple(board),row,col)
                board[row] = col
                self.placements += 1
                yield Step('place',tuple(board),row,col)
                yield from visit(row+1,columns|bit,((left|bit)<<1)&full,(right|bit)>>1)
                board[row] = -1
                self.backtracks += 1
                yield Step('remove',tuple(board),row,col)
        yield from visit(0,0,0,0)
        self.complete = True
        yield Step('done',tuple(board))
