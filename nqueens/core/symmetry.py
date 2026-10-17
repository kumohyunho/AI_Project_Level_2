"""회전·반사(D4)로 정답을 묶되 원래 정답 목록은 보존한다."""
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

def symmetry_key(board):
    return min(transforms(board))

def group_solutions(solutions):
    groups = {}
    for board in solutions:
        groups.setdefault(symmetry_key(board),[]).append(tuple(board))
    return groups
