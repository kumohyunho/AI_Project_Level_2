# 파일 역할: 화면 없이 N=11,12의 해 수·중복·정답 유효성을 추가 검증한다.
"""프로젝트 루트에서 python -m tools.verify_large 실행 (N=11,12 추가 검사)."""
from time import perf_counter
from nqueens.core.session import SearchSession
from nqueens.core.solver import valid_solution


# 함수 기능: N=11과 12를 끝까지 탐색해 2680개·14200개의 고유한 유효 해를 확인하고 경과 시간을 출력한다.
def main():
    for n, expected in [(11,2680),(12,14200)]:
        start = perf_counter()
        session = SearchSession(n)
        while session.state == 'running': session.advance()
        assert len(session.solutions) == expected
        assert len(set(session.solutions)) == expected
        assert all(valid_solution(s) for s in session.solutions)
        print(f'N={n}: {expected} unique valid solutions, {perf_counter()-start:.6f}s', flush=True)

if __name__ == '__main__': main()
