import math
import threading
import unittest
from nqueens.analysis.experiment import measure,predict

class ExperimentTests(unittest.TestCase):
    def test_measure(self):
        r = measure(8,threading.Event())
        self.assertEqual(r['count'],92)
        self.assertEqual(r['repeats'],3)
        self.assertGreater(r['seconds'],0)
        self.assertLessEqual(r['min_seconds'],r['seconds'])
        self.assertLessEqual(r['seconds'],r['max_seconds'])

    def test_cancel_before(self):
        cancel = threading.Event()
        cancel.set()
        self.assertIsNone(measure(10,cancel))

    def test_cancel_during(self):
        class Cancel:
            calls = 0
            def is_set(self):
                self.calls += 1
                return self.calls > 4
        self.assertIsNone(measure(10,Cancel()))

    def test_exact_exponential_fit(self):
        rows = [{'n':n,'count':math.exp(2+.5*n),'seconds':math.exp(-4+.7*n)} for n in range(4,10)]
        r = predict(rows,12)
        self.assertAlmostEqual(r['count']['value'],math.exp(8))
        self.assertAlmostEqual(r['seconds']['value'],math.exp(4.4))
        self.assertAlmostEqual(r['count']['r2'],1)
        self.assertEqual(r['fit_ns'],[5,6,7,8,9])

    def test_fit_requirements(self):
        with self.assertRaises(ValueError): predict([],13)
        rows = [{'n':n,'count':2,'seconds':.1} for n in range(4,7)]
        with self.assertRaises(ValueError): predict(rows,6)
        self.assertAlmostEqual(predict(rows,7)['count']['value'],2)
