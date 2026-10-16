"""최소 충돌 지역 탐색: 무작위 재시작으로 해 하나를 찾는다. 완전탐색이 아니다."""
import random
from .solver import Solver, Step

class MinConflictsSolver(Solver):
    exhaustive = False

    def __init__(self, n, initial_board=None, seed=None, max_steps=None, max_restarts=20):
        super().__init__(n, initial_board)
        self.max_steps = 100*n if max_steps is None else max_steps
        if type(self.max_steps) is not int or self.max_steps < 1 or type(max_restarts) is not int or max_restarts < 1:
            raise ValueError('반복 및 시도 한도는 양의 정수여야 합니다.')
        self.max_restarts = max_restarts
        self.rng = random.Random(seed)
        self.moves = self.restarts = self.conflicts = 0
        self.outcome = 'searching'

    @staticmethod
    def conflicts_at(board, row, col):
        return sum(r != row and c >= 0 and (c == col or abs(r-row) == abs(c-col))
                   for r,c in enumerate(board))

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
