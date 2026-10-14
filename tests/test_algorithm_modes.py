import unittest
from nqueens.core.algorithm_modes import algorithm_session

class AlgorithmModeTests(unittest.TestCase):
    def run_mode(self,mode,n,initial):
        session = algorithm_session(mode,n,initial)
        events = []
        while session.state == 'running': events.append(session.advance())
        return session,events

    def test_same_answers_different_work_on_empty_board(self):
        for n in range(4,9):
            normal,ne = self.run_mode('standard',n,[-1]*n)
            skip,se = self.run_mode('row_skip',n,[-1]*n)
            self.assertEqual(normal.solutions,skip.solutions)
            self.assertGreater(normal.solver.attempts,skip.solver.attempts)
            self.assertGreater(normal.solver.occupied_checks,0)
            self.assertEqual(normal.solver.attempts-skip.solver.attempts,skip.solver.skipped_cells)
            self.assertTrue(any(e.kind=='occupied' for e in ne))
            self.assertTrue(any(e.kind=='skip' for e in se))

    def test_after_placement_next_cell_vs_row_jump(self):
        for mode in ('standard','row_skip'):
            session = algorithm_session(mode,4,[-1]*4)
            while session.advance().kind != 'place': pass
            following = session.advance()
            if mode == 'standard':
                self.assertEqual((following.kind,following.row,following.col),('try',0,1))
                self.assertEqual(session.advance().kind,'occupied')
            else:
                self.assertEqual(following.kind,'skip')
                following = session.advance()
                self.assertEqual((following.kind,following.row),('try',1))

    def test_fixed_input_same_problem(self):
        for initial,count in [([-1,0,-1,-1],1),([0,-1,-1,-1],0)]:
            normal,_ = self.run_mode('standard',4,initial)
            skip,_ = self.run_mode('row_skip',4,initial)
            self.assertEqual(normal.solutions,skip.solutions)
            self.assertEqual(len(normal.solutions),count)

    def test_unknown_mode_rejected(self):
        with self.assertRaises(ValueError): algorithm_session('unknown',4,[-1]*4)
