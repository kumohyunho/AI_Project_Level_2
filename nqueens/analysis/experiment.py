# 파일 역할: 작은 N의 반복 측정과 로그 선형 회귀를 이용한 큰 N 외삽을 수행한다.
"""화면 표시 없이 같은 탐색기로 반복 측정하고 로그 선형 외삽."""
import math
import statistics
from time import perf_counter
from ..core.solver import Solver


# 함수 기능: 기본 탐색기로 모든 해를 반복 계산하고 해 수와 시간 중앙값·최솟값·최댓값을 반환한다. 취소 시 None을 반환한다.
def measure(n, cancel, repeats=3):
    times = []
    count = 0
    for _ in range(repeats):
        if cancel.is_set():
            return None
        solver = Solver(n)
        start = perf_counter()
        for index, _event in enumerate(solver.steps()):
            if index % 256 == 0 and cancel.is_set():
                return None
        times.append(perf_counter() - start)
        count = solver.count
    return {'n': n, 'count': count, 'seconds': statistics.median(times),
            'min_seconds': min(times), 'max_seconds': max(times), 'repeats': repeats}


# 함수 기능: 최근 최대 5개의 양수 측정값을 사용해 측정 범위보다 큰 N의 해 수와 계산 시간을 추정한다.
def predict(rows, target):
    # 해가 0인 N=2,3은 로그를 취할 수 없으므로 제외한다.
    usable = [r for r in rows if r['count'] > 0 and r['seconds'] > 0][-5:]
    if len(usable) < 3:
        raise ValueError('해가 존재하는 N의 측정 결과가 3개 이상 필요합니다.')
    if target <= max(r['n'] for r in usable):
        raise ValueError('예측 N은 측정한 가장 큰 N보다 커야 합니다.')

    # 함수 기능: 지정한 측정 항목의 로그값을 N에 대해 선형 회귀하여 예측값·기울기·절편·결정계수를 반환한다.
    def fit(key):
        xs = [r['n'] for r in usable]
        ys = [math.log(r[key]) for r in usable]
        mx, my = statistics.mean(xs), statistics.mean(ys)
        denom = sum((x - mx) ** 2 for x in xs)
        if denom == 0:
            raise ValueError('서로 다른 N 측정값이 필요합니다.')
        slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / denom
        intercept = my - slope * mx
        estimate = math.exp(intercept + slope * target)
        total = sum((y - my) ** 2 for y in ys)
        residual = sum((y - intercept - slope * x) ** 2 for x, y in zip(xs, ys))
        return {'value': estimate, 'slope': slope, 'intercept': intercept,
                'r2': 1 - residual / total if total else 1.0}

    return {'target': target, 'fit_ns': [r['n'] for r in usable],
            'count': fit('count'), 'seconds': fit('seconds')}
