# 폴더와 지원 파일 안내

- `nqueens`: 탐색, 게임, 분석과 GUI를 구현하는 Python 패키지의 상위 폴더이다.
- `nqueens/core`: 탐색 알고리즘, 공통 이벤트와 세션, 후보 계산 및 정답 처리를 구현한다.
- `nqueens/game`: 퀸 퍼즐과 혼합 체스의 규칙, 점수, 힌트 및 저장 복원을 구현한다.
- `nqueens/analysis`: 실제 탐색 성능 비교와 작은 N 측정 기반의 큰 N 예측을 구현한다.
- `nqueens/ui`: Tkinter 화면 구성과 입력 처리, 보드·통계·결과 표시를 구현한다.
- `tests`: 알고리즘·게임·저장·GUI의 자동 검사를 제공한다.
- `tools`: 화면 없이 측정과 큰 N 검증을 재현하는 명령줄 도구를 제공한다.
- `docs`: 사용·설계·변경 및 검증 기록과 코드 안내를 보관한다.
- `.vscode`: VS Code 실행·디버깅과 확장 추천 설정을 보관한다.

## Python 파일

Python 파일별 설명과 모든 함수·클래스 설명은 CODE_GUIDE_KO.md를 참고한다. 같은 내용이 각 코드의 정의 바로 위에도 주석으로 들어 있다.

## Python 이외의 파일

- `.gitignore`: 버전 관리에서 제외할 캐시 등의 경로 규칙이다.
- `.vscode/extensions.json`: 개발에 사용할 VS Code 확장을 추천한다.
- `.vscode/launch.json`: VS Code 디버거의 Python 실행 구성을 제공한다.
- `.vscode/settings.json`: VS Code의 프로젝트 편집기 설정이다.
- `README.md`: 프로젝트 사용법과 주요 기능 및 실행 안내이다.
- `docs/ALGORITHM.md`: 기존 프로젝트의 알고리즘 설명 문서이다.
- `docs/CHANGES.md`: 기존 프로젝트의 변경 이력 문서이다.
- `docs/CLEANUP.md`: 이전 정리에서 비활성 Python 파일 3개를 제외한 근거와 검증 기록이다.
- `docs/CODE_CLEANUP_KO.md`: 이번 정리의 삭제 항목, 보존 근거, 주석 범위와 검증 한계를 기록한다.
- `docs/CODE_GUIDE_KO.md`: 모든 Python 파일·클래스·함수의 역할을 모은 한국어 색인이다.
- `docs/FOLDER_GUIDE_KO.md`: 각 폴더와 Python 이외의 파일 역할을 안내한다.
- `docs/REQUIREMENTS_REVIEW.md`: 기존 프로젝트의 요구사항 검토 문서이다.
- `docs/V10.md`: 기존 프로젝트의 V10 변경 설명 문서이다.
- `docs/V9.md`: 기존 프로젝트의 V9 변경 설명 문서이다.
- `docs/VALIDATION.md`: 기존 프로젝트의 검증 안내 문서이다.
- `docs/annotation_baseline_test_output.txt`: 이번 수정 전 비교용 자동 검사 로그이다.
- `docs/annotation_test_output.txt`: 이번 수정 후 실행한 자동 검사 로그이다.
- `docs/bitmask_large_output.txt`: 이전 측정·예측·검증 결과를 보존한 텍스트 기록이다. 이번 검사 결과는 annotation_test_output.txt에 따로 기록한다.
- `docs/cleanup_test_output.txt`: 이전 측정·예측·검증 결과를 보존한 텍스트 기록이다. 이번 검사 결과는 annotation_test_output.txt에 따로 기록한다.
- `docs/comparison_sample.csv`: 기존 측정 예제 CSV이다. 과거 기록을 보존하며 이번 실행 결과와 구분한다.
- `docs/large_test_output.txt`: 이전 측정·예측·검증 결과를 보존한 텍스트 기록이다. 이번 검사 결과는 annotation_test_output.txt에 따로 기록한다.
- `docs/new_algorithms_large_output.txt`: 이전 측정·예측·검증 결과를 보존한 텍스트 기록이다. 이번 검사 결과는 annotation_test_output.txt에 따로 기록한다.
- `docs/row_column_large_output.txt`: 이전 측정·예측·검증 결과를 보존한 텍스트 기록이다. 이번 검사 결과는 annotation_test_output.txt에 따로 기록한다.
- `docs/sample_measurements.csv`: 기존 측정 예제 CSV이다. 과거 기록을 보존하며 이번 실행 결과와 구분한다.
- `docs/sample_prediction.txt`: 이전 측정·예측·검증 결과를 보존한 텍스트 기록이다. 이번 검사 결과는 annotation_test_output.txt에 따로 기록한다.
- `docs/test_output.txt`: 이전 측정·예측·검증 결과를 보존한 텍스트 기록이다. 이번 검사 결과는 annotation_test_output.txt에 따로 기록한다.
- `requirements.txt`: 추가 pip 의존성이 없으며 Tcl/Tk 구성 요소가 필요함을 안내한다.
- `run_windows.bat`: Windows에서 프로젝트 경로로 이동하여 Python 실행기를 선택하고 main.py를 실행한다.
