"""프로젝트 루트에서 python -m tools.verify_large 실행 (N=11,12 추가 검사)."""
from time import perf_counter
from nqueens.core.session import SearchSession
from nqueens.core.solver import valid_solution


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
