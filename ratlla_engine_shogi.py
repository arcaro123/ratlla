"""RATLLA: motor de joc independent, sense interfície gràfica."""
import copy
SH_NAMES = {1:'P', 2:'L', 3:'C', 4:'S', 5:'O', 6:'A', 7:'T', 8:'R',
            9:'+P', 10:'+L', 11:'+C', 12:'+S', 13:'+A', 14:'+T'}
SH_PROM = {1:9, 2:10, 3:11, 4:12, 6:13, 7:14}
SH_BASE = {v:k for k,v in SH_PROM.items()}
SH_VALUE = {1:100,2:290,3:320,4:430,5:520,6:850,7:1000,8:20000,
            9:530,10:530,11:530,12:530,13:1050,14:1200}

class Shogi:
  def __init__(self):
    row = [2,3,4,5,8,5,4,3,2]
    self.board = [-p for p in row] + [0,-7,0,0,0,0,0,-6,0] + [-1]*9 + [0]*27 + [1]*9 + [0,6,0,0,0,0,0,7,0] + row
    self.side = 1
    self.hands = {1:{p:0 for p in range(1,8)}, -1:{p:0 for p in range(1,8)}}
    self.selected = None
    self.sel_moves = []
    self.promotion = []
    self.winner = None
    self.draw = False
    self.draw_reason = ''
    self.move_count = 0
    self.last_move = None
    self.stack = []
    self.history = {self.key():1}

  @property
  def turn(self):
    return 'W' if self.side == 1 else 'B'

  def key(self):
    return (tuple(self.board), self.side, tuple(self.hands[1].values()), tuple(self.hands[-1].values()))

  def targets(self, f):
    p = self.board[f]
    if not p: return
    side = 1 if p > 0 else -1
    a = abs(p)
    gold = [(-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,0)]
    diag = [(-1,-1),(-1,1),(1,-1),(1,1)]
    orth = [(-1,0),(1,0),(0,-1),(0,1)]
    steps = {1:[(-1,0)],2:[],3:[(-2,-1),(-2,1)],4:diag+[(-1,0)],5:gold,
             6:[],7:[],8:diag+orth,9:gold,10:gold,11:gold,12:gold,13:orth,14:diag}[a]
    rays = {2:[(-1,0)],6:diag,7:orth,13:diag,14:orth}.get(a,[])
    r,c=divmod(f,9)
    for dr,dc in steps:
      rr,cc=r+dr*side,c+dc
      if 0<=rr<9 and 0<=cc<9 and self.board[rr*9+cc]*side<=0:
        yield rr*9+cc
    for dr,dc in rays:
      rr,cc=r+dr*side,c+dc
      while 0<=rr<9 and 0<=cc<9:
        t=rr*9+cc
        if self.board[t]*side>0: break
        yield t
        if self.board[t]: break
        rr+=dr*side; cc+=dc

  def checked(self, side):
    try: k=self.board.index(side*8)
    except ValueError: return True
    return any(k in self.targets(f) for f,p in enumerate(self.board) if p*side<0)

  def in_check(self): return self.checked(self.side)

  def pseudo(self):
    side=self.side
    for f,p in enumerate(self.board):
      if p*side<=0: continue
      a=abs(p)
      for t in self.targets(f):
        if abs(self.board[t])==8: continue
        r,tr=f//9,t//9
        if side==-1: r,tr=8-r,8-tr
        if a in SH_PROM and (r<3 or tr<3):
          if not ((a in (1,2) and tr==0) or (a==3 and tr<2)):
            yield (f,t,0)
          yield (f,t,SH_PROM[a])
        else: yield (f,t,0)
    for a,n in self.hands[side].items():
      if not n: continue
      for t,p in enumerate(self.board):
        if p: continue
        r,c=divmod(t,9)
        tr=r if side==1 else 8-r
        if (a in (1,2) and tr==0) or (a==3 and tr<2): continue
        if a==1 and any(self.board[i*9+c]==side for i in range(9)): continue
        yield (-a,t,0)

  def make(self,m):
    f,t,pr=m; side=self.side; cap=self.board[t]
    piece=self.board[f] if f>=0 else -f*side
    if f>=0: self.board[f]=0
    else: self.hands[side][-f]-=1
    if cap: self.hands[side][SH_BASE.get(abs(cap),abs(cap))]+=1
    self.board[t]=pr*side if pr else piece
    self.side=-side
    return (m,piece,cap)

  def unmake(self,rec):
    (f,t,pr),piece,cap=rec
    self.side=-self.side; side=self.side
    self.board[t]=cap
    if f>=0: self.board[f]=piece
    else: self.hands[side][-f]+=1
    if cap: self.hands[side][SH_BASE.get(abs(cap),abs(cap))]-=1

  def legal_moves(self, check_drop=True):
    out=[]; side=self.side
    for m in list(self.pseudo()):
      rec=self.make(m)
      legal=not self.checked(side)
      # La prohibició d'escac i mat directe amb un peó reintroduït.
      if legal and check_drop and m[0]==-1:
        king=self.board.index(self.side*8)
        if king in self.targets(m[1]) and not self.legal_moves(False): legal=False
      self.unmake(rec)
      if legal: out.append(m)
    return out

  def snapshot(self):
    return dict(board=self.board[:],side=self.side,turn=self.turn,hands=copy.deepcopy(self.hands),
                move_count=self.move_count,last_move=self.last_move,history=dict(self.history))

  def undo_one(self):
    if not self.stack: return False
    s=self.stack.pop(); s.pop('turn',None); self.__dict__.update(s)
    self.selected=None; self.sel_moves=[]; self.promotion=[]
    self.winner=None; self.draw=False; self.draw_reason=''
    return True

  def play(self,m):
    self.stack.append(self.snapshot()); self.make(m)
    self.last_move=m[:2]; self.move_count+=1
    self.selected=None; self.sel_moves=[]; self.promotion=[]
    key=self.key(); self.history[key]=self.history.get(key,0)+1
    if not self.legal_moves(): self.winner='W' if self.side==-1 else 'B'
    elif self.history[key]>=4:
      self.draw=True; self.draw_reason='Quatre posicions repetides'

  def handle_click(self,sq,my_role):
    if self.winner or self.draw or self.turn!=my_role or self.promotion: return False
    if self.selected is not None and sq>=0:
      moves=[m for m in self.sel_moves if m[1]==sq]
      if len(moves)>1: self.promotion=moves; return False
      if moves: self.play(moves[0]); return True
    if sq==self.selected: self.selected=None
    elif (sq<0 and self.hands[self.side].get(-sq,0)) or (sq>=0 and self.board[sq]*self.side>0): self.selected=sq
    else: self.selected=None
    self.sel_moves=[m for m in self.legal_moves() if m[0]==self.selected] if self.selected is not None else []
    return False

