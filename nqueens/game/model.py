"""Tk에 의존하지 않는 5종 퍼즐과 사용자/AI 턴 규칙."""
from dataclasses import dataclass
import random
from ..core.solver import valid_solution
from ..core.selection import closest_solution, matching_queens

MODES = {'challenge': '사용자 도전 · 점수', 'fixed': '고정 퀸 챌린지',
         'blocked': '배치 금지 칸', 'weighted': '최대 점수 배치', 'coop': '사용자 · AI 교대 협동'}

@dataclass(frozen=True)
class Puzzle:
    n: int
    mode: str
    solutions: tuple[tuple[int, ...], ...]
    fixed: tuple[tuple[int, int], ...] = ()
    blocked: frozenset[tuple[int, int]] = frozenset()
    weights: tuple[tuple[int, ...], ...] = ()

    def value(self, board):
        return sum(self.weights[r][c] for r, c in enumerate(board) if c >= 0) if self.weights else 0

    @property
    def optimum(self):
        return max(map(self.value, self.solutions)) if self.weights else 0


def create_puzzle(n, mode, all_solutions, rng=None):
    if mode not in MODES or not 4 <= n <= 10:
        raise ValueError('확장 모드는 N=4~10 및 지원 모드만 가능합니다.')
    if not all_solutions or any(len(s) != n or not valid_solution(s) for s in all_solutions):
        raise ValueError('유효한 기본 해 목록이 필요합니다.')
    rng = rng or random.Random()
    seed = rng.choice(all_solutions)
    fixed = tuple(sorted((r, seed[r]) for r in rng.sample(range(n), max(1, n//3)))) if mode == 'fixed' else ()
    safe = [(r,c) for r in range(n) for c in range(n) if c != seed[r]]
    blocked = frozenset(rng.sample(safe, n)) if mode == 'blocked' else frozenset()
    weights = tuple(tuple(rng.randint(1,9) for _ in range(n)) for _ in range(n)) if mode == 'weighted' else ()
    solutions = tuple(s for s in all_solutions if all(s[r] == c for r,c in fixed)
                      and not any((r,c) in blocked for r,c in enumerate(s)))
    return Puzzle(n, mode, solutions, fixed, blocked, weights)


class Game:
    def __init__(self, puzzle):
        self.puzzle = puzzle
        self.board = [-1] * puzzle.n
        self.owners = [''] * puzzle.n
        for r,c in puzzle.fixed:
            self.board[r], self.owners[r] = c, 'fixed'
        self.state = 'playing'
        self.moves = 0
        self.corrections = 0
        self.history = []

    def compatible(self, board=None):
        board = self.board if board is None else board
        return [s for s in self.puzzle.solutions if all(c < 0 or s[r] == c for r,c in enumerate(board))]

    def _validate(self, row, col):
        if not (0 <= row < self.puzzle.n and 0 <= col < self.puzzle.n):
            raise ValueError('보드 안의 칸을 선택하세요.')
        if any(r == row for r,_ in self.puzzle.fixed):
            raise ValueError('고정 퀸의 행은 변경할 수 없습니다.')
        if (row,col) in self.puzzle.blocked:
            raise ValueError('금지 칸에는 배치할 수 없습니다. 공격선은 통과합니다.')

    def click(self, row, col):
        if self.state != 'playing':
            raise ValueError('현재는 사용자 차례가 아닙니다.')
        self._validate(row,col)
        old = self.board[row]
        coop = self.puzzle.mode == 'coop'
        if coop and old >= 0:
            raise ValueError('협동에서는 빈 행에 추가하세요. 수정은 한 턴 되돌리기를 사용하세요.')
        trial = self.board.copy()
        trial[row] = -1 if old == col else col
        if trial[row] >= 0:
            for r,c in enumerate(trial):
                if r != row and c >= 0 and (c == col or abs(r-row) == abs(c-col)):
                    raise ValueError('다른 퀸과 같은 열 또는 대각선입니다.')
        if coop and not self.compatible(trial):
            raise ValueError('현재 충돌은 없지만 완성할 수 없는 배치입니다. 다른 칸을 선택하세요.')
        self.history.append((self.board.copy(), self.owners.copy()))
        self.board = trial
        self.owners[row] = 'user' if trial[row] >= 0 else ''
        self.moves += 1
        if old >= 0:
            self.corrections += 1
        if self.is_solved():
            self.state = 'completed'
        elif coop:
            self.state = 'waiting_ai'

    def ai_move(self):
        if self.state != 'waiting_ai':
            return None
        candidates = self.compatible()
        if not candidates:
            raise RuntimeError('완성 가능한 배치가 없는 AI 턴입니다.')
        solution = candidates[0]
        row = next(r for r,c in enumerate(self.board) if c < 0)
        self.board[row] = solution[row]
        self.owners[row] = 'ai'
        self.state = 'completed' if self.is_solved() else 'playing'
        return row, solution[row]

    def undo(self):
        if self.state != 'playing' or not self.history:
            return False
        self.board, self.owners = self.history.pop()
        self.corrections += 1
        return True

    def is_solved(self):
        return (valid_solution(self.board)
                and all(self.board[r] == c for r,c in self.puzzle.fixed)
                and not any((r,c) in self.puzzle.blocked for r,c in enumerate(self.board)))

    def reveal(self):
        reference = tuple(self.board)
        self.board = list(closest_solution(self.puzzle.solutions, reference, self.puzzle.value))
        self.reveal_matches = matching_queens(self.board, reference)
        self.reveal_total = sum(c >= 0 for c in reference)
        self.owners = ['answer'] * self.puzzle.n
        for r,_ in self.puzzle.fixed: self.owners[r] = 'fixed'
        self.state = 'revealed'

    def score(self, seconds):
        if self.state != 'completed':
            return None
        return max(0, 10000 - int(max(0,seconds)*10) - self.corrections*100)
