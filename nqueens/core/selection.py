"""현재 퀸 위치를 가장 많이 보존하는 정답 선택. 빈 행은 점수에 포함하지 않는다."""
def matching_queens(solution, reference):
    return sum(c >= 0 and solution[r] == c for r,c in enumerate(reference))


def closest_solution(solutions, reference, tie_value=None):
    if not solutions:
        raise ValueError('선택할 정답이 없습니다.')
    if any(len(s) != len(reference) for s in solutions):
        raise ValueError('보드 크기가 일치하지 않습니다.')
    # 동점은 가중치(있는 경우), 그다음 기존 탐색 순서로 결정한다.
    return max(solutions, key=lambda s: (matching_queens(s,reference), tie_value(s) if tie_value else 0))
