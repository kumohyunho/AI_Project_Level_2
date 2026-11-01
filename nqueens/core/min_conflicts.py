# 파일 역할: 무작위 재시작과 최소 충돌 이동으로 해 하나를 찾는 지역 탐색을 구현한다.
"""최소 충돌 지역 탐색: 무작위 재시작으로 해 하나를 찾는다. 완전탐색이 아니다."""
import random
from .solver import Solver, Step

# 클래스 역할: 모든 해 열거 대신 제한된 시도 안에 충돌 없는 배치 하나를 찾는 탐색기이다.
class MinConflictsSolver(Solver):
    exhaustive = False

    # 함수 기능: 초기 퀸과 반복 한도를 검증하고 시드 기반 난수 생성기, 이동 통계 및 결과 상태를 준비한다.
    def __init__(self, n, initial_board=None, seed=None, max_steps=None, max_restarts=20):
        super().__init__(n, initial_board)
        self.max_steps = 100*n if max_steps is None else max_steps
        if type(self.max_steps) is not int or self.max_steps < 1 or type(max_restarts) is not int or max_restarts < 1:
            raise ValueError('반복 및 시도 한도는 양의 정수여야 합니다.')
        self.max_restarts = max_restarts
        self.rng = random.Random(seed)
        self.moves = self.restarts = self.conflicts = 0
        self.outcome = 'searching'

    # 함수 기능: 지정한 행·열의 퀸과 같은 열 또는 대각선을 공유하는 다른 퀸의 수를 계산한다.
    @staticmethod
    def conflicts_at(board, row, col):
        return sum(r != row and c >= 0 and (c == col or abs(r-row) == abs(c-col))
                   for r,c in enumerate(board))

    # 함수 기능: 고정 퀸 이외의 행을 무작위 배치한 뒤 최소 충돌 열로 이동하고, 성공·한도 도달·N=2,3의 해 없음으로 종료한다.
    def steps(self):
        if self._used: raise RuntimeError('탐색기는 한 번만 실행할 수 있습니다.')
        self._used = True
        board = list(self.initial_board)
        movable = [r for r,c in enumerate(board) if c < 0]
        if self.n in (2,3):
            self.outcome = 'no_solution'
            self.complete = True
            yield Step('done',tuple(board))
            return
        for restart in range(self.max_restarts):
            self.restarts = restart
            for r in movable: board[r] = self.rng.randrange(self.n)
            self.placements += len(movable)
            self.conflicts = sum(self.conflicts_at(board,r,c) for r,c in enumerate(board))//2
            yield Step('initialize' if restart == 0 else 'restart',tuple(board))
            # 마지막 이동 직후의 정답도 한도 종료 전에 검사한다.
            for iteration in range(self.max_steps+1):
                self.conflicts = sum(self.conflicts_at(board,r,c) for r,c in enumerate(board))//2
                if self.conflicts == 0:
                    self.count = 1
                    self.outcome = 'solved'
                    yield Step('solution',tuple(board))
                    self.complete = True
                    yield Step('done',tuple(board))
                    return
                if iteration == self.max_steps: break
                rows = [r for r in movable if self.conflicts_at(board,r,board[r]) > 0]
                if not rows: break
                row = self.rng.choice(rows)
                yield Step('select_conflict',tuple(board),row,board[row])
                costs = []
                for col in range(self.n):
                    self.attempts += 1
                    costs.append(self.conflicts_at(board,row,col))
                    yield Step('try',tuple(board),row,col)
                lowest = min(costs)
                col = self.rng.choice([c for c,cost in enumerate(costs) if cost == lowest])
                board[row] = col
                self.moves += 1
                self.placements += 1
                self.conflicts = sum(self.conflicts_at(board,r,c) for r,c in enumerate(board))//2
                yield Step('move',tuple(board),row,col)
        self.outcome = 'limit'
        self.complete = True
        yield Step('done',tuple(board))
