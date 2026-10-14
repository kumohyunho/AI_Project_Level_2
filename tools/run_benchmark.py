"""GUI 없이 동일한 실험 재현: python -m tools.run_benchmark --max-n 9"""
import argparse
import csv
import json
import threading
from pathlib import Path
from nqueens.analysis.experiment import measure,predict


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--max-n',type=int,choices=range(6,11),default=9)
    parser.add_argument('--target',type=int,choices=range(11,21),default=13)
    parser.add_argument('--output',type=Path,default=Path('measurements.csv'))
    args = parser.parse_args()
    rows = []
    cancel = threading.Event()
    try:
        for n in range(4,args.max_n+1):
            row = measure(n,cancel)
            rows.append(row)
            print(f"N={n}: {row['count']} solutions, median {row['seconds']:.6f}s",flush=True)
    except KeyboardInterrupt:
        print('중단: 완료된 측정만 저장합니다.')
    if rows:
        with args.output.open('w',newline='',encoding='utf-8-sig') as f:
            writer = csv.DictWriter(f,fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    if len(rows)>=3:
        print('추정값 (실제 탐색 결과 아님):')
        print(json.dumps(predict(rows,args.target),ensure_ascii=False,indent=2))

if __name__ == '__main__': main()
