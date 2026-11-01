# 파일 역할: 동일 N·목표에서 탐색기를 반복 실행하고 성능 비교 결과를 집계한다.
"""같은 목표(모든 해 / 첫 해)로 실제 탐색을 반복 측정한다."""
from statistics import median
from time import perf_counter
from ..core.registry import ALGORITHMS, make_solver
from ..core.min_conflicts import MinConflictsSolver


# 함수 기능: 비교 조건을 검증하고 실행 순서를 회전해 반복 측정한 뒤 시간·탐색량 중앙값과 성공 횟수를 반환한다. 취소 시 None을 반환한다.
def compare_n(modes,n,cancel,repeats=3,progress=None,scope='all'):
    modes = tuple(modes)
    if not modes or len(set(modes)) != len(modes) or any(m not in ALGORITHMS for m in modes):
        raise ValueError('중복 없는 알고리즘을 하나 이상 선택하세요.')
    if not 4 <= n <= 10 or repeats not in (1,3,5) or scope not in ('all','first'):
        raise ValueError('측정 N=4~10, 반복=1/3/5, 목표=all/first를 사용하세요.')
    if scope == 'all' and 'min_conflicts' in modes:
        raise ValueError('최소 충돌은 모든 해를 열거하지 않습니다. 첫 해 비교를 선택하세요.')
    results = {m:[] for m in modes}
    for repeat in range(repeats):
        order = modes[repeat % len(modes):] + modes[:repeat % len(modes)]
        for mode in order:
            if cancel.is_set(): return None
            if progress: progress(mode,n,repeat+1,repeats)
            solver = (MinConflictsSolver(n,seed=10000*n+repeat) if mode == 'min_conflicts'
                      else make_solver(mode,n))
            events = 0
            start = perf_counter()
            iterator = solver.steps()
            try:
                for events,event in enumerate(iterator,1):
                    if events % 256 == 0 and cancel.is_set(): return None
                    if scope == 'first' and event.kind == 'solution': break
            finally:
                iterator.close()
            seconds = perf_counter()-start
            if cancel.is_set(): return None
            if scope == 'all' and not solver.complete: raise RuntimeError('미완료 측정입니다.')
            results[mode].append({'seconds':seconds,'count':solver.count,'attempts':solver.attempts,
                 'valid_placements':None if mode=='min_conflicts' else solver.placements,
                 'initial_assignments':solver.placements-solver.moves if mode=='min_conflicts' else None,
                 'moves':solver.moves if mode=='min_conflicts' else None,
                 'backtracks':None if mode=='min_conflicts' else solver.backtracks,
                 'domain_checks':getattr(solver,'domain_checks',None),'events':events,
                 'success':int(solver.count > 0)})
    if scope == 'all' and len({r['count'] for values in results.values() for r in values}) != 1:
        raise RuntimeError('알고리즘별 정답 수가 다릅니다. 결과를 채택하지 않습니다.')
    rows = []
    for mode in modes:
        values = results[mode]
        times = [r['seconds'] for r in values]
        metrics = {k:(None if values[0][k] is None else median(r[k] for r in values))
                   for k in ('count','attempts','valid_placements','initial_assignments','moves','backtracks','domain_checks','events')}
        rows.append({'algorithm':mode,'label':ALGORITHMS[mode][0],'n':n,'scope':scope,'repeats':repeats,
                     'family':'local_search' if mode=='min_conflicts' else 'backtracking',
                     **metrics,'successes':sum(r['success'] for r in values),
                     'seconds':median(times),'min_seconds':min(times),'max_seconds':max(times)})
    return rows
