import unittest
from types import SimpleNamespace
from nqueens.game.chess import PIECES, attacks, attack_union, queen_hints
from nqueens.game.mixed import MixedGame,MixedPuzzle
from nqueens.game.model import Puzzle,Game
from nqueens.ui.play_board import PlayBoard

class ChessTests(unittest.TestCase):
    def test_attack_patterns_and_edges(self):
        self.assertEqual(attacks('pawn',3,3,8),{(2,2),(2,4)})
        self.assertEqual(attacks('pawn',0,0,8),set())
        self.assertEqual(attacks('knight',0,0,8),{(1,2),(2,1)})
        self.assertEqual(attacks('king',0,0,8),{(0,1),(1,0),(1,1)})
        self.assertEqual(len(attacks('rook',3,3,8)),14)
        self.assertEqual(len(attacks('bishop',3,3,8)),13)
        self.assertEqual(attacks('queen',3,3,8),attacks('rook',3,3,8)|attacks('bishop',3,3,8))
        for kind in PIECES:
            self.assertNotIn((3,3),attacks(kind,3,3,8))

    def test_paths_cross_but_mutual_attacks_rejected(self):
        g=MixedGame(MixedPuzzle(8,5)); g.pieces={(0,0):'knight'};g.current='knight'
        # (0,2)는 서로 공격하지 않지만 (2,1) 공격 범위를 공유한다.
        self.assertTrue(attacks('knight',0,0,8)&attacks('knight',0,2,8))
        self.assertIn((0,2),g.legal_cells())
        g.click(0,2)
        self.assertEqual(len(g.pieces),2)
        self.assertIn((0,1),g.legal_cells())
        g.pieces={(3,3):'pawn'};g.current='rook'
        self.assertNotIn((2,2),g.legal_cells()) # 기존 폰이 새 말을 공격
        self.assertNotIn((0,3),g.legal_cells()) # 새 룩이 기존 폰을 공격

    def test_random_play_score_and_pairwise_rules(self):
        for seed in range(30):
            g=MixedGame(MixedPuzzle(8,seed))
            while g.state=='playing':
                g.click(*sorted(g.legal_cells())[0])
                placed=list(g.pieces.items())
                for i,(pos,kind) in enumerate(placed):
                    a=attacks(kind,*pos,8)
                    for other,otherkind in placed[i+1:]:
                        b=attacks(otherkind,*other,8)
                        self.assertNotIn(other,a);self.assertNotIn(pos,b)
                self.assertEqual(g.points,sum(PIECES[k][2] for k in g.pieces.values()))
                self.assertLessEqual(len(g.pieces),64)
            self.assertFalse(g.legal_cells())
            self.assertTrue(g.undo());self.assertEqual(g.state,'playing')
            self.assertTrue(g.legal_cells())

    def test_failed_click_and_undo_preserve_random_sequence(self):
        g=MixedGame(MixedPuzzle(8,123)); first=g.current; preview=g.next_piece; position=sorted(g.legal_cells())[0]
        before=g.rng.getstate()
        with self.assertRaises(ValueError):g.click(-1,0)
        self.assertEqual(g.rng.getstate(),before);self.assertEqual(g.current,first);self.assertEqual(g.next_piece,preview)
        g.click(*position); second=g.current; following=g.next_piece; points=g.points
        self.assertEqual(second,preview)
        self.assertTrue(g.undo()); self.assertEqual(g.current,first); self.assertEqual(g.next_piece,preview); self.assertEqual(g.points,0)
        g.click(*position);self.assertEqual(g.current,second);self.assertEqual(g.next_piece,following);self.assertEqual(g.points,points)
        again=MixedGame(g.puzzle);self.assertEqual(again.current,first)
        again.click(*position);self.assertEqual(again.current,second)
        g.state='stopped'
        with self.assertRaises(ValueError):g.click(7,7)
        self.assertFalse(g.undo())

    def test_queen_hint_agrees_with_new_placement(self):
        g=Game(Puzzle(8,'challenge',()))
        g.click(0,0);g.click(1,2)
        attacked,legal=queen_hints(g)
        self.assertEqual(attacked,attacks('queen',0,0,8)|attacks('queen',1,2,8))
        for r in range(2,8):
            for c in range(8):
                trial=Game(g.puzzle);trial.board=g.board.copy();trial.owners=g.owners.copy()
                try: trial.click(r,c); accepted=True
                except ValueError:accepted=False
                self.assertEqual((r,c) in legal,accepted)

    def test_overlay_paints_each_cell_once(self):
        # Canvas 명령 수준 검증. 실제 Tk 디스플레이 검증과는 별개다.
        g=Game(Puzzle(8,'challenge',()));g.click(0,0);g.click(1,2)
        rectangles=[]
        fake=SimpleNamespace(game=g,n=8,paths_visible=True,_geometry=lambda:(50,20,20),
            delete=lambda *_:rectangles.clear(),create_rectangle=lambda *a,**k:rectangles.append((a,k)),
            create_text=lambda *a,**k:None,create_oval=lambda *a,**k:None)
        PlayBoard.redraw(fake)
        cells=[(a,k) for a,k in rectangles if 'cell' in k.get('tags',())]
        self.assertEqual(len(cells),64)
        tagged=[(a,k) for a,k in cells if 'attack' in k['tags']]
        self.assertEqual(len(tagged),len(attack_union({(0,0):'queen',(1,2):'queen'},8)))
        self.assertEqual({k['fill'] for _,k in tagged},{'#f2c7a5'})
        fake.paths_visible=False;PlayBoard.redraw(fake)
        self.assertFalse(any('attack' in k.get('tags',()) or k.get('tags')=='legal' for _,k in rectangles))
