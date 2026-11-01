# 제출본 정리

메인 실행 경로에서 참조하지 않는 다음 세 파일을 삭제했습니다.
- nqueens/core/neighborhood_skip.py
- nqueens/ui/row_skip_window.py
- nqueens/ui/mixed_window.py

기존 탐색 7종과 통합 화면은 유지했습니다. .git 및 Python 캐시는 배포에서 제외합니다. docs의 과거 측정 로그는 당시 기록으로 보존하며 현재 기능 목록이 아닙니다.

삭제 후 검사: 97개 중 82개 통과, GUI 15개 건너뜀, 실패/오류 0개. 디스플레이 없는 환경이므로 GUI 동작은 추가 확인이 필요합니다.
