# 파일 역할: 5종 퀸 퍼즐의 생성, 사용자 배치, 협동 AI, 정답 공개와 점수를 관리한다.
"""Tk에 의존하지 않는 5종 퍼즐과 사용자/AI 턴 규칙."""
from dataclasses import dataclass
import random
from ..core.solver import valid_solution
from ..core.selection import closest_solution, matching_queens

MODES = {'challenge': '사용자 도전 · 점수', 'fixed': '고정 퀸 챌린지',
         'blocked': '배치 금지 칸', 'weighted': '최대 점수 배치', 'coop': '사용자 · AI 교대 협동'}

# 클래스 역할: N·모드·정답 집합·고정 퀸·금지 칸·가중치를 묶는 변경 불가능한 문제 데이터이다.
@dataclass(frozen=True)
class Puzzle:
    n: int
    mode: str
    solutions: tuple[tuple[int, ...], ...]
    fixed: tuple[tuple[int, int], ...] = ()
    blocked: frozenset[tuple[int, int]] = frozenset()
    weights: tuple[tuple[int, ...], ...] = ()

    # 함수 기능: 배치된 퀸의 칸 가중치를 합산한다. 가중치가 없는 모드는 0을 반환한다.
    def value(self, board):
        return sum(self.weights[r][c] for r, c in enumerate(board) if c >= 0) if self.weights else 0

    # 함수 기능: 문제의 정답 집합에서 가능한 최대 가중치 점수를 계산한다.
    @property
    def optimum(self):
        return max(map(self.value, self.solutions)) if self.weights else 0


# 함수 기능: 유효한 전체 해 중 기준 해를 골라 풀 수 있는 고정·금지·가중치 조건을 만들고 조건에 맞는 정답을 묶는다.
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


# 클래스 역할: 퀸 퍼즐의 배치와 소유자, 진행 상태, 조작 횟수 및 되돌리기 이력을 관리한다.
class Game:
    # 함수 기능: 빈 보드에 문제의 고정 퀸을 반영하고 사용자 플레이 상태와 통계를 초기화한다.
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

    # 함수 기능: 주어진 부분 배치 또는 현재 배치의 퀸 위치를 모두 유지하는 정답 목록을 반환한다.
    def compatible(self, board=None):
        board = self.board if board is None else board
        return [s for s in self.puzzle.solutions if all(c < 0 or s[r] == c for r,c in enumerate(board))]

    # 함수 기능: 클릭 좌표가 보드 안인지, 고정 퀸의 행이나 배치 금지 칸을 변경하는지 검사한다.
    def _validate(self, row, col):
        if not (0 <= row < self.puzzle.n and 0 <= col < self.puzzle.n):
            raise ValueError('보드 안의 칸을 선택하세요.')
        if any(r == row for r,_ in self.puzzle.fixed):
            raise ValueError('고정 퀸의 행은 변경할 수 없습니다.')
        if (row,col) in self.puzzle.blocked:
            raise ValueError('금지 칸에는 배치할 수 없습니다. 공격선은 통과합니다.')

    # 함수 기능: 배치·이동·삭제를 검증하고 이력을 저장한다. 협동에서는 완성 불가능한 수를 거부하고 AI 차례로 전환한다.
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

    # 함수 기능: 현재 배치와 양립하는 첫 정답의 첫 빈 행에 퀸을 놓고 사용자 차례 또는 완료 상태로 바꾼다.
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

    # 함수 기능: 사용자 차례에 직전 보드와 소유자 배열을 복원한다. 협동에서는 사용자와 AI가 진행한 한 턴을 함께 되돌린다.
    def undo(self):
        if self.state != 'playing' or not self.history:
            return False
        self.board, self.owners = self.history.pop()
        self.corrections += 1
        return True

    # 함수 기능: 완성된 N-Queens 배치가 고정 퀸 및 금지 칸 조건까지 만족하는지 확인한다.
    def is_solved(self):
        return (valid_solution(self.board)
                and all(self.board[r] == c for r,c in self.puzzle.fixed)
                and not any((r,c) in self.puzzle.blocked for r,c in enumerate(self.board)))

    # 함수 기능: 현재 배치와 가장 비슷한 정답을 선택해 표시용 소유자와 일치 통계를 설정하고 공개 상태로 전환한다.
    def reveal(self):
        reference = tuple(self.board)
        self.board = list(closest_solution(self.puzzle.solutions, reference, self.puzzle.value))
        self.reveal_matches = matching_queens(self.board, reference)
        self.reveal_total = sum(c >= 0 for c in reference)
        self.owners = ['answer'] * self.puzzle.n
        for r,_ in self.puzzle.fixed: self.owners[r] = 'fixed'
        self.state = 'revealed'

    # 함수 기능: 완료한 게임에 한해 시간과 수정 횟수를 감점한 점수를 반환하며 최저 점수는 0이다.
    def score(self, seconds):
        if self.state != 'completed':
            return None
        return max(0, 10000 - int(max(0,seconds)*10) - self.corrections*100)
