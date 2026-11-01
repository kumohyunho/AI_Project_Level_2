# 파일 역할: 화면이 표시할 충돌선 좌표를 이벤트 종류에 따라 계산한다.
"""탐색 이벤트가 검사하거나 생략하는 칸의 충돌 관계. 탐색 로직과 독립."""
# 함수 기능: 이벤트가 검사하거나 생략하는 칸과 충돌 퀸 사이의 선분 좌표 목록을 반환하며 열·대각선·행 생략의 의미를 구분한다.
def conflict_segments(event):
    board, row, col, kind = event.board, event.row, event.col, event.kind
    if not 0 <= row < len(board): return []
    if kind in ('try', 'reject', 'select_conflict') and col >= 0:
        columns = [col]
    elif kind in ('skip_columns', 'skip_diagonals', 'mask', 'select_row', 'dead_end'):
        columns = range(len(board))
    elif kind in ('skip', 'occupied'):
        columns = [c for c in range(len(board)) if c != board[row]]
    else:
        return []
    segments = []
    for target in columns:
        # 대각선 단계는 앞선 열 생략에서 이미 제외한 칸을 재표시하지 않는다.
        if kind == 'skip_diagonals' and any(r != row and c == target for r,c in enumerate(board)):
            continue
        for r,c in enumerate(board):
            if c < 0 or (r,c) == (row,target): continue
            same_row, same_col = r == row, c == target
            diagonal = abs(r-row) == abs(c-target)
            match = same_row or same_col or diagonal
            if kind == 'skip_columns': match = r != row and same_col
            elif kind == 'skip_diagonals': match = r != row and diagonal
            elif kind in ('skip', 'occupied'): match = same_row
            if match: segments.append((row,target,r,c))
    return segments
