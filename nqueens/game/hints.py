# 파일 역할: 혼합 체스에서 다음 말의 선택지를 고려하는 한 수 앞 힌트를 계산한다.
"""현재·다음 말만 이용하는 한 수 앞 휴리스틱. 최적 점수를 보장하지 않는다."""
from .mixed import legal_cells_for
from .chess import attack_union

# 함수 기능: 합법 후보를 가상 배치해 다음 말 후보 수와 비공격 빈칸 수가 큰 위치를 추천한다. 게임 상태는 변경하지 않는다.
def recommend_move(game):
    if game.state != 'playing':return None
    n=game.puzzle.n
    best=None;best_key=None
    for position in sorted(game.legal_cells()):
        trial={**game.pieces,position:game.current}
        next_count=len(legal_cells_for(trial,n,game.next_piece))
        free=n*n-len(set(trial)|set(attack_union(trial,n)))
        key=(next_count,free)
        if best_key is None or key>best_key:
            best_key=key
            best={'position':position,'next_candidates':next_count,'free_cells':free}
    return best
