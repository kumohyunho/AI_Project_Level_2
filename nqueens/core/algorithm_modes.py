"""동일한 초기 배치를 서로 다른 세 탐색기로 실행한다."""
from .session import SearchSession

def algorithm_session(mode, n, initial):
    if mode not in ('standard', 'row_skip', 'row_column_skip'):
        raise ValueError('지원하지 않는 알고리즘입니다.')
    return SearchSession(n, initial_board=initial, algorithm=mode)
