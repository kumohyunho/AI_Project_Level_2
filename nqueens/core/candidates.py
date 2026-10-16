"""주어진 행에서 열·대각선 공격 마스크 계산."""
def attack_masks(board, row, n):
    columns = diagonals = 0
    for r,c in enumerate(board):
        if c < 0 or r == row:
            continue
        columns |= 1 << c
        distance = abs(row-r)
        if c-distance >= 0: diagonals |= 1 << (c-distance)
        if c+distance < n: diagonals |= 1 << (c+distance)
    return columns, diagonals


def safe_mask(board, row, n):
    columns, diagonals = attack_masks(board,row,n)
    return ((1 << n)-1) & ~(columns | diagonals)
