"""무작위 체스말 점수 퍼즐. 말 간 공격은 금지하고 빈칸의 공격 범위 교차는 허용한다."""
from dataclasses import dataclass
import random
from .chess import PIECES, attacks, attack_union

def legal_cells_for(pieces,n,kind):
    occupied = set(pieces)
    attacked = attack_union(pieces,n)
    return frozenset((r,c) for r in range(n) for c in range(n)
                     if (r,c) not in occupied and (r,c) not in attacked
                     and not attacks(kind,r,c,n).intersection(occupied))

MIXED_MODE = '혼합 체스말 · 점수 퍼즐'

@dataclass(frozen=True)
class MixedPuzzle:
    n: int
    seed: int
    mode: str = 'mixed'

class MixedGame:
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

    @property
    def points(self):
        return sum(PIECES[k][2] for k in self.pieces.values())

    def legal_cells(self,kind=None):
        return legal_cells_for(self.pieces,self.puzzle.n,self.current if kind is None else kind)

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

    def undo(self):
        if self.state not in ('playing','completed') or not self.history: return False
        self.pieces,self.current,self.next_piece,rng_state = self.history.pop()
        self.rng.setstate(rng_state)
        self.corrections += 1
        self.state = 'playing'
        return True
