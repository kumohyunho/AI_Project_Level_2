# 파일 역할: CSV 파일을 기존 파일과 겹치지 않는 연속 번호 이름으로 생성한다.
"""같은 폴더·기본 이름의 최대 번호 다음으로 CSV를 저장한다."""
from pathlib import Path
import re


def next_csv_path(path):
    """기본 이름과 _숫자 이름을 검색하여 최대 번호+1 경로를 반환한다."""
    path = Path(path)
    stem = re.sub(r'_\d+$', '', path.stem)
    pattern = re.compile(re.escape(stem) + r'_(\d+)\.csv', re.IGNORECASE)
    maximum = 0
    for sibling in path.parent.iterdir():
        match = pattern.fullmatch(sibling.name)
        if match:
            maximum = max(maximum, int(match.group(1)))
    return path.with_name(f'{stem}_{maximum+1}.csv')


def open_numbered_csv(path):
    """덮어쓰기가 불가능한 x 모드로 생성한다. 동시 저장 시 다음 번호로 재시도한다."""
    while True:
        target = next_csv_path(path)
        try:
            return target.open('x', newline='', encoding='utf-8-sig')
        except FileExistsError:
            # 번호를 고른 직후 다른 저장이 완료되어도 기존 파일은 보호한다.
            continue
