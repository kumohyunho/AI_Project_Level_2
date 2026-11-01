# 파일 역할: 선택한 알고리즘과 초기 배치를 공통 탐색 세션으로 연결한다.
"""선택한 탐색기를 공통 세션으로 실행한다."""
from .session import SearchSession

# 함수 기능: 알고리즘 키, N, 초기 퀸 배열로 SearchSession을 만들어 반환한다.
def algorithm_session(mode, n, initial):
    return SearchSession(n, initial_board=initial, algorithm=mode)
