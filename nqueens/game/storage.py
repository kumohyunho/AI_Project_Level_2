# 파일 역할: 혼합 체스 문제 번호, JSON 저장·검증 복원, 조건별 최고 기록을 관리한다.
"""혼합 체스 문제 번호, 재현 가능한 저장, 조건별 최고 기록. JSON만 사용한다."""
import json
import math
import os
import re
import tempfile
from pathlib import Path
from .mixed import MixedGame,MixedPuzzle


# 함수 기능: 보드 크기와 난수 시드를 M1 형식의 재현 가능한 문제 번호 문자열로 변환한다.
def problem_code(puzzle):
    return f'M1-{puzzle.n}-{puzzle.seed:016X}'


# 함수 기능: 문제 번호의 형식과 N·시드 범위를 검사하여 MixedPuzzle을 복원한다.
def parse_problem(code):
    match = re.fullmatch(r'M1-(\d{1,2})-([0-9A-Fa-f]{1,16})',code.strip().upper())
    if not match:raise ValueError('문제 번호 형식: M1-8-000000000000007B')
    n,seed = int(match[1]),int(match[2],16)
    if not 4 <= n <= 10 or not 0 <= seed < 2**63:raise ValueError('지원하지 않는 문제 번호입니다.')
    return MixedPuzzle(n,seed)


# 함수 기능: 게임의 문제 번호, 순서 있는 배치, 말 정보, 상태·통계·경과 시간을 JSON 호환 사전으로 만든다.
def snapshot(game,elapsed):
    return {'version':1,'problem':problem_code(game.puzzle),
            'placements':[[r,c,kind] for (r,c),kind in game.pieces.items()],
            'current':game.current,'next':game.next_piece,'state':game.state,
            'moves':game.moves,'corrections':game.corrections,'hints_used':game.hints_used,'elapsed':elapsed}


# 함수 기능: 저장 정보를 검증하고 시드부터 배치를 재실행해 게임과 경과 시간을 복원한다. 잘못된 말 순서·좌표·통계는 거부한다.
def restore(data):
    try:
        if not isinstance(data,dict) or data['version'] != 1:raise ValueError('저장 버전을 확인하세요.')
        puzzle = parse_problem(data['problem'])
        placements = data['placements']
        if not isinstance(placements,list) or len(placements)>puzzle.n**2:raise ValueError('배치 목록 오류')
        game=MixedGame(puzzle)
        for item in placements:
            if not isinstance(item,list) or len(item)!=3:raise ValueError('좌표 형식 오류')
            r,c,kind=item
            if type(r) is not int or type(c) is not int or kind != game.current:raise ValueError('말 순서/좌표 오류')
            game.click(r,c)
        if data['current'] != game.current or data['next'] != game.next_piece:raise ValueError('예고 말 정보 오류')
        if data['state'] not in ('playing','stopped','completed'):raise ValueError('플레이 상태 오류')
        if (data['state']=='completed') != (game.state=='completed') and data['state']!='stopped':raise ValueError('종료 상태 오류')
        for key in ('moves','corrections','hints_used'):
            value=data[key]
            if type(value) is not int or not 0<=value<=10**9:raise ValueError('통계 오류')
            setattr(game,key,value)
        if game.moves<len(placements):raise ValueError('조작 수 오류')
        elapsed=data['elapsed']
        if type(elapsed) not in (int,float) or not math.isfinite(elapsed) or not 0<=elapsed<=10**9:raise ValueError('시간 오류')
        # 배치 순서 재생으로 난수 상태와 되돌리기 이력도 복원한다.
        # 중단 저장은 합법적인 후보가 남아 있으면 playing으로 이어간다.
        return game,float(elapsed)
    except (KeyError,TypeError,AttributeError) as exc:
        raise ValueError('저장 파일의 필수 정보가 잘못되었습니다.') from exc


# 함수 기능: 환경 변수로 지정한 경로 또는 운영체제별 기본 사용자 데이터 경로를 반환한다.
def default_directory():
    override=os.environ.get('NQUEENS_DATA_DIR')
    if override:return Path(override).expanduser()
    base=Path(os.environ['LOCALAPPDATA']) if os.name=='nt' and os.environ.get('LOCALAPPDATA') else Path.home()/'.local'/'share'
    return base/'NQueens'


# 함수 기능: 파일 크기를 제한하고 UTF-8 JSON을 읽으며 인코딩·JSON 형식 오류를 사용자용 ValueError로 변환한다.
def read_json(path):
    if path.stat().st_size>2_000_000:raise ValueError('저장 파일이 너무 큽니다.')
    try:
        with path.open(encoding='utf-8') as f:return json.load(f)
    except (UnicodeError,json.JSONDecodeError) as exc:raise ValueError('JSON 저장 파일을 읽을 수 없습니다.') from exc


# 함수 기능: 같은 디렉터리의 임시 파일에 JSON을 기록·동기화한 후 교체하고 남은 임시 파일을 정리한다.
def atomic_json(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,name=tempfile.mkstemp(prefix=path.name+'.',suffix='.tmp',dir=path.parent)
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f:
            json.dump(data,f,ensure_ascii=False,indent=2,allow_nan=False)
            f.flush();os.fsync(f.fileno())
        os.replace(name,path)
    finally:
        if os.path.exists(name):os.unlink(name)


# 클래스 역할: 혼합 게임 저장 파일과 최고 기록 파일의 경로 및 읽기·쓰기 절차를 관리한다.
class MixedStore:
    # 함수 기능: 사용할 저장 디렉터리를 결정하고 게임 저장 및 최고 기록 JSON 파일 경로를 설정한다.
    def __init__(self,directory=None):
        self.directory=Path(directory) if directory is not None else default_directory()
        self.save_path=self.directory/'mixed_save.json'
        self.records_path=self.directory/'mixed_records.json'

    # 함수 기능: 스냅샷을 복원 검증한 뒤 원자적 파일 교체로 저장하여 잘못된 상태가 기존 저장을 덮지 않게 한다.
    def save(self,game,elapsed):
        data=snapshot(game,elapsed)
        restore(data)  # 잘못된 상태로 기존 저장을 덮지 않는다.
        atomic_json(self.save_path,data)

    # 함수 기능: 저장 JSON을 읽고 검증된 게임 객체와 경과 시간을 반환한다.
    def load(self):
        return restore(read_json(self.save_path))

    # 함수 기능: 최고 기록 파일의 버전·문제 번호·도움 조건·점수·말 수를 검사하고 기록 사전을 반환한다.
    def records(self):
        if not self.records_path.exists():return {}
        data=read_json(self.records_path)
        if not isinstance(data,dict) or data.get('version')!=1 or not isinstance(data.get('records'),dict):
            raise ValueError('최고 기록 파일 형식 오류')
        for key,value in data['records'].items():
            if not isinstance(key,str) or not isinstance(value,dict):raise ValueError('기록 항목 오류')
            code,mode=key.rsplit('|',1)
            parse_problem(code)
            if mode not in ('solo','hint'):raise ValueError('기록 조건 오류')
            if type(value.get('score')) is not int or not 0<=value['score']<=900:raise ValueError('기록 점수 오류')
            if type(value.get('pieces')) is not int or not 0<=value['pieces']<=100:raise ValueError('기록 말 수 오류')
        return data['records']

    # 함수 기능: 같은 문제의 힌트 미사용·사용 조건별 최고 점수를 반환하며 기록이 없으면 0으로 처리한다.
    def best(self,puzzle):
        records=self.records();code=problem_code(puzzle)
        return {mode:records.get(code+'|'+mode,{}).get('score',0) for mode in ('solo','hint')}

    # 함수 기능: 현재 점수가 같은 문제·힌트 조건의 기록을 넘을 때만 파일을 갱신하고 조건별 최고 점수를 반환한다.
    def record(self,game):
        records=self.records();key=problem_code(game.puzzle)+('|hint' if game.hints_used else '|solo')
        old=records.get(key,{}).get('score',0)
        if game.points>old:
            records[key]={'score':game.points,'pieces':len(game.pieces)}
            atomic_json(self.records_path,{'version':1,'records':records})
        code=problem_code(game.puzzle)
        return {mode:records.get(code+'|'+mode,{}).get('score',0) for mode in ('solo','hint')}
