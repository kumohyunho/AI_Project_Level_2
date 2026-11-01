# 파일 역할: 현재 보드의 공격 정보를 정수 비트마스크로 계산한다.
"""주어진 행에서 열·대각선 공격 마스크 계산."""
# 함수 기능: 대상 행에서 다른 퀸들이 공격하는 열 마스크와 대각선 마스크를 각각 반환한다.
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


# 함수 기능: N개 열 중 열·대각선 공격을 받지 않는 후보 열의 비트를 반환한다.
def safe_mask(board, row, n):
    columns, diagonals = attack_masks(board,row,n)
    return ((1 << n)-1) & ~(columns | diagonals)
