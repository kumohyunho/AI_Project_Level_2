"""확장 보드. 공격 칸은 집합으로 합친 뒤 칸당 한 번만 칠한다."""
from .board import Board
from ..game.chess import PIECES, attack_union, queen_hints

class PlayBoard(Board):
    def __init__(self, master, on_click):
        self.game = None
        self.paths_visible = False
        self.hint_position = None
        self.on_click = on_click
        super().__init__(master)
        self.bind('<Button-1>', self._click)

    def _geometry(self):
        size = max(80,min(self.winfo_width(),self.winfo_height())-56)
        return size/self.n, (self.winfo_width()-size)/2, (self.winfo_height()-size)/2

    def _click(self,event):
        if not self.game: return
        cell,left,top = self._geometry()
        row,col = int((event.y-top)//cell),int((event.x-left)//cell)
        if 0 <= row < self.n and 0 <= col < self.n: self.on_click(row,col)

    def set_game(self,game):
        self.game = game
        self.show(game.puzzle.n, None if game.puzzle.mode == 'mixed' else game.board)

    def redraw(self):
        if not self.game:
            super().redraw()
            return
        self.delete('all')
        p = self.game.puzzle
        mixed = p.mode == 'mixed'
        pieces = self.game.pieces if mixed else {(r,c):'queen' for r,c in enumerate(self.game.board) if c >= 0}
        attacked,legal = frozenset(),frozenset()
        if self.paths_visible:
            if mixed: attacked,legal = attack_union(pieces,p.n),self.game.legal_cells()
            else: attacked,legal = queen_hints(self.game)
        cell,left,top = self._geometry()
        blocked = frozenset() if mixed else p.blocked
        weights = () if mixed else p.weights
        for r in range(p.n):
            for c in range(p.n):
                x,y = left+c*cell,top+r*cell
                color = '#e9f0f8' if (r+c)%2 == 0 else '#a8bdd6'
                if (r,c) in attacked: color = '#f2c7a5'
                if (r,c) in blocked: color = '#475569'
                tags = ('cell',f'cell_{r}_{c}') + (('attack',) if (r,c) in attacked else ())
                self.create_rectangle(x,y,x+cell,y+cell,fill=color,outline='white',tags=tags)
                if (r,c) in legal:
                    self.create_rectangle(x+3,y+3,x+cell-3,y+cell-3,outline='#147b57',width=3,tags='legal')
                if (r,c) == getattr(self,'hint_position',None):
                    self.create_oval(x+cell*.28,y+cell*.28,x+cell*.72,y+cell*.72,outline='#8b3db0',width=4,tags='hint')
                if (r,c) in blocked:
                    self.create_text(x+cell/2,y+cell/2,text='×',fill='white',font=('Arial',max(12,int(cell*.4))))
                if weights:
                    self.create_text(x+cell*.12,y+cell*.13,text=str(weights[r][c]),fill='#26354a',font=('Arial',max(9,int(cell*.18)),'bold'))
                if (r,c) in pieces:
                    kind = pieces[r,c]
                    owner = 'user' if mixed else self.game.owners[r]
                    fill = {'fixed':'#a76b08','ai':'#167965','answer':'#7656a3','user':'#233c64'}[owner]
                    self.create_oval(x+cell*.18,y+cell*.18,x+cell*.82,y+cell*.82,fill=fill,outline='')
                    self.create_text(x+cell/2,y+cell/2,text=PIECES[kind][1],fill='white',font=('Arial',max(10,int(cell*.32)),'bold'))
            self.create_text(left-16,top+(r+.5)*cell,text=str(r+1),fill='#334155',font=('Arial',11,'bold'))
            self.create_text(left+(r+.5)*cell,top-16,text=str(r+1),fill='#334155',font=('Arial',11,'bold'))
