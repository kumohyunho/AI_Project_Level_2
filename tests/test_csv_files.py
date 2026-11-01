"""CSV 번호 증가와 기존 파일 보존을 실제 임시 폴더에서 검사한다."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from nqueens.ui.csv_files import next_csv_path, open_numbered_csv


class CsvFilesTest(unittest.TestCase):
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

    def test_selected_numbered_name_and_other_files(self):
        with TemporaryDirectory() as folder:
            base = Path(folder)/'algorithm_comparison_3.csv'
            base.write_text('old')
            (Path(folder)/'other_99.csv').touch()
            (Path(folder)/'algorithm_comparison_100.txt').touch()
            self.assertEqual(next_csv_path(base).name,'algorithm_comparison_4.csv')

    def test_first_save(self):
        with TemporaryDirectory() as folder:
            self.assertEqual(next_csv_path(Path(folder)/'results.csv').name,'results_1.csv')

    def test_concurrent_creation_retries_without_overwrite(self):
        with TemporaryDirectory() as folder:
            base = Path(folder)/'results.csv'
            original = Path.open
            collided = []
            def racing_open(path, *args, **kwargs):
                if not collided:
                    collided.append(path)
                    path.write_bytes(b'other writer')
                return original(path, *args, **kwargs)
            with patch.object(Path,'open',racing_open):
                with open_numbered_csv(base) as stream:
                    self.assertEqual(Path(stream.name).name,'results_2.csv')
            self.assertEqual(collided[0].read_bytes(),b'other writer')
