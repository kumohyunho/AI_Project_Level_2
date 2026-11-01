# 파일·클래스·함수 안내

코드의 정의 바로 위에도 같은 설명이 주석으로 작성되어 있습니다.

## main.py

프로그램 진입점: Tk 환경을 확인하고 메인 창의 이벤트 루프를 실행한다.

- `main`: GUI 모듈과 Tk 초기화 오류를 안내하고, 정상 실행 시 메인 이벤트 루프 종료 후 0을 반환한다.

## nqueens/__init__.py

탐색·게임 규칙·성능 분석·GUI를 구현하는 상위 Python 패키지이다.


## nqueens/analysis/__init__.py

탐색 성능 측정·비교·큰 N 예측을 제공하는 패키지이다.


## nqueens/analysis/comparison.py

동일 N·목표에서 탐색기를 반복 실행하고 성능 비교 결과를 집계한다.

- `compare_n`: 비교 조건을 검증하고 실행 순서를 회전해 반복 측정한 뒤 시간·탐색량 중앙값과 성공 횟수를 반환한다. 취소 시 None을 반환한다.

## nqueens/analysis/experiment.py

작은 N의 반복 측정과 로그 선형 회귀를 이용한 큰 N 외삽을 수행한다.

- `measure`: 기본 탐색기로 모든 해를 반복 계산하고 해 수와 시간 중앙값·최솟값·최댓값을 반환한다. 취소 시 None을 반환한다.
- `predict`: 최근 최대 5개의 양수 측정값을 사용해 측정 범위보다 큰 N의 해 수와 계산 시간을 추정한다.
- `predict.fit`: 지정한 측정 항목의 로그값을 N에 대해 선형 회귀하여 예측값·기울기·절편·결정계수를 반환한다.

## nqueens/core/__init__.py

탐색 알고리즘·이벤트·세션·후보 계산·대칭 분류를 제공하는 패키지이다.


## nqueens/core/algorithm_modes.py

선택한 알고리즘과 초기 배치를 공통 탐색 세션으로 연결한다.

- `algorithm_session`: 알고리즘 키, N, 초기 퀸 배열로 SearchSession을 만들어 반환한다.

## nqueens/core/bitmask.py

사용 열과 대각선 공격 마스크를 누적·이동하는 백트래킹 탐색기를 구현한다.

- `BitmaskSolver`: 사용 열과 대각선 공격 마스크를 누적·이동하는 백트래킹 탐색기이며 공통 Solver의 입력 검증과 통계를 사용한다.
- `BitmaskSolver.__init__`: 기본 탐색기의 초기 배치를 검증하고 이 알고리즘에서 사용하는 추가 통계 카운터를 초기화한다.
- `BitmaskSolver.steps`: 고정 퀸을 보존하며 모든 해를 열거하고 공통 Step 이벤트로 탐색 진행과 완료를 전달한다.
- `BitmaskSolver.steps.visit`: 안전 비트를 하나씩 선택하고 사용 열 및 좌우 대각선 마스크를 갱신해 다음 행을 탐색한다.

## nqueens/core/candidates.py

현재 보드의 공격 정보를 정수 비트마스크로 계산한다.

- `attack_masks`: 대상 행에서 다른 퀸들이 공격하는 열 마스크와 대각선 마스크를 각각 반환한다.
- `safe_mask`: N개 열 중 열·대각선 공격을 받지 않는 후보 열의 비트를 반환한다.

## nqueens/core/diagonal_skip.py

열과 대각선의 공격 칸을 후보에서 제외하는 백트래킹 탐색기를 구현한다.

- `DiagonalSkipSolver`: 열과 대각선의 공격 칸을 후보에서 제외하는 백트래킹 탐색기이며 공통 Solver의 입력 검증과 통계를 사용한다.
- `DiagonalSkipSolver.__init__`: 기본 탐색기의 초기 배치를 검증하고 이 알고리즘에서 사용하는 추가 통계 카운터를 초기화한다.
- `DiagonalSkipSolver.candidate_events`: 열·대각선 공격 마스크로 후보를 제외하며 생략 이벤트를 내보내고, 최종 안전 후보 마스크를 반환한다.
- `DiagonalSkipSolver.steps`: 고정 퀸을 보존하며 모든 해를 열거하고 공통 Step 이벤트로 탐색 진행과 완료를 전달한다.
- `DiagonalSkipSolver.steps.visit`: 안전 후보 비트만 꺼내 배치하고 재귀 탐색 후 제거하며, 고정 행은 변경하지 않는다.

## nqueens/core/min_conflicts.py

무작위 재시작과 최소 충돌 이동으로 해 하나를 찾는 지역 탐색을 구현한다.

- `MinConflictsSolver`: 모든 해 열거 대신 제한된 시도 안에 충돌 없는 배치 하나를 찾는 탐색기이다.
- `MinConflictsSolver.__init__`: 초기 퀸과 반복 한도를 검증하고 시드 기반 난수 생성기, 이동 통계 및 결과 상태를 준비한다.
- `MinConflictsSolver.conflicts_at`: 지정한 행·열의 퀸과 같은 열 또는 대각선을 공유하는 다른 퀸의 수를 계산한다.
- `MinConflictsSolver.steps`: 고정 퀸 이외의 행을 무작위 배치한 뒤 최소 충돌 열로 이동하고, 성공·한도 도달·N=2,3의 해 없음으로 종료한다.

## nqueens/core/mrv.py

안전한 후보가 가장 적은 미배치 행을 먼저 고르는 MRV 탐색 탐색기를 구현한다.

- `MRVSolver`: 안전한 후보가 가장 적은 미배치 행을 먼저 고르는 MRV 탐색 탐색기이며 공통 Solver의 입력 검증과 통계를 사용한다.
- `MRVSolver.__init__`: 기본 탐색기의 초기 배치를 검증하고 이 알고리즘에서 사용하는 추가 통계 카운터를 초기화한다.
- `MRVSolver.steps`: 고정 퀸을 보존하며 모든 해를 열거하고 공통 Step 이벤트로 탐색 진행과 완료를 전달한다.
- `MRVSolver.steps.visit`: 남은 행의 안전 후보 수를 비교해 최소 후보 행을 선택하고, 후보가 없으면 분기를 종료한다.

## nqueens/core/registry.py

GUI와 성능 비교가 공유하는 7종 탐색기 목록 및 생성 함수를 제공한다.

- `make_solver`: 알고리즘 키를 검증하고 N과 초기 배치를 전달하여 해당 탐색기 객체를 생성한다.

## nqueens/core/row_column_skip.py

점유 행과 사용 중인 열을 생략하는 백트래킹 탐색기를 구현한다.

- `RowColumnSkipSolver`: 점유 행과 사용 중인 열을 생략하는 백트래킹 탐색기이며 공통 Solver의 입력 검증과 통계를 사용한다.
- `RowColumnSkipSolver.__init__`: 기본 탐색기의 초기 배치를 검증하고 이 알고리즘에서 사용하는 추가 통계 카운터를 초기화한다.
- `RowColumnSkipSolver.steps`: 고정 퀸을 보존하며 모든 해를 열거하고 공통 Step 이벤트로 탐색 진행과 완료를 전달한다.
- `RowColumnSkipSolver.steps.visit`: 사용 열을 비트마스크로 제외하고 남은 열의 대각선 충돌을 검사하여 재귀 탐색한다.

## nqueens/core/row_skip.py

퀸이 배치된 행의 나머지 칸을 생략하는 백트래킹 탐색기를 구현한다.

- `RowSkipSolver`: 퀸이 배치된 행의 나머지 칸을 생략하는 백트래킹 탐색기이며 공통 Solver의 입력 검증과 통계를 사용한다.
- `RowSkipSolver.__init__`: 기본 탐색기의 초기 배치를 검증하고 이 알고리즘에서 사용하는 추가 통계 카운터를 초기화한다.
- `RowSkipSolver.steps`: 고정 퀸을 보존하며 모든 해를 열거하고 공통 Step 이벤트로 탐색 진행과 완료를 전달한다.
- `RowSkipSolver.steps.visit`: 행을 순서대로 탐색하며 고정 행은 건너뛰고, 안전한 배치 후 재귀 호출과 원상 복구를 수행한다.

## nqueens/core/selection.py

현재 배치와 가장 많이 일치하는 발견 해를 선택한다.

- `matching_queens`: 현재 배치에서 빈 행을 제외하고 정답과 퀸의 열 위치가 같은 행 수를 반환한다.
- `closest_solution`: 해 목록과 보드 크기를 검증하고 위치 일치 수, 선택적 가중치, 기존 순서로 우선순위를 정한다.

## nqueens/core/session.py

탐색 반복자, 진행 상태, 발견한 해와 누적 계산 시간을 관리한다.

- `SearchSession`: GUI와 독립적으로 탐색기의 실행·일시정지·중단 및 발견 해 목록을 관리한다.
- `SearchSession.__init__`: 알고리즘 기본값을 결정하고 탐색기·반복자·상태·해 목록·시간 통계를 초기화한다.
- `SearchSession.pause`: 실행 중인 탐색을 일시정지 상태로 바꾸되 반복자의 실행 위치는 보존한다.
- `SearchSession.resume`: 일시정지된 세션을 실행 상태로 바꾸어 다음 이벤트부터 이어갈 수 있게 한다.
- `SearchSession.stop`: 실행 또는 일시정지 중인 반복자를 닫고 중단 상태로 바꾸며 이미 발견한 해는 유지한다.
- `SearchSession.advance`: 실행 중 또는 일시정지의 한 단계 요청에서 다음 이벤트를 가져와 해·완료 상태와 계산 시간을 갱신한다.

## nqueens/core/solver.py

기본 DFS 백트래킹과 공통 탐색 이벤트, 입력 및 정답 검증을 정의한다.

- `Step`: 이벤트 종류, 보드 스냅샷, 검사 좌표를 보관하는 변경 불가능한 데이터 클래스이다.
- `Solver`: 행 우선으로 모든 칸을 확인하며 열·대각선 충돌을 가지치기하는 기본 탐색기이다.
- `Solver.__init__`: N과 초기 퀸의 좌표·상호 충돌을 검증하고 고정 배치와 탐색 통계를 초기화한다.
- `Solver.steps`: 한 번만 소비할 수 있는 제너레이터로 시도·충돌·배치·제거·정답·완료 이벤트를 순서대로 전달한다.
- `Solver.steps.visit`: 칸 인덱스를 행·열로 변환하여 배치와 미배치 분기를 재귀 탐색하고, 빈 행으로 끝나는 분기를 중단한다.
- `valid_solution`: 모든 행의 퀸이 범위 안에 있고 열 및 두 대각선을 공유하지 않는 완성 배치인지 반환한다.

## nqueens/core/symmetry.py

회전과 반사에 따른 정답 변환 및 대칭 그룹 분류를 제공한다.

- `transforms`: 좌우 반사 여부와 4회 회전을 조합하여 중복을 제거한 대칭 배치 집합을 반환한다.
- `symmetry_key`: 대칭 변환 중 사전식으로 가장 작은 튜플을 그룹 대표 키로 반환한다.
- `group_solutions`: 원래 정답들을 대칭 대표 키별 목록으로 묶은 사전을 반환한다. 테스트에서 분류와 해 보존을 검증한다.

## nqueens/game/__init__.py

퀸 퍼즐과 혼합 체스의 규칙·힌트·저장 복원을 제공하는 패키지이다.


## nqueens/game/chess.py

체스말 공격 범위와 퀸 퍼즐의 추가 배치 가능 위치를 계산한다.

- `attacks`: 말 종류와 좌표를 검증하고 자신의 칸을 제외한 공격 칸 집합을 캐시하여 반환한다. 말에 의한 차폐는 적용하지 않는다.
- `attack_union`: 배치된 모든 말의 공격 칸을 합집합으로 묶어 중복 없는 공격 범위를 반환한다.
- `queen_hints`: 현재 퀸의 공격 범위와 빈 행의 합법 추가 위치를 반환하며, 협동 모드에서는 정답으로 완성 가능한지도 검사한다.

## nqueens/game/hints.py

혼합 체스에서 다음 말의 선택지를 고려하는 한 수 앞 힌트를 계산한다.

- `recommend_move`: 합법 후보를 가상 배치해 다음 말 후보 수와 비공격 빈칸 수가 큰 위치를 추천한다. 게임 상태는 변경하지 않는다.

## nqueens/game/mixed.py

혼합 체스의 양방향 공격 검사, 무작위 말 순서, 점수와 되돌리기를 구현한다.

- `legal_cells_for`: 빈칸 중 기존 말에게 공격받지 않고 새 말도 기존 말을 공격하지 않는 위치 집합을 반환한다.
- `MixedPuzzle`: 혼합 퍼즐의 보드 크기·난수 시드·모드 등 변경하지 않을 문제 조건을 저장한다.
- `MixedGame`: 혼합 말 배치, 현재·다음 말, 난수 상태와 되돌리기 이력을 관리한다.
- `MixedGame.__init__`: 보드 크기를 검증하고 문제 시드로 난수 생성기를 준비해 현재 말과 다음 말을 선택한다.
- `MixedGame.points`: 현재 보드에 놓인 말들의 퍼즐 점수를 합산한다. 되돌리기 후에도 보드에서 다시 계산한다.
- `MixedGame.legal_cells`: 지정한 말 또는 현재 말이 합법적으로 배치될 수 있는 칸들을 반환한다.
- `MixedGame.click`: 게임 상태와 좌표·공격 규칙을 검증한 후 이력과 난수 상태를 저장하고 말을 배치하여 다음 말과 종료 상태를 갱신한다.
- `MixedGame.undo`: 마지막 배치 전 보드·현재 말·다음 말·난수 상태를 복원하고 수정 횟수를 증가시킨다.

## nqueens/game/model.py

5종 퀸 퍼즐의 생성, 사용자 배치, 협동 AI, 정답 공개와 점수를 관리한다.

- `Puzzle`: N·모드·정답 집합·고정 퀸·금지 칸·가중치를 묶는 변경 불가능한 문제 데이터이다.
- `Puzzle.value`: 배치된 퀸의 칸 가중치를 합산한다. 가중치가 없는 모드는 0을 반환한다.
- `Puzzle.optimum`: 문제의 정답 집합에서 가능한 최대 가중치 점수를 계산한다.
- `create_puzzle`: 유효한 전체 해 중 기준 해를 골라 풀 수 있는 고정·금지·가중치 조건을 만들고 조건에 맞는 정답을 묶는다.
- `Game`: 퀸 퍼즐의 배치와 소유자, 진행 상태, 조작 횟수 및 되돌리기 이력을 관리한다.
- `Game.__init__`: 빈 보드에 문제의 고정 퀸을 반영하고 사용자 플레이 상태와 통계를 초기화한다.
- `Game.compatible`: 주어진 부분 배치 또는 현재 배치의 퀸 위치를 모두 유지하는 정답 목록을 반환한다.
- `Game._validate`: 클릭 좌표가 보드 안인지, 고정 퀸의 행이나 배치 금지 칸을 변경하는지 검사한다.
- `Game.click`: 배치·이동·삭제를 검증하고 이력을 저장한다. 협동에서는 완성 불가능한 수를 거부하고 AI 차례로 전환한다.
- `Game.ai_move`: 현재 배치와 양립하는 첫 정답의 첫 빈 행에 퀸을 놓고 사용자 차례 또는 완료 상태로 바꾼다.
- `Game.undo`: 사용자 차례에 직전 보드와 소유자 배열을 복원한다. 협동에서는 사용자와 AI가 진행한 한 턴을 함께 되돌린다.
- `Game.is_solved`: 완성된 N-Queens 배치가 고정 퀸 및 금지 칸 조건까지 만족하는지 확인한다.
- `Game.reveal`: 현재 배치와 가장 비슷한 정답을 선택해 표시용 소유자와 일치 통계를 설정하고 공개 상태로 전환한다.
- `Game.score`: 완료한 게임에 한해 시간과 수정 횟수를 감점한 점수를 반환하며 최저 점수는 0이다.

## nqueens/game/storage.py

혼합 체스 문제 번호, JSON 저장·검증 복원, 조건별 최고 기록을 관리한다.

- `problem_code`: 보드 크기와 난수 시드를 M1 형식의 재현 가능한 문제 번호 문자열로 변환한다.
- `parse_problem`: 문제 번호의 형식과 N·시드 범위를 검사하여 MixedPuzzle을 복원한다.
- `snapshot`: 게임의 문제 번호, 순서 있는 배치, 말 정보, 상태·통계·경과 시간을 JSON 호환 사전으로 만든다.
- `restore`: 저장 정보를 검증하고 시드부터 배치를 재실행해 게임과 경과 시간을 복원한다. 잘못된 말 순서·좌표·통계는 거부한다.
- `default_directory`: 환경 변수로 지정한 경로 또는 운영체제별 기본 사용자 데이터 경로를 반환한다.
- `read_json`: 파일 크기를 제한하고 UTF-8 JSON을 읽으며 인코딩·JSON 형식 오류를 사용자용 ValueError로 변환한다.
- `atomic_json`: 같은 디렉터리의 임시 파일에 JSON을 기록·동기화한 후 교체하고 남은 임시 파일을 정리한다.
- `MixedStore`: 혼합 게임 저장 파일과 최고 기록 파일의 경로 및 읽기·쓰기 절차를 관리한다.
- `MixedStore.__init__`: 사용할 저장 디렉터리를 결정하고 게임 저장 및 최고 기록 JSON 파일 경로를 설정한다.
- `MixedStore.save`: 스냅샷을 복원 검증한 뒤 원자적 파일 교체로 저장하여 잘못된 상태가 기존 저장을 덮지 않게 한다.
- `MixedStore.load`: 저장 JSON을 읽고 검증된 게임 객체와 경과 시간을 반환한다.
- `MixedStore.records`: 최고 기록 파일의 버전·문제 번호·도움 조건·점수·말 수를 검사하고 기록 사전을 반환한다.
- `MixedStore.best`: 같은 문제의 힌트 미사용·사용 조건별 최고 점수를 반환하며 기록이 없으면 0으로 처리한다.
- `MixedStore.record`: 현재 점수가 같은 문제·힌트 조건의 기록을 넘을 때만 파일을 갱신하고 조건별 최고 점수를 반환한다.

## nqueens/ui/__init__.py

Tkinter 화면·보드·사용자 입력과 결과 표시를 제공하는 패키지이다.


## nqueens/ui/algorithm_dialog.py

7가지 탐색 알고리즘의 설명과 선택 적용 팝업을 제공한다.

- `AlgorithmDialog`: 현재 선택값을 임시로 편집하고 적용 또는 취소할 수 있는 알고리즘 선택 창이다.
- `AlgorithmDialog.__init__`: 알고리즘 목록과 설명, 적용·취소 버튼 및 키보드 동작을 구성하고 현재 선택에 초점을 맞춘다.
- `AlgorithmDialog.apply`: 탐색 중이 아니면 변경된 선택을 메인 창에 반영하고 팝업을 닫는다.
- `AlgorithmDialog.close`: 입력 독점을 해제하고 메인 창의 팝업 참조를 비운 뒤 선택 버튼으로 초점을 돌린다.

## nqueens/ui/app.py

메인 창에서 탐색·실험·플레이 화면을 연결하고 사용자 입력과 결과 표시를 조정한다.

- `App`: Tk 메인 창으로 탐색 세션, 실험 작업, 화면 전환 및 종료를 관리한다.
- `App.__init__`: 창 크기와 상태를 초기화하고 메뉴·화면·단축키·결과 큐 폴링을 연결한다.
- `App._style`: 공통 테마를 메인 창에 적용한다.
- `App._menu`: 파일·성능 비교·도움말·학습 확장 메뉴를 만들고 각 명령을 콜백에 연결한다.
- `App._build`: 탐색·성능 실험·퀸 플레이·혼합 체스 화면과 상단 이동 버튼을 구성한다.
- `App.play_busy`: 제외 대상으로 지정한 패널 이외에 문제 준비 또는 플레이 중인 패널이 있는지 반환한다.
- `App.open_mixed`: 혼합 체스 화면을 선택한다. GUI 테스트에서도 화면 이동 진입점으로 사용한다.
- `App._page_shortcut`: 현재 화면에 맞춰 F5의 시작 또는 Esc의 중단 동작을 해당 패널에 전달한다.
- `App.open_algorithm_selector`: 탐색 중이 아니면 알고리즘 선택 창을 열거나 기존 창을 앞으로 가져온다.
- `App._search_ui`: 알고리즘·N·속도 입력, 탐색 제어, 보드, 통계와 해 열람·저장 위젯을 배치한다.
- `App._experiment_ui`: 반복 측정의 범위와 중단·저장 버튼, 측정표 및 큰 N 예측 입력을 구성한다.
- `App._n_changed`: 유효한 새 N 입력을 감지하면 초기 퀸 배열을 새 크기로 만들고 이전 탐색 결과를 비운다.
- `App._clear_search_result`: 표시 이력과 예약 실행·세션·해 표시를 초기화하고 현재 초기 배치를 보드에 표시한다.
- `App._algorithm_changed`: 선택 알고리즘의 이름과 설명을 갱신하고 이전 탐색 결과를 초기화한다.
- `App._board_click`: 마우스 좌표를 보드의 행·열로 변환해 범위 안의 클릭을 초기 배치 처리로 전달한다.
- `App._set_initial_cell`: 대기 상태에서 해당 행의 퀸을 배치·이동·삭제하고 탐색 결과를 초기화한다.
- `App.comparison_busy`: 성능 비교 창이 존재하고 측정 중인지 반환한다.
- `App.open_comparison`: 성능 비교 창을 새로 열거나 이미 열린 창을 앞으로 가져온다.
- `App.busy`: 현재 탐색 세션이 실행 중이거나 일시정지 중인지 반환한다.
- `App._sync`: 탐색·플레이·실험 상태에 따라 버튼과 입력 위젯의 사용 가능 여부를 갱신하고 통계를 표시한다.
- `App._sync.enable`: 조건에 따라 위젯을 normal 또는 disabled 상태로 설정한다.
- `App._stats`: 알고리즘별 의미가 다른 배치·생략·이동 통계와 발견 해 수, 계산 및 경과 시간을 표시한다.
- `App.start`: N과 초기 퀸을 검증하여 새 세션을 만들고 보드·시간·해 선택 상태를 초기화한 뒤 탐색을 예약한다.
- `App._schedule`: 기존 탐색 예약을 취소하고 지정한 밀리초 후 다음 탐색 작업을 실행하도록 예약한다.
- `App._cancel_tick`: 남아 있는 탐색 after 예약을 취소하고 예약 식별자를 비운다.
- `App._tick`: 단계별 모드는 한 이벤트, 빠른 모드는 약 8ms 범위의 이벤트를 처리한 뒤 마지막 상태를 표시하고 다음 작업을 예약한다.
- `App._display_event`: 표시한 이벤트를 최근 이력에 저장하고 보드, 충돌 이유, 행·열 및 발견 해 수를 갱신한다.
- `App._finish`: 완료·중단 결과를 구분해 안내하고 발견한 해 중 종료 직전 배치와 가장 비슷한 해를 선택한다.
- `App.pause_resume`: 세션을 일시정지하거나 재개하고 예약 실행과 버튼 표시를 그 상태에 맞게 갱신한다.
- `App.single_step`: 일시정지 상태에서 이벤트 하나만 진행하며 완료하면 종료 처리를 수행한다.
- `App.stop`: 예약 실행과 탐색 반복자를 중단하고 현재까지 발견한 해를 부분 결과로 표시한다.
- `App.reset`: 필요한 사용자 확인 후 세션과 초기 퀸을 비우고 보드·통계 표시를 대기 상태로 돌린다.
- `App.open_symmetry`: 열람 가능한 발견 해가 있으면 완전탐색 완료 여부와 초기 조건을 대칭 분류 창에 전달한다.
- `App.navigate`: 발견한 해 목록의 선택 번호를 앞뒤로 순환 이동하고 선택한 해를 표시한다.
- `App.jump`: 사용자가 입력한 1부터 시작하는 해 번호를 검증하고 해당 해를 표시한다.
- `App.show_solution`: 선택된 정답 보드와 해 번호, 행별 퀸의 열 번호를 화면에 표시한다.
- `App._save_csv`: 저장 경로를 선택받아 UTF-8 BOM CSV에 헤더와 행들을 쓰고 성공 또는 파일 오류를 안내한다.
- `App.export_solutions`: 전체·부분·단일 해 여부와 알고리즘·초기 조건·1부터 시작하는 좌표를 포함해 발견 해 CSV를 저장한다.
- `App.start_experiment`: 동시 작업 여부를 확인하고 이전 측정값을 비운 뒤 측정 전용 작업 스레드를 시작한다.
- `App.start_experiment.worker`: N=4부터 선택한 최댓값까지 측정하고 진행·결과·종료·오류 메시지를 큐로 전달한다. Tk 위젯은 직접 갱신하지 않는다.
- `App.stop_experiment`: 실험 취소 이벤트를 설정하고 계산 정리 중임을 표시한다.
- `App._poll`: 메인 스레드에서 실험 메시지 큐를 비우며 측정표와 상태를 갱신하고 다음 폴링을 예약한다.
- `App.show_prediction`: 예측 N과 측정 조건을 검증한 뒤 해 수·시간 추정값, 회귀식과 결정계수를 표시한다.
- `App.export_measurements`: 실험이 끝난 측정 행들을 공통 CSV 저장 기능으로 내보낸다.
- `App.help`: 탐색 제어·해 열람·플레이와 측정 범위를 설명하는 도움말 창을 표시한다.
- `App.close`: 진행 작업이 있으면 종료 의사를 확인하고 플레이·측정·탐색의 예약과 작업을 종료한 뒤 창을 닫는다.

## nqueens/ui/board.py

탐색 보드와 이벤트 강조색 및 충돌선을 Canvas에 표시한다.

- `Board`: 보드 크기·퀸 배치·현재 이벤트를 보관하는 공통 탐색 표시 Canvas이다.
- `Board.__init__`: 기본 8×8 빈 보드와 Canvas를 준비하고 크기 변경 시 다시 그리도록 연결한다.
- `Board.show`: 보드 크기와 배치 스냅샷·이벤트를 저장한 후 화면을 다시 그린다.
- `Board.redraw`: 창 크기에 맞춰 격자·좌표·퀸·이벤트 강조색을 그리고 이벤트의 충돌 관계를 빨간 점선으로 표시한다.

## nqueens/ui/comparison_window.py

성능 비교 조건을 입력받고 작업 스레드의 측정 결과를 표와 그래프로 표시한다.

- `ComparisonWindow`: 알고리즘별 첫 해 또는 모든 해 탐색을 같은 조건에서 측정하는 독립 창이다.
- `ComparisonWindow.__init__`: 측정 상태와 취소 이벤트·결과 큐를 준비하고 UI와 주기적인 큐 조회를 시작한다.
- `ComparisonWindow._build`: 알고리즘·목표·N·반복 선택, 지표 전환, 그래프, 결과 표와 CSV 저장 UI를 구성한다.
- `ComparisonWindow._sync`: 측정 상태와 목표에 따라 입력·실행·중단·저장 및 최소 충돌 선택 가능 여부를 갱신한다.
- `ComparisonWindow._scope_changed`: 첫 해·모든 해 목표에 맞춰 최소 충돌 선택을 바꾸고 이전 결과를 비운다.
- `ComparisonWindow.start`: 동시 작업과 알고리즘 선택을 확인하고 측정 상태를 초기화한 뒤 비교 작업 스레드를 시작한다.
- `ComparisonWindow.start.progress`: 작업 스레드의 알고리즘·N·반복 진행 정보를 메시지 큐에 넣는다.
- `ComparisonWindow.start.worker`: N별 비교를 수행해 완료된 행과 종료·오류 메시지를 큐로 보내며 Tk 위젯을 직접 다루지 않는다.
- `ComparisonWindow.stop`: 취소 이벤트를 설정하여 현재 계산이 안전한 지점에서 멈추도록 요청한다.
- `ComparisonWindow._poll`: 메인 스레드에서 큐 메시지를 읽어 표·그래프·상태 및 메인 창의 사용 가능 상태를 갱신한다.
- `ComparisonWindow.draw`: 선택 지표의 실제 측정값을 선형 또는 로그 눈금으로 변환하여 축·눈금·알고리즘별 선과 범례를 그린다.
- `ComparisonWindow.draw.x`: N을 그래프 가로 좌표로 변환하며 측정 N이 하나이면 가운데에 배치한다.
- `ComparisonWindow.draw.y`: 선택 지표 값을 현재 눈금과 그래프 범위에 맞는 세로 좌표로 변환한다.
- `ComparisonWindow.export`: 완료된 비교 결과 사전 목록을 헤더가 있는 UTF-8 BOM CSV로 저장한다.
- `ComparisonWindow.shutdown`: 창 종료 상태를 표시하고 측정 취소와 큐 조회 예약 해제를 수행한다.
- `ComparisonWindow.close`: 측정 중이면 중단 여부를 확인하고, 측정이 끝났으면 창을 닫고 메인 창의 참조와 버튼 상태를 정리한다.

## nqueens/ui/conflict_display.py

화면이 표시할 충돌선 좌표를 이벤트 종류에 따라 계산한다.

- `conflict_segments`: 이벤트가 검사하거나 생략하는 칸과 충돌 퀸 사이의 선분 좌표 목록을 반환하며 열·대각선·행 생략의 의미를 구분한다.

## nqueens/ui/learning.py

탐색 기록 재생, 두 알고리즘의 이벤트 비교, 최소 충돌 성공률 실험 창을 제공한다.

- `conflicts`: 대상 칸과 같은 행·열·대각선의 다른 퀸 좌표와 충돌 이유를 반환한다.
- `Replay`: 메인 화면의 표시 이력을 복사해 실제 세션을 바꾸지 않고 재생하는 창이다.
- `Replay.__init__`: 기록 스냅샷·재생 보드·이동 버튼을 준비하고 첫 기록을 표시한다.
- `Replay.show`: 요청 인덱스를 기록 범위에 맞춰 보정하여 해당 이벤트와 현재 기록 번호를 표시한다.
- `Replay.toggle`: 자동 재생 여부를 전환하고 재생을 켜면 다음 기록 진행을 시작한다.
- `Replay.tick`: 창과 재생 상태를 확인하여 기록 하나를 진행하고 마지막 기록 전까지 100ms 간격으로 예약한다.
- `SideBySide`: 같은 초기 배치를 두 탐색기에 적용하여 이벤트 단위로 나란히 보여 주는 학습 창이다.
- `SideBySide.__init__`: 초기 배치와 알고리즘 선택기, 두 보드·통계, 실행 제어 및 주기적 진행을 준비한다.
- `SideBySide.start`: 선택한 두 탐색기의 새 이벤트 반복자를 만들고 발견 해 수를 초기화하여 실행을 시작한다.
- `SideBySide.toggle`: 두 탐색기의 자동 진행 여부를 함께 전환한다.
- `SideBySide.single`: 자동 진행을 멈추고 양쪽 반복자를 각각 한 이벤트씩 진행한다.
- `SideBySide.advance`: 각 탐색기의 다음 이벤트를 보드에 반영하고 해 수를 세며 종료된 반복자를 목록에서 비운다.
- `SideBySide.tick`: 실행 상태이면 양쪽 이벤트를 진행하고 80ms 뒤 다음 처리를 예약한다.
- `SuccessAnalysis`: 최소 충돌 탐색의 시드별 성공 여부·이동 수·계산 시간을 반복 측정하는 창이다.
- `SuccessAnalysis.__init__`: N과 반복 수 입력, 실행·중단 버튼 및 결과 텍스트 창과 주기 작업을 준비한다.
- `SuccessAnalysis.start`: N·반복 범위를 검증하고 결과를 비운 뒤 시드 0부터 반복 실험할 상태를 설정한다.
- `SuccessAnalysis.stop`: 현재 탐색 반복자를 닫고 성공률 분석의 실행 상태를 중단한다.
- `SuccessAnalysis.tick`: 약 8ms의 작업 단위 안에서 탐색 이벤트를 처리하고 시드별 결과·성공률·평균 이동·시간을 갱신한다.

## nqueens/ui/page_stack.py

상단 이동 버튼에 연결되는 여러 화면을 하나씩 표시한다.

- `PageStack`: 별도 탭 표시 없이 등록된 페이지 중 선택한 페이지만 보이게 하는 컨테이너이다.
- `PageStack.__init__`: 페이지 사전과 현재 선택을 초기화하고 화면이 컨테이너 크기에 맞게 늘어나도록 설정한다.
- `PageStack.add`: 페이지를 등록하고 첫 페이지이면 즉시 선택한다.
- `PageStack.select`: 인수가 없으면 현재 페이지 키를 반환하고, 페이지를 받으면 기존 화면을 숨긴 뒤 새 화면과 변경 이벤트를 표시한다.
- `PageStack.tabs`: 등록된 페이지 키들을 튜플로 반환한다. GUI 테스트에서 화면 구성 확인에 사용한다.

## nqueens/ui/play.py

퀸 퍼즐과 혼합 체스의 화면 입력, 문제 준비, 게임 진행 및 저장 기능을 연결한다.

- `PlayPanel`: 게임 규칙 객체를 GUI와 연결하고 문제 준비·사용자 및 AI 턴·타이머·결과 표시를 관리한다.
- `PlayPanel.__init__`: 일반 퀸 또는 혼합 전용 모드를 설정하고 저장소·게임·예약 상태를 준비한 뒤 화면을 만든다.
- `PlayPanel.busy`: 문제를 준비 중이거나 게임이 사용자·AI 차례로 진행 중인지 반환한다.
- `PlayPanel._build`: 모드·N·문제 제어, 보드·통계·되돌리기·공격 경로 및 혼합 저장·힌트 UI를 구성한다.
- `PlayPanel.other_work`: 다른 패널의 플레이나 메인 탐색·실험·성능 비교가 진행 중인지 검사한다.
- `PlayPanel.save_mixed`: 혼합 게임의 현재 경과 시간을 계산해 저장소에 저장하고 저장 결과 또는 오류를 표시한다.
- `PlayPanel.load_mixed`: 다른 작업과 현재 플레이를 확인한 뒤 저장 데이터를 검증 복원하여 해당 문제를 화면에 연결한다.
- `PlayPanel.record_best`: 혼합 게임의 현재 점수를 최고 기록에 반영하고 실패하면 저장 오류 안내를 남긴다.
- `PlayPanel.show_hint`: 플레이 중인 혼합 게임의 추천 칸을 구해 사용 횟수를 늘리고 보드와 추천 근거를 표시한다.
- `PlayPanel.clear_hint`: 보드의 추천 위치와 힌트 설명을 기본 상태로 초기화한다.
- `PlayPanel.toggle_paths`: 공격 경로 표시 선택을 보드에 전달하고 다시 그린다.
- `PlayPanel._cancel`: 이름으로 지정한 after 예약을 취소하고 해당 예약 식별자를 None으로 바꾼다.
- `PlayPanel.shutdown`: 문제 준비·AI 이동·시계 예약을 취소하고 준비 중인 탐색 세션을 중단한다.
- `PlayPanel.new_game`: 모드와 N에 따라 혼합 문제를 즉시 생성하거나 퀸 퍼즐용 전체 해 탐색을 시작한다.
- `PlayPanel._prepare`: 약 8ms씩 기본 해를 탐색하며 첫 해 계산 시간을 기록하고 완료 시 선택 모드의 퍼즐을 만든다.
- `PlayPanel._begin`: 새 게임 또는 복원 게임을 연결하고 시간·기록·규칙 설명·보드와 조작 상태를 초기 표시한다.
- `PlayPanel._clock`: 진행 중인 게임의 경과 시간과 통계를 갱신하고 100ms 후 다시 실행한다.
- `PlayPanel.retry`: 현재 문제 조건을 그대로 유지한 채 게임 상태를 초기화하여 같은 문제에 다시 도전한다.
- `PlayPanel.click`: 게임 규칙에 칸 클릭을 전달해 오류를 안내하거나 배치를 표시하고 완료·AI 차례 처리를 연결한다.
- `PlayPanel._ai`: 대기 중인 협동 AI의 퀸 한 개를 배치하고 보드 및 완료·사용자 차례 안내를 갱신한다.
- `PlayPanel._complete`: 시계를 멈추고 모드에 맞춰 혼합 점수, 가중치 최적값 비교 또는 도전 점수를 표시한다.
- `PlayPanel.undo`: 게임의 되돌리기를 실행하고 필요하면 시계를 재개하며 보드·결과·조작 상태를 갱신한다.
- `PlayPanel.reveal`: 퀸 게임을 정답 공개 상태로 바꾸고 유사 정답과 보존한 퀸 수를 표시하며 점수 집계에서 제외한다.
- `PlayPanel.stop`: 문제 준비와 예약 작업을 중단하고 현재 게임을 중단 상태로 바꾼 뒤 결과와 버튼을 갱신한다.
- `PlayPanel.refresh_stats`: 모드에 따라 배치 수·시간·수정 횟수·점수·현재와 다음 말·최고 기록을 화면에 표시한다.
- `PlayPanel.refresh`: 게임과 준비 상태에 따라 저장·힌트·시작·재도전·되돌리기·정답 공개 버튼을 갱신하고 통계를 표시한다.

## nqueens/ui/play_board.py

퀸 퍼즐 및 혼합 체스의 말·소유자·금지 칸·가중치·공격 범위를 표시한다.

- `PlayBoard`: 공통 Board를 확장하여 게임 규칙과 플레이 전용 표시를 반영하는 보드이다.
- `PlayBoard.__init__`: 게임·공격 경로·힌트 표시 상태와 칸 클릭 콜백을 준비한다.
- `PlayBoard._geometry`: 현재 Canvas 크기에서 칸 너비와 보드의 왼쪽·위쪽 시작 좌표를 계산한다.
- `PlayBoard._click`: 마우스 좌표를 유효한 보드 좌표로 바꾸어 등록된 게임 클릭 콜백을 호출한다.
- `PlayBoard.set_game`: 표시할 게임을 연결하고 모드와 보드 크기에 맞게 화면을 갱신한다.
- `PlayBoard.redraw`: 게임이 없으면 기본 보드를 그리고, 게임이 있으면 말·공격 범위·합법 위치·힌트·금지 칸·가중치를 함께 표시한다.

## nqueens/ui/scroll_frame.py

작은 창에서 통계와 조작 버튼을 세로 스크롤로 볼 수 있게 한다.

- `ScrollFrame`: Canvas 안에 내용 프레임을 배치하고 해당 영역의 마우스 휠만 처리하는 스크롤 컨테이너이다.
- `ScrollFrame.__init__`: 스크롤바와 내용 프레임, 크기 동기화, 운영체제별 휠 입력 및 파괴 시 정리 콜백을 연결한다.
- `ScrollFrame._on_mousewheel`: 포인터가 이 패널 위에 있을 때만 휠 입력을 스크롤 단위로 변환한다. 작은 입력은 누적하고 다른 패널은 움직이지 않는다.
- `ScrollFrame._cleanup_wheel`: 자신이 파괴될 때 최상위 창에 등록했던 휠 이벤트 바인딩을 해제한다.

## nqueens/ui/symmetry_window.py

발견 해를 대칭 그룹으로 분류하여 열람하고 CSV로 저장한다.

- `SymmetryWindow`: 원래 해 목록을 보존하면서 대칭 그룹과 그룹별 정답을 별도 보드에 표시하는 창이다.
- `SymmetryWindow.__init__`: 해 목록과 완료·초기 조건을 저장하고 그룹 표·보드·이동·내보내기 UI를 만든 뒤 분류 작업을 예약한다.
- `SymmetryWindow.build`: 한 번에 최대 150개 해를 그룹으로 묶고 완료 시 그룹별 발견 해 수와 대칭 수를 표시한다.
- `SymmetryWindow.select`: 선택된 그룹의 첫 정답으로 이동하여 표시한다.
- `SymmetryWindow.navigate`: 선택 그룹 안의 정답을 앞뒤로 순환 이동한다.
- `SymmetryWindow.show`: 현재 그룹의 선택 정답을 보드에 표시하고 그룹·정답 번호를 갱신한다.
- `SymmetryWindow.export`: 그룹 번호·구성원 번호·발견 그룹 크기·전체 대칭 수·1기반 열 좌표를 CSV로 저장한다.
- `SymmetryWindow.close`: 진행 중인 그룹 분류 예약을 취소하고 창을 닫는다.

## nqueens/ui/theme.py

공통 색상·글꼴·ttk 위젯 스타일과 상단 배너를 구성한다.

- `apply_theme`: 사용 가능한 한국어 글꼴을 선택하고 버튼·입력·메뉴 이동·표·스크롤바의 공통 색상과 상태별 스타일을 설정한다.
- `banner`: 제목·부제와 선택적 배지를 갖는 상단 배너 프레임을 만들어 배치하고 반환한다.

## tests/__init__.py

프로젝트의 알고리즘·게임·저장·GUI 자동 검증을 묶는 테스트 패키지이다.


## tests/test_algorithm_modes.py

알고리즘별 이벤트·탐색량·초기 조건 일치을 자동 검증한다.

- `AlgorithmModeTests`: 알고리즘별 이벤트·탐색량·초기 조건 일치에 대한 unittest 검사 사례를 묶는다.
- `AlgorithmModeTests.run_mode`: 선택 알고리즘을 완료까지 실행하여 세션과 수집한 이벤트 목록을 반환한다.
- `AlgorithmModeTests.test_same_answers_different_work_on_empty_board`: 기본 탐색과 행 생략이 같은 해를 반환하고 후보 확인·생략 횟수가 대응하는지 검사한다.
- `AlgorithmModeTests.test_after_placement_next_cell_vs_row_jump`: 배치 후 기본 탐색은 다음 칸을 검사하고 행 생략은 다음 행으로 넘어가는지 검사한다.
- `AlgorithmModeTests.test_fixed_input_same_problem`: 같은 고정 퀸 조건에서 두 탐색기의 해 목록과 개수가 일치하는지 검사한다.
- `AlgorithmModeTests.test_unknown_mode_rejected`: 등록되지 않은 알고리즘 키가 거부되는지 검사한다.

## tests/test_conflict_display.py

이벤트별 충돌선 계산을 자동 검증한다.

- `ConflictDisplayTests`: 이벤트별 충돌선 계산에 대한 unittest 검사 사례를 묶는다.
- `ConflictDisplayTests.test_skipped_candidates`: 열·대각선·마스크 이벤트의 충돌선 좌표가 제외 후보와 일치하는지 검사한다.
- `ConflictDisplayTests.test_row_skip_and_safe`: 행 생략의 충돌선과 안전 후보·완료 이벤트의 빈 충돌선 목록을 검사한다.

## tests/test_experiment.py

측정·취소·로그 선형 예측을 자동 검증한다.

- `ExperimentTests`: 측정·취소·로그 선형 예측에 대한 unittest 검사 사례를 묶는다.
- `ExperimentTests.test_measure`: N=8의 해 수 92개와 반복 수, 시간 중앙값의 범위를 검사한다.
- `ExperimentTests.test_cancel_before`: 측정 시작 전에 취소 요청이 있으면 결과 없이 중단하는지 검사한다.
- `ExperimentTests.test_cancel_during`: 측정 도중 취소 요청을 받으면 결과 없이 중단하는지 검사한다.
- `ExperimentTests.test_cancel_during.Cancel`: 호출 횟수로 측정 도중 취소를 흉내 내는 테스트용 객체이다.
- `ExperimentTests.test_cancel_during.Cancel.is_set`: 조회 횟수를 늘리고 다섯 번째 조회부터 취소 상태를 반환한다.
- `ExperimentTests.test_exact_exponential_fit`: 알려진 지수함수 자료에서 예측값과 결정계수, 최근 5개 표본 선택이 맞는지 검사한다.
- `ExperimentTests.test_fit_requirements`: 측정값 부족·잘못된 예측 범위를 거부하고 상수 자료를 올바르게 예측하는지 검사한다.

## tests/test_finish_selection.py

탐색 종료 시 유사 정답 선택을 자동 검증한다.

- `Value`: 화면 변수의 set/get을 대신하여 화면 없이 종료 처리 결과를 확인하는 테스트 객체이다.
- `Value.set`: 테스트용 화면 변수에 값을 저장한다.
- `Value.get`: 테스트용 화면 변수에 저장된 값을 반환한다.
- `FinishSelectionTests`: 탐색 종료 시 유사 정답 선택에 대한 unittest 검사 사례를 묶는다.
- `FinishSelectionTests.finish`: 최소한의 가짜 화면 객체로 App._finish를 실행하고 결과 객체를 반환한다.
- `FinishSelectionTests.test_fixed_queen_keeps_exact_current_solution_for_all_six_algorithms`: 6종 완전탐색의 종료 처리에서 현재 정답과 초기 고정 퀸이 유지되는지 검사한다.
- `FinishSelectionTests.test_partial_current_board_selects_maximum_matching_found_answer`: 부분 보드와 위치 일치 수가 최대인 발견 해를 종료 화면에 선택하는지 검사한다.
- `FinishSelectionTests.test_only_discovered_solutions_are_candidates`: 아직 발견하지 않은 해를 제외하고 발견 목록 안에서만 유사 정답을 선택하는지 검사한다.
- `FinishSelectionTests.test_empty_current_board_uses_last_nonempty_board`: 종료 화면이 비어 있으면 마지막 비어 있지 않은 보드를 유사도 기준으로 사용하는지 검사한다.
- `FinishSelectionTests.test_tie_keeps_discovery_order`: 유사도가 같은 정답에서는 먼저 발견한 해를 유지하는지 검사한다.
- `FinishSelectionTests.test_no_solution_restores_initial_board_after_completion`: 해가 없는 완료 상태에서 초기 배치와 해 없음 안내를 표시하는지 검사한다.

## tests/test_game.py

5종 퀸 퍼즐 규칙·협동·점수을 자동 검증한다.

- `GameTests`: 5종 퀸 퍼즐 규칙·협동·점수에 대한 unittest 검사 사례를 묶는다.
- `GameTests.setUpClass`: 여러 퍼즐 검사에서 공유할 N=4~10의 전체 정답 목록을 미리 계산한다.
- `GameTests.puzzle`: 지정 크기·모드·시드로 재현 가능한 테스트 퍼즐을 생성한다.
- `GameTests.test_all_modes_all_sizes_solvable`: N=4~10의 모든 퀸 퍼즐 모드가 조건을 만족하는 정답 집합을 유지하는지 검사한다.
- `GameTests.test_fixed_constraints_cannot_be_modified`: 고정 퀸의 삭제·이동을 거부하면서 나머지 퀸을 놓아 완성할 수 있는지 검사한다.
- `GameTests.test_blocked_has_no_wall_effect`: 금지 칸 배치는 거부하지만 금지 칸이 공격 경로를 막는 벽으로 작동하지 않는지 검사한다.
- `GameTests.test_click_move_delete_undo_and_conflict_rollback`: 클릭 배치·이동·삭제·되돌리기 통계와 충돌 입력 거부 시 상태 보존을 검사한다.
- `GameTests.test_any_valid_solution_accepted`: 모든 유효한 8-Queens 정답을 완료로 인정하고 시간 감점과 최저 점수를 계산하는지 검사한다.
- `GameTests.test_weighted_optimum_and_reveal`: 가중치 최대 점수와 정답 공개 결과를 검사하고 공개 상태가 점수 집계에서 제외되는지 확인한다.
- `GameTests.test_weighted_suboptimal_is_valid_completion`: 최적 점수가 아닌 유효 배치도 완료로 인정하고 최적값을 별도로 계산하는지 검사한다.
- `GameTests.test_coop_dead_end_rejected_atomically`: 협동 모드에서 완성 불가능한 수를 거부하며 보드·통계·이력을 변경하지 않는지 검사한다.
- `GameTests.test_coop_turn_and_pair_undo`: 사용자·AI 차례 전환과 AI 대기 중 입력 제한, 한 턴 단위 되돌리기를 검사한다.
- `GameTests.test_coop_completes_odd_and_even_sizes`: 홀수·짝수 크기의 협동 퍼즐이 기존 퀸을 보존하며 정상 완료되는지 검사한다.
- `GameTests.test_no_play_after_reveal_or_stop`: 정답 공개 또는 중단 후 추가 배치와 점수 집계가 제한되는지 검사한다.
- `GameTests.test_input_validation`: 지원하지 않는 퍼즐 모드·크기·정답 및 범위 밖 클릭을 거부하는지 검사한다.

## tests/test_gui.py

실제 Tk 창의 입력·탐색·플레이·저장·화면 구성을 자동 검증한다.

- `GuiTests`: 실제 Tk 창의 입력·탐색·플레이·저장·화면 구성에 대한 unittest 검사 사례를 묶는다.
- `GuiTests.setUp`: 임시 저장 경로와 실제 Tk 앱을 준비한다. 디스플레이가 없으면 해당 GUI 테스트를 건너뛴다.
- `GuiTests.tearDown`: 생성한 앱의 예약·세션·실험을 중단하고 Tk 창을 정리한다.
- `GuiTests.pump`: 최대 10초 동안 Tk 이벤트를 처리하며 지정 조건이 충족되는지 확인한다.
- `GuiTests.test_controls`: 실제 Tk 창에서 시작·일시정지·한 단계·중단·초기화·해 이동을 검사한다.
- `GuiTests.test_invalid_input`: 잘못된 N 입력에 오류를 알리고 탐색 세션을 만들지 않는지 검사한다.
- `GuiTests.test_experiment_prediction`: 실제 화면에서 N=4~6 측정값과 예측 결과 표시를 검사한다.
- `GuiTests.test_play_generation_coop_and_stop`: 협동 문제 준비·AI 턴·되돌리기·중단과 다른 탐색의 동시 실행 제한을 검사한다.
- `GuiTests.test_cancel_preparation`: 퍼즐용 전체 해 준비 중 중단하면 세션과 예약 상태가 정리되는지 검사한다.
- `GuiTests.test_algorithms_on_search_tab`: 탐색 화면의 기본·행·행열 생략 모드가 같은 초기 퀸의 해를 표시하는지 검사한다.
- `GuiTests.test_invalid_n_does_not_damage_initial_board`: 잘못된 N 입력 후에도 초기 보드 크기와 초기화 동작이 보존되는지 검사한다.
- `GuiTests.test_stop_chooses_current_solution`: 현재 화면에 표시된 발견 해가 탐색 중단 후에도 선택되는지 검사한다.
- `GuiTests.test_six_modes_and_comparison_graph`: 7종 선택과 첫 해 비교 결과, 모든 지표의 선형·로그 그래프 생성 및 동시 실행 제한을 검사한다.
- `GuiTests.test_min_conflicts_status_and_export`: 최소 충돌의 단일 해 상태·CSV 표시와 모든 해 비교에서의 선택 제외를 검사한다.
- `GuiTests.test_mixed_paths_score_undo_and_retry`: 혼합 화면의 말 예고·공격 경로·점수·되돌리기·완료·같은 문제 재도전을 검사한다.
- `GuiTests.test_v3_save_hint_problem_and_symmetry`: 실제 Tk에서 혼합 힌트·저장 복원과 8-Queens의 12개 대칭 그룹 표시를 검사한다.
- `GuiTests.test_mixed_page_navigation_and_guard`: 4개 화면과 이동 버튼 배치, 혼합 페이지 전환 시 상태 보존 및 동시 작업 제한을 검사한다.
- `GuiTests.test_algorithm_popup_apply_cancel_and_search`: 선택 팝업의 취소·적용과 비트마스크 탐색 결과 표시를 검사한다.
- `GuiTests.test_sidebar_mousewheel_over_child_and_outside`: 자식 위젯 위의 휠은 패널을 움직이고 바깥 휠은 무시하며 삭제 시 바인딩을 해제하는지 검사한다.

## tests/test_learning.py

충돌 이유 표시·난수 재현을 자동 검증한다.

- `LearningTests`: 충돌 이유 표시·난수 재현에 대한 unittest 검사 사례를 묶는다.
- `LearningTests.test_reasons`: 행·열·대각선의 충돌 이유를 구분하고 같은 퀸 자신은 제외하는지 검사한다.
- `LearningTests.test_seed_repeat`: 동일 난수 시드의 최소 충돌 탐색이 같은 이벤트 순서를 재현하는지 검사한다.

## tests/test_min_conflicts.py

최소 충돌 탐색·한도·상태·비교을 자동 검증한다.

- `MinConflictsTests`: 최소 충돌 탐색·한도·상태·비교에 대한 unittest 검사 사례를 묶는다.
- `MinConflictsTests.test_valid_solution_across_sizes_and_seeds`: 여러 N과 지정 시드에서 최소 충돌의 단일 해가 유효하고 성공 상태인지 검사한다.
- `MinConflictsTests.test_fixed_preserved_and_minimum_chosen`: 최소 충돌 탐색이 고정 퀸을 보존하고 각 이동에서 최소 충돌 열을 선택하는지 검사한다.
- `MinConflictsTests.test_bounded_failure_is_not_proof`: 한도 종료와 N=2,3의 해 없음 상태를 구분하고 이동 한도를 지키는지 검사한다.
- `MinConflictsTests.test_pause_step_stop_and_registry_removal`: 최소 충돌 세션 제어와 제거된 알고리즘 키의 등록·생성 거부를 검사한다.
- `MinConflictsTests.test_first_solution_comparison`: 7종의 첫 해 비교 성공 횟수를 검사하고 최소 충돌을 포함한 모든 해 비교를 거부하는지 확인한다.
- `MinConflictsTests.test_failed_run_visible_in_comparison`: 강제로 한도에 도달한 최소 충돌 실행이 성공 0회와 소요 시간으로 결과에 남는지 검사한다.

## tests/test_mixed.py

체스 공격 규칙·혼합 게임·공격 범위 표시을 자동 검증한다.

- `ChessTests`: 체스 공격 규칙·혼합 게임·공격 범위 표시에 대한 unittest 검사 사례를 묶는다.
- `ChessTests.test_attack_patterns_and_edges`: 6종 말의 공격 방향·범위·보드 경계와 자기 칸 제외를 검사한다.
- `ChessTests.test_paths_cross_but_mutual_attacks_rejected`: 공격 경로끼리의 교차는 허용하고 기존 말과 새 말 사이 양방향 공격은 거부하는지 검사한다.
- `ChessTests.test_random_play_score_and_pairwise_rules`: 여러 시드로 혼합 퍼즐을 진행하며 말 간 공격 금지·점수·종료 및 되돌리기를 검사한다.
- `ChessTests.test_failed_click_and_undo_preserve_random_sequence`: 실패한 클릭과 되돌리기·재배치가 현재 말·다음 말·난수 순서를 보존하는지 검사한다.
- `ChessTests.test_queen_hint_agrees_with_new_placement`: 퀸 추가 힌트의 합법 칸 집합이 실제 클릭 허용 결과와 일치하는지 검사한다.
- `ChessTests.test_overlay_paints_each_cell_once`: 가짜 Canvas 명령 기록으로 공격 칸을 중복 칠하지 않고 표시 해제 시 강조가 사라지는지 검사한다.

## tests/test_new_algorithms.py

추가 탐색기 정답·후보 선택·성능 비교을 자동 검증한다.

- `solutions`: 선택한 탐색기를 끝까지 실행하여 탐색기 객체와 발견한 해 목록을 반환한다.
- `NewAlgorithmTests`: 추가 탐색기 정답·후보 선택·성능 비교에 대한 unittest 검사 사례를 묶는다.
- `NewAlgorithmTests.test_all_solution_sets`: 대각선 생략·MRV·비트마스크의 해 집합이 기준 탐색과 같고 중복 없이 완료되는지 검사한다.
- `NewAlgorithmTests.test_fixed_queens_in_later_rows`: 뒤쪽 행에 고정된 퀸도 새 탐색기들의 전체 해에 반영되는지 검사한다.
- `NewAlgorithmTests.test_safe_candidates_and_mrv_selection`: 새 탐색기의 시도 후보가 안전하고 MRV가 최소 후보 수의 행을 고르는지 검사한다.
- `NewAlgorithmTests.test_invalid_and_single_use`: 초기 퀸 충돌 입력과 이미 소비한 탐색기의 재실행을 거부하는지 검사한다.
- `ComparisonTests`: 추가 탐색기 정답·후보 선택·성능 비교에 대한 unittest 검사 사례를 묶는다.
- `ComparisonTests.test_counts_and_timings`: 6종 비교의 해 수·시간 중앙값 범위와 배치·백트래킹 통계 관계를 검사한다.
- `ComparisonTests.test_cancel_before_and_during`: 비교 시작 전과 진행 콜백 중의 취소 요청이 결과 반환을 중단하는지 검사한다.
- `ComparisonTests.test_invalid_arguments`: 빈 목록·중복·미등록 알고리즘·범위 밖 N·지원하지 않는 반복 수를 거부하는지 검사한다.

## tests/test_row_column_skip.py

행열 생략 탐색의 정답·생략량·상태 제어을 자동 검증한다.

- `RowColumnSkipTests`: 행열 생략 탐색의 정답·생략량·상태 제어에 대한 unittest 검사 사례를 묶는다.
- `RowColumnSkipTests.test_empty_boards_same_solutions`: N=1~10에서 행 생략과 행열 생략의 해가 같고 후보 감소량이 열 생략 통계와 일치하는지 검사한다.
- `RowColumnSkipTests.test_occupied_columns_never_tried`: 고정 퀸을 보존하면서 사용 중인 열은 시도하지 않고 제외 통계가 일치하는지 검사한다.
- `RowColumnSkipTests.test_fixed_solutions`: 고정 퀸·해 없음·완성 배치 조건에서 행 생략과 행열 생략 결과가 일치하는지 검사한다.
- `RowColumnSkipTests.test_initial_conflicts_and_reuse_rejected`: 행열 생략의 초기 충돌과 탐색기 재사용을 거부하는지 검사한다.
- `RowColumnSkipTests.test_controls_and_factory`: 팩터리가 행열 생략 탐색기를 만들고 일시정지·단계 진행·재개·부분 해 중단을 처리하는지 검사한다.

## tests/test_row_skip.py

행 생략 탐색과 유사 정답 선택을 자동 검증한다.

- `SelectionTests`: 행 생략 탐색과 유사 정답 선택에 대한 unittest 검사 사례를 묶는다.
- `SelectionTests.test_completed_answer_kept`: 유사 정답 선택과 게임 정답 공개가 이미 완성된 정답을 그대로 유지하는지 검사한다.
- `SelectionTests.test_partial_matches_maximized`: 부분 배치와 충돌 배치에서도 기존 퀸의 위치 일치 수가 최대인 해를 선택하는지 검사한다.
- `SelectionTests.test_similarity_before_weight`: 가중치 점수보다 기존 퀸 위치의 유사도를 우선하여 정답을 선택하는지 검사한다.
- `RowSkipTests`: 행 생략 탐색과 유사 정답 선택에 대한 unittest 검사 사례를 묶는다.
- `RowSkipTests.test_matches_filtered_standard_solver`: 행 생략의 조건부 해가 기본 탐색 해에서 초기 퀸 조건으로 거른 집합과 일치하는지 검사한다.
- `RowSkipTests.test_row2_col1_always_preserved_and_skipped`: 고정한 2행 1열의 퀸을 모든 이벤트에서 유지하고 해당 행을 생략하는지 검사한다.
- `RowSkipTests.test_empty_equals_baseline`: 빈 보드의 행 생략 정답 순서와 개수가 기본 탐색과 같은지 검사한다.
- `RowSkipTests.test_full_board_no_attempts`: 이미 완성된 초기 보드는 후보 시도 없이 행 생략 후 정답·완료 이벤트를 내보내는지 검사한다.
- `RowSkipTests.test_conflict_vs_no_completion`: 초기 충돌 오류와 충돌은 없지만 완성할 해가 없는 결과를 구분하는지 검사한다.
- `RowSkipTests.test_pause_step_and_cancel`: 고정 퀸 세션의 일시정지·한 단계·중단에서 상태와 고정 배치가 유지되는지 검사한다.

## tests/test_solver.py

기본 탐색의 정답·이벤트·세션 제어을 자동 검증한다.

- `SolverTests`: 기본 탐색의 정답·이벤트·세션 제어에 대한 unittest 검사 사례를 묶는다.
- `SolverTests.test_counts_uniqueness_validity`: N=1~10의 알려진 해 수, 중복 없음, 정답 유효성과 배치·제거 횟수 일치를 검사한다.
- `SolverTests.test_independent_oracle`: 별도의 순열 열거와 퀸 쌍 검사로 만든 정답 집합을 기본 탐색의 전체 해와 비교한다.
- `SolverTests.test_event_sequence`: 시도·충돌·배치·제거 이벤트의 순서와 보드 변화, 마지막 완료 이벤트를 검사한다.
- `SolverTests.test_validation`: 범위를 벗어난 N과 정수가 아닌 N을 거부하는지 검사한다.
- `SolverTests.test_pause_step_resume`: 일시정지 중 상태 보존, 한 단계 진행, 재개 후 완료와 해 목록을 검사한다.
- `SolverTests.test_stop_partial`: 중단 시 발견한 해를 보존하고 이후 재개나 한 단계 요청으로 다시 진행하지 않는지 검사한다.
- `SolverTests.test_single_step_completion`: 일시정지 상태의 한 단계 실행만으로 N=1 탐색을 완료할 수 있는지 검사한다.
- `SolverTests.test_no_reuse`: 이미 끝난 기본 탐색기의 제너레이터를 다시 실행하면 오류가 발생하는지 검사한다.

## tests/test_v3.py

비트마스크 대칭 분류·혼합 저장·힌트을 자동 검증한다.

- `BitmaskSymmetryTests`: 비트마스크 대칭 분류·혼합 저장·힌트에 대한 unittest 검사 사례를 묶는다.
- `BitmaskSymmetryTests.test_eight_queens_groups_cover_exactly_92`: 8-Queens 92개 해가 12개 대칭 그룹으로 빠짐없이 분류되고 변환 해도 유효한지 검사한다.
- `BitmaskSymmetryTests.test_fixed_groups_only_contain_actual_answers`: 고정 퀸 조건의 대칭 분류에 실제 발견 해만 포함되어 고정 위치가 보존되는지 검사한다.
- `BitmaskSymmetryTests.test_counter_semantics`: 완전탐색과 최소 충돌에서 해당하는 통계만 채우고 의미가 다른 지표는 None으로 구분하는지 검사한다.
- `MixedPersistenceTests`: 비트마스크 대칭 분류·혼합 저장·힌트에 대한 unittest 검사 사례를 묶는다.
- `MixedPersistenceTests.setUp`: 임시 저장소와 시드 123의 혼합 게임을 준비한다.
- `MixedPersistenceTests.play`: 지정 횟수만큼 첫 합법 칸에 말을 놓아 저장·복원 검사용 진행 상태를 만든다.
- `MixedPersistenceTests.test_problem_code_and_invalid_codes`: 문제 번호의 왕복 변환과 잘못된 버전·크기·시드·형식 거부를 검사한다.
- `MixedPersistenceTests.test_save_restart_preserves_preview_history_and_next_draw`: 저장 복원 후 스냅샷·경과 시간·난수 상태·되돌리기와 이후 말 순서가 유지되는지 검사한다.
- `MixedPersistenceTests.test_invalid_file_does_not_mutate_game`: 잘못된 JSON 내용과 상태를 거부하며 기존 게임 스냅샷을 변경하지 않는지 검사한다.
- `MixedPersistenceTests.test_atomic_failure_preserves_old_save`: 파일 교체 실패 시 기존 저장 내용을 보존하고 임시 파일을 정리하는지 검사한다.
- `MixedPersistenceTests.test_records_same_problem_and_assistance_separated`: 최고 기록을 같은 문제와 힌트 사용 조건별로 분리하고 낮은 점수로 덮지 않는지 검사한다.
- `MixedPersistenceTests.test_stopped_load_resumes_and_completed_stays_finished`: 중단 저장은 플레이로 이어지고 완료 저장은 완료 상태로 복원되는지 검사한다.
- `MixedPersistenceTests.test_hint_is_legal_and_does_not_mutate_or_draw`: 추천 칸이 합법적이고 다음 말 후보 수가 최대이며 게임·난수 상태를 변경하지 않는지 검사한다.

## tools/run_benchmark.py

명령줄에서 기본 탐색의 반복 측정과 큰 N 예측 결과를 재현한다.

- `main`: 명령줄 옵션으로 N 범위·예측 대상·CSV 경로를 받아 측정하고 완료된 결과를 저장한 뒤 외삽 결과를 출력한다.

## tools/verify_large.py

화면 없이 N=11,12의 해 수·중복·정답 유효성을 추가 검증한다.

- `main`: N=11과 12를 끝까지 탐색해 2680개·14200개의 고유한 유효 해를 확인하고 경과 시간을 출력한다.