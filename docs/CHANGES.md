# v8 변경 내역 · 사용자 첨부 ZIP 대비

## 수정
- docs/CHANGES.md
- .gitignore
- README.md
- docs/VALIDATION.md
- docs/test_output.txt
- nqueens/ui/app.py

## 추가
- docs/REQUIREMENTS_REVIEW.md
- tests/test_finish_selection.py

## 삭제
- docs/bitmask_large_output.txt
- docs/large_test_output.txt
- docs/new_algorithms_large_output.txt
- docs/row_column_large_output.txt
- nqueens/core/neighborhood_skip.py
- nqueens/ui/mixed_window.py
- nqueens/ui/row_skip_window.py

## 배포 정리
Git 이력 .git, __pycache__, .pyc/.pyo는 배포 ZIP에서 제외했습니다. 기존 사용자 Git 저장소의 .git을 삭제하라는 의미가 아닙니다.

## 최소 덮어쓰기
실행 오류 수정만 적용한다면 nqueens/ui/app.py를 덮어쓰세요. 정리까지 반영하려면 위 삭제 목록도 적용하세요. 검사 재현을 위해 새 tests/test_finish_selection.py도 복사하는 것을 권장합니다.
