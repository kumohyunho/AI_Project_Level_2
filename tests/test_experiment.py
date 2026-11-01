# 파일 역할: 측정·취소·로그 선형 예측을 자동 검증한다.
import math
import threading
import unittest
from nqueens.analysis.experiment import measure,predict

# 클래스 역할: 측정·취소·로그 선형 예측에 대한 unittest 검사 사례를 묶는다.
class ExperimentTests(unittest.TestCase):
    # 함수 기능: N=8의 해 수 92개와 반복 수, 시간 중앙값의 범위를 검사한다.
    def test_measure(self):
        r = measure(8,threading.Event())
        self.assertEqual(r['count'],92)
        self.assertEqual(r['repeats'],3)
        self.assertGreater(r['seconds'],0)
        self.assertLessEqual(r['min_seconds'],r['seconds'])
        self.assertLessEqual(r['seconds'],r['max_seconds'])

    # 함수 기능: 측정 시작 전에 취소 요청이 있으면 결과 없이 중단하는지 검사한다.
    def test_cancel_before(self):
        cancel = threading.Event()
        cancel.set()
        self.assertIsNone(measure(10,cancel))

    # 함수 기능: 측정 도중 취소 요청을 받으면 결과 없이 중단하는지 검사한다.
    def test_cancel_during(self):
        # 클래스 역할: 호출 횟수로 측정 도중 취소를 흉내 내는 테스트용 객체이다.
        class Cancel:
            calls = 0
            # 함수 기능: 조회 횟수를 늘리고 다섯 번째 조회부터 취소 상태를 반환한다.
            def is_set(self):
                self.calls += 1
                return self.calls > 4
        self.assertIsNone(measure(10,Cancel()))

    # 함수 기능: 알려진 지수함수 자료에서 예측값과 결정계수, 최근 5개 표본 선택이 맞는지 검사한다.
    def test_exact_exponential_fit(self):
        rows = [{'n':n,'count':math.exp(2+.5*n),'seconds':math.exp(-4+.7*n)} for n in range(4,10)]
        r = predict(rows,12)
        self.assertAlmostEqual(r['count']['value'],math.exp(8))
        self.assertAlmostEqual(r['seconds']['value'],math.exp(4.4))
        self.assertAlmostEqual(r['count']['r2'],1)
        self.assertEqual(r['fit_ns'],[5,6,7,8,9])

    # 함수 기능: 측정값 부족·잘못된 예측 범위를 거부하고 상수 자료를 올바르게 예측하는지 검사한다.
    def test_fit_requirements(self):
        with self.assertRaises(ValueError): predict([],13)
        rows = [{'n':n,'count':2,'seconds':.1} for n in range(4,7)]
        with self.assertRaises(ValueError): predict(rows,6)
        self.assertAlmostEqual(predict(rows,7)['count']['value'],2)
