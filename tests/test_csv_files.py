"""CSV 번호 증가와 기존 파일 보존을 실제 임시 폴더에서 검사한다."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from nqueens.ui.csv_files import next_csv_path, open_numbered_csv


# 클래스 역할: 임시 폴더에서 CSV 연속 번호 생성과 기존 파일 보호를 검증한다.
class CsvFilesTest(unittest.TestCase):
    # 함수 기능: 기본 파일과 빠진 번호가 있어도 최대 번호 다음으로 저장하고 원본을 보존하는지 검사한다.
    def test_existing_base_and_gaps(self):
        with TemporaryDirectory() as folder:
            base = Path(folder)/'queens_N8_complete.csv'
            base.write_text('original')
            for n in (1,2,3,7):
                base.with_stem(f'{base.stem}_{n}').write_text('old')
            with open_numbered_csv(base) as stream:
                self.assertEqual(Path(stream.name).name,'queens_N8_complete_8.csv')
                stream.write('new')
            self.assertEqual(base.read_text(),'original')
            self.assertEqual(next_csv_path(base).name,'queens_N8_complete_9.csv')

    # 함수 기능: 선택한 이름의 번호를 분리하고 다른 기본 이름이나 확장자는 번호 계산에서 제외하는지 검사한다.
    def test_selected_numbered_name_and_other_files(self):
        with TemporaryDirectory() as folder:
            base = Path(folder)/'algorithm_comparison_3.csv'
            base.write_text('old')
            (Path(folder)/'other_99.csv').touch()
            (Path(folder)/'algorithm_comparison_100.txt').touch()
            self.assertEqual(next_csv_path(base).name,'algorithm_comparison_4.csv')

    # 함수 기능: 같은 이름의 CSV가 없는 폴더에서 첫 번호가 1인지 확인한다.
    def test_first_save(self):
        with TemporaryDirectory() as folder:
            self.assertEqual(next_csv_path(Path(folder)/'results.csv').name,'results_1.csv')

    # 함수 기능: 다른 저장 작업이 먼저 파일을 만든 상황을 흉내 내 다음 번호로 재시도하는지 검사한다.
    def test_concurrent_creation_retries_without_overwrite(self):
        with TemporaryDirectory() as folder:
            base = Path(folder)/'results.csv'
            original = Path.open
            collided = []
            # 함수 기능: 첫 파일 열기 직전에 다른 작성자의 파일을 생성하여 동시 저장 충돌을 재현한다.
            def racing_open(path, *args, **kwargs):
                if not collided:
                    collided.append(path)
                    path.write_bytes(b'other writer')
                return original(path, *args, **kwargs)
            with patch.object(Path,'open',racing_open):
                with open_numbered_csv(base) as stream:
                    self.assertEqual(Path(stream.name).name,'results_2.csv')
            self.assertEqual(collided[0].read_bytes(),b'other writer')
