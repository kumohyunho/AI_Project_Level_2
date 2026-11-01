# 파일 역할: 회전과 반사에 따른 정답 변환 및 대칭 그룹 분류를 제공한다.
"""회전·반사(D4)로 정답을 묶되 원래 정답 목록은 보존한다."""
# 함수 기능: 좌우 반사 여부와 4회 회전을 조합하여 중복을 제거한 대칭 배치 집합을 반환한다.
def transforms(board):
    n = len(board)
    variants = set()
    for reflect in (False,True):
        points = [(r,n-1-c if reflect else c) for r,c in enumerate(board)]
        for _ in range(4):
            out = [-1]*n
            for r,c in points: out[r] = c
            variants.add(tuple(out))
            points = [(c,n-1-r) for r,c in points]
    return frozenset(variants)

# 함수 기능: 대칭 변환 중 사전식으로 가장 작은 튜플을 그룹 대표 키로 반환한다.
def symmetry_key(board):
    return min(transforms(board))

# 함수 기능: 원래 정답들을 대칭 대표 키별 목록으로 묶은 사전을 반환한다. 테스트에서 분류와 해 보존을 검증한다.
def group_solutions(solutions):
    groups = {}
    for board in solutions:
        groups.setdefault(symmetry_key(board),[]).append(tuple(board))
    return groups
