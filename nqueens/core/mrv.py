# 파일 역할: 안전한 후보가 가장 적은 미배치 행을 먼저 고르는 MRV 탐색 탐색기를 구현한다.
"""MRV: 미배치 행 중 안전한 후보가 가장 적은 행부터 탐색한다."""
from .solver import Solver, Step
from .candidates import safe_mask

# 클래스 역할: 안전한 후보가 가장 적은 미배치 행을 먼저 고르는 MRV 탐색 탐색기이며 공통 Solver의 입력 검증과 통계를 사용한다.
class MRVSolver(Solver):
    # 함수 기능: 기본 탐색기의 초기 배치를 검증하고 이 알고리즘에서 사용하는 추가 통계 카운터를 초기화한다.
    def __init__(self,n,initial_board=None):
        super().__init__(n,initial_board)
        self.domain_checks = 0
        self.dead_ends = 0

    # 함수 기능: 고정 퀸을 보존하며 모든 해를 열거하고 공통 Step 이벤트로 탐색 진행과 완료를 전달한다.
    def steps(self):
        if self._used: raise RuntimeError('탐색기는 한 번만 실행할 수 있습니다.')
        self._used = True
        board = list(self.initial_board)

        # 함수 기능: 남은 행의 안전 후보 수를 비교해 최소 후보 행을 선택하고, 후보가 없으면 분기를 종료한다.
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
