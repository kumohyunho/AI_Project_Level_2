# 파일 역할: 혼합 체스의 양방향 공격 검사, 무작위 말 순서, 점수와 되돌리기를 구현한다.
"""무작위 체스말 점수 퍼즐. 말 간 공격은 금지하고 빈칸의 공격 범위 교차는 허용한다."""
from dataclasses import dataclass
import random
from .chess import PIECES, attacks, attack_union

# 함수 기능: 빈칸 중 기존 말에게 공격받지 않고 새 말도 기존 말을 공격하지 않는 위치 집합을 반환한다.
def legal_cells_for(pieces,n,kind):
    occupied = set(pieces)
    attacked = attack_union(pieces,n)
    return frozenset((r,c) for r in range(n) for c in range(n)
                     if (r,c) not in occupied and (r,c) not in attacked
                     and not attacks(kind,r,c,n).intersection(occupied))

MIXED_MODE = '혼합 체스말 · 점수 퍼즐'

# 클래스 역할: 혼합 퍼즐의 보드 크기·난수 시드·모드 등 변경하지 않을 문제 조건을 저장한다.
@dataclass(frozen=True)
class MixedPuzzle:
    n: int
    seed: int
    mode: str = 'mixed'

# 클래스 역할: 혼합 말 배치, 현재·다음 말, 난수 상태와 되돌리기 이력을 관리한다.
class MixedGame:
    # 함수 기능: 보드 크기를 검증하고 문제 시드로 난수 생성기를 준비해 현재 말과 다음 말을 선택한다.
    def __init__(self,puzzle):
        if not 4 <= puzzle.n <= 10: raise ValueError('N은 4~10이어야 합니다.')
        self.puzzle = puzzle
        self.rng = random.Random(puzzle.seed)
        self.pieces = {}
        self.history = []
        self.moves = self.corrections = self.hints_used = 0
        self.state = 'playing'
        self.current = self.rng.choice(tuple(PIECES))
        self.next_piece = self.rng.choice(tuple(PIECES))

    # 함수 기능: 현재 보드에 놓인 말들의 퍼즐 점수를 합산한다. 되돌리기 후에도 보드에서 다시 계산한다.
    @property
    def points(self):
        return sum(PIECES[k][2] for k in self.pieces.values())

    # 함수 기능: 지정한 말 또는 현재 말이 합법적으로 배치될 수 있는 칸들을 반환한다.
    def legal_cells(self,kind=None):
        return legal_cells_for(self.pieces,self.puzzle.n,self.current if kind is None else kind)

    # 함수 기능: 게임 상태와 좌표·공격 규칙을 검증한 후 이력과 난수 상태를 저장하고 말을 배치하여 다음 말과 종료 상태를 갱신한다.
    def click(self,row,col):
        if self.state != 'playing': raise ValueError('플레이가 종료되었습니다. 되돌리기 또는 재도전을 선택하세요.')
        if not 0 <= row < self.puzzle.n or not 0 <= col < self.puzzle.n: raise ValueError('보드 안을 선택하세요.')
        if (row,col) in self.pieces: raise ValueError('이미 체스말이 있습니다. 마지막 배치는 되돌리기로 취소하세요.')
        if (row,col) not in self.legal_cells():
            raise ValueError('다른 말의 공격 경로에 있거나 새 말이 기존 말을 공격하는 칸입니다.')
        self.history.append((self.pieces.copy(),self.current,self.next_piece,self.rng.getstate()))
        self.pieces[row,col] = self.current
        self.moves += 1
        self.current = self.next_piece
        self.next_piece = self.rng.choice(tuple(PIECES))
        if not self.legal_cells(): self.state = 'completed'

    # 함수 기능: 마지막 배치 전 보드·현재 말·다음 말·난수 상태를 복원하고 수정 횟수를 증가시킨다.
    def undo(self):
        if self.state not in ('playing','completed') or not self.history: return False
        self.pieces,self.current,self.next_piece,rng_state = self.history.pop()
        self.rng.setstate(rng_state)
        self.corrections += 1
        self.state = 'playing'
        return True
