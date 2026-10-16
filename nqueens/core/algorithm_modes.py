"""선택한 탐색기를 공통 세션으로 실행한다."""
from .session import SearchSession

def algorithm_session(mode, n, initial):
    return SearchSession(n, initial_board=initial, algorithm=mode)
