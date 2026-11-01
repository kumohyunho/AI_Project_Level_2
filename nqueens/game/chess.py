# 파일 역할: 체스말 공격 범위와 퀸 퍼즐의 추가 배치 가능 위치를 계산한다.
"""공격 범위의 공통 정의. 폰은 화면 위쪽(행 감소)의 대각선 두 칸을 공격한다."""
from functools import lru_cache

# (한글 이름, 보드 표기, 퍼즐 점수). 킹 점수는 퍼즐 전용이다.
PIECES = {'pawn':('폰','P',1), 'rook':('룩','R',5), 'bishop':('비숍','B',3),
          'king':('킹','K',4), 'queen':('퀸','Q',9), 'knight':('나이트','N',3)}
ORTHOGONAL = ((-1,0),(1,0),(0,-1),(0,1))
DIAGONAL = ((-1,-1),(-1,1),(1,-1),(1,1))

# 함수 기능: 말 종류와 좌표를 검증하고 자신의 칸을 제외한 공격 칸 집합을 캐시하여 반환한다. 말에 의한 차폐는 적용하지 않는다.
@lru_cache(maxsize=10000)
def attacks(kind,row,col,n):
    """자신의 칸 제외. 합법 배치에서 말은 공격선상에 없으므로 차폐를 적용하지 않는다."""
    if kind not in PIECES or not 0 <= row < n or not 0 <= col < n:
        raise ValueError('유효한 체스말과 좌표가 필요합니다.')
    cells = set()
    if kind in ('rook','bishop','queen'):
        directions = ORTHOGONAL if kind == 'rook' else DIAGONAL if kind == 'bishop' else ORTHOGONAL+DIAGONAL
        for dr,dc in directions:
            r,c = row+dr,col+dc
            while 0 <= r < n and 0 <= c < n:
                cells.add((r,c)); r += dr; c += dc
    else:
        offsets = (ORTHOGONAL+DIAGONAL if kind == 'king' else ((-1,-1),(-1,1)) if kind == 'pawn'
                   else ((-2,-1),(-2,1),(-1,-2),(-1,2),(1,-2),(1,2),(2,-1),(2,1)))
        cells = {(row+dr,col+dc) for dr,dc in offsets if 0 <= row+dr < n and 0 <= col+dc < n}
    return frozenset(cells)


# 함수 기능: 배치된 모든 말의 공격 칸을 합집합으로 묶어 중복 없는 공격 범위를 반환한다.
def attack_union(pieces,n):
    """pieces: {(행,열): 종류}. 겹치는 공격 칸은 한 번만 포함한다."""
    return frozenset().union(*(attacks(kind,r,c,n) for (r,c),kind in pieces.items()))


# 함수 기능: 현재 퀸의 공격 범위와 빈 행의 합법 추가 위치를 반환하며, 협동 모드에서는 정답으로 완성 가능한지도 검사한다.
def queen_hints(game):
    """기존 퀸을 유지하고 빈 행에 추가할 수 있는 칸. 협동은 완성 가능성까지 검사."""
    p = game.puzzle
    pieces = {(r,c):'queen' for r,c in enumerate(game.board) if c >= 0}
    attacked = attack_union(pieces,p.n)
    legal = set()
    compatible = game.compatible() if p.mode == 'coop' else None
    for r in range(p.n):
        if game.board[r] >= 0: continue
        for c in range(p.n):
            if (r,c) in attacked or (r,c) in p.blocked: continue
            if compatible is None or any(s[r] == c for s in compatible): legal.add((r,c))
    return attacked,frozenset(legal)
