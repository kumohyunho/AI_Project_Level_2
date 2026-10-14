"""확장 보드: 고정 퀸, 금지 칸, 가중치, 사용자/AI 색 구분."""
from .board import Board

class PlayBoard(Board):
    def __init__(self, master, on_click):
        self.game = None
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
        self.show(game.puzzle.n, game.board)

    def redraw(self):
        super().redraw()
        if not self.game: return
        cell,left,top = self._geometry()
        p = self.game.puzzle
        for r,c in p.blocked:
            x,y = left+c*cell,top+r*cell
            self.create_rectangle(x+1,y+1,x+cell-1,y+cell-1,fill='#475569',outline='')
            self.create_text(x+cell/2,y+cell/2,text='×',fill='white',font=('Arial',max(12,int(cell*.4))))
        if p.weights:
            for r in range(p.n):
                for c in range(p.n):
                    self.create_text(left+(c+.12)*cell,top+(r+.13)*cell,text=str(p.weights[r][c]),
                                     fill='#26354a',font=('Arial',max(9,int(cell*.18)),'bold'))
        for r,c in enumerate(self.game.board):
            if c < 0: continue
            owner = self.game.owners[r]
            color = {'fixed':'#a76b08','ai':'#167965','answer':'#7656a3','user':'#233c64'}[owner]
            x,y = left+c*cell,top+r*cell
            self.create_oval(x+cell*.18,y+cell*.18,x+cell*.82,y+cell*.82,fill=color,outline='')
            self.create_text(x+cell/2,y+cell/2,text='Q',fill='white',font=('Arial',max(10,int(cell*.32)),'bold'))
