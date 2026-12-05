"""RATLLA: motor de joc independent, sense interfície gràfica."""

CH_KNIGHT = [[] for _ in range(64)]
CH_KING = [[] for _ in range(64)]
CH_BISHOP_RAYS = [[] for _ in range(64)]
CH_ROOK_RAYS = [[] for _ in range(64)]


def _init_chess_tables():
  for sq in range(64):
    r, c = sq >> 3, sq & 7
    for dr, dc in ((1, 2), (2, 1), (-1, 2), (-2, 1),
                   (1, -2), (2, -1), (-1, -2), (-2, -1)):
      rr, cc = r + dr, c + dc
      if 0 <= rr < 8 and 0 <= cc < 8:
        CH_KNIGHT[sq].append(rr * 8 + cc)
    for dr in (-1, 0, 1):
      for dc in (-1, 0, 1):
        if dr or dc:
          rr, cc = r + dr, c + dc
          if 0 <= rr < 8 and 0 <= cc < 8:
            CH_KING[sq].append(rr * 8 + cc)
    for rays, dirs in (
        (CH_BISHOP_RAYS, ((1, 1), (1, -1), (-1, 1), (-1, -1))),
        (CH_ROOK_RAYS, ((1, 0), (-1, 0), (0, 1), (0, -1)))):
      for dr, dc in dirs:
        ray = []
        rr, cc = r + dr, c + dc
        while 0 <= rr < 8 and 0 <= cc < 8:
          ray.append(rr * 8 + cc)
          rr += dr
          cc += dc
        if ray:
          rays[sq].append(ray)


_init_chess_tables()

CH_START = ([-4, -2, -3, -5, -6, -3, -2, -4] + [-1] * 8 + [0] * 32
            + [1] * 8 + [4, 2, 3, 5, 6, 3, 2, 4])

# drets d'enroc: 1 = rei blanc, 2 = dama blanca, 4 = rei negre, 8 = dama negra
CH_CMASK = [15] * 64
CH_CMASK[60] = 12
CH_CMASK[56] = 13
CH_CMASK[63] = 14
CH_CMASK[4] = 3
CH_CMASK[0] = 7
CH_CMASK[7] = 11

CH_VAL = (0, 100, 320, 330, 500, 900, 0)
CH_MATE = 100000


def _build_pst():
  pst = {p: [0] * 64 for p in range(1, 7)}
  for sq in range(64):
    r, c = sq >> 3, sq & 7
    rr = 7 - r                                  # fila des del costat blanc
    cen = min(c, 7 - c) + min(rr, 7 - rr)       # 0..6: com de centrada
    pst[1][sq] = ((0, 0, 3, 8, 16, 28, 45, 0)[rr]
                  + (6 if c in (3, 4) and rr in (3, 4) else 0))
    pst[2][sq] = 8 * cen - 20
    pst[3][sq] = 4 * cen - 8
    pst[4][sq] = 10 if rr == 6 else 0
    pst[5][sq] = 2 * cen
    pst[6][sq] = (10 if c in (1, 2, 6) else 0) if rr == 0 else -15 * rr
  return pst


CH_PST_W = _build_pst()
CH_PST_B = {p: [t[sq ^ 56] for sq in range(64)] for p, t in CH_PST_W.items()}


class Chess:

  def __init__(self):
    self.board = list(CH_START)
    self.side = 1                  # 1 = blanques, -1 = negres
    self.castle = 15
    self.ep = -1                   # casella de captura al pas
    self.half = 0                  # semi-moviments sense captura ni peó
    self.kpos = [60, 4]            # reis: blanc, negre
    self.winner = None
    self.draw = False
    self.draw_reason = ""
    self.checkmate = False
    self.move_count = 0
    self.last_move = None          # (origen, destí)
    self.stack = []
    self.selected = None
    self.sel_moves = []
    self.promotion = []
    self.history = {}
    self.register_position()

  @property
  def turn(self):
    return "W" if self.side == 1 else "B"

  @staticmethod
  def from_fen(fen):
    g = Chess()
    parts = fen.split()
    g.board = [0] * 64
    r = c = 0
    for ch in parts[0]:
      if ch == "/":
        r += 1
        c = 0
      elif ch.isdigit():
        c += int(ch)
      else:
        p = "pnbrqk".index(ch.lower()) + 1
        g.board[r * 8 + c] = p if ch.isupper() else -p
        if p == 6:
          g.kpos[0 if ch.isupper() else 1] = r * 8 + c
        c += 1
    g.side = 1 if parts[1] == "w" else -1
    cs = parts[2]
    g.castle = ((1 if "K" in cs else 0) | (2 if "Q" in cs else 0)
                | (4 if "k" in cs else 0) | (8 if "q" in cs else 0))
    g.ep = (-1 if parts[3] == "-"
            else (8 - int(parts[3][1])) * 8 + "abcdefgh".index(parts[3][0]))
    g.history = {}
    return g

  def clone(self):
    c = Chess.__new__(Chess)
    c.board = self.board[:]
    c.side = self.side
    c.castle = self.castle
    c.ep = self.ep
    c.half = self.half
    c.kpos = self.kpos[:]
    return c

  # ---------- atacs ----------
  def attacked(self, sq, by):
    """La casella 'sq' està atacada per les peces del color 'by' (1 / -1)?"""
    b = self.board
    c = sq & 7
    if by == 1:
      if sq < 56:
        if c > 0 and b[sq + 7] == 1:
          return True
        if c < 7 and b[sq + 9] == 1:
          return True
    else:
      if sq >= 8:
        if c > 0 and b[sq - 9] == -1:
          return True
        if c < 7 and b[sq - 7] == -1:
          return True
    n = 2 * by
    for t in CH_KNIGHT[sq]:
      if b[t] == n:
        return True
    k = 6 * by
    for t in CH_KING[sq]:
      if b[t] == k:
        return True
    bq, rq, qq = 3 * by, 4 * by, 5 * by
    for ray in CH_BISHOP_RAYS[sq]:
      for t in ray:
        q = b[t]
        if q:
          if q == bq or q == qq:
            return True
          break
    for ray in CH_ROOK_RAYS[sq]:
      for t in ray:
        q = b[t]
        if q:
          if q == rq or q == qq:
            return True
          break
    return False

  def in_check(self):
    return self.attacked(self.kpos[0 if self.side == 1 else 1], -self.side)

  # ---------- generació de moviments ----------
  def gen(self, caps=False):
    """Moviments pseudo-legals (f, t, promoció, marca). caps = només captures."""
    b = self.board
    s = self.side
    out = []
    for f in range(64):
      p = b[f]
      if p * s <= 0:
        continue
      a = p if p > 0 else -p
      if a == 1:
        d = -8 if s == 1 else 8
        pr_rank = 0 if s == 1 else 7
        t = f + d
        if b[t] == 0:
          if (t >> 3) == pr_rank:
            out.extend(((f, t, 5, 0), (f, t, 4, 0), (f, t, 3, 0), (f, t, 2, 0)))
          elif not caps:
            out.append((f, t, 0, 0))
            if (f >> 3) == (6 if s == 1 else 1) and b[t + d] == 0:
              out.append((f, t + d, 0, 4))
        c = f & 7
        for dc in (-1, 1):
          if (dc < 0 and c == 0) or (dc > 0 and c == 7):
            continue
          t = f + d + dc
          q = b[t]
          if q * s < 0:
            if (t >> 3) == pr_rank:
              out.extend(((f, t, 5, 0), (f, t, 4, 0), (f, t, 3, 0), (f, t, 2, 0)))
            else:
              out.append((f, t, 0, 0))
          elif t == self.ep:
            out.append((f, t, 0, 1))
      elif a == 2:
        for t in CH_KNIGHT[f]:
          q = b[t]
          if q * s <= 0 and not (caps and q == 0):
            out.append((f, t, 0, 0))
      elif a == 6:
        for t in CH_KING[f]:
          q = b[t]
          if q * s <= 0 and not (caps and q == 0):
            out.append((f, t, 0, 0))
        if not caps:
          if s == 1 and f == 60:
            if (self.castle & 1 and b[61] == 0 and b[62] == 0 and b[63] == 4
                and not self.attacked(60, -1) and not self.attacked(61, -1)
                and not self.attacked(62, -1)):
              out.append((60, 62, 0, 2))
            if (self.castle & 2 and b[59] == 0 and b[58] == 0 and b[57] == 0
                and b[56] == 4 and not self.attacked(60, -1)
                and not self.attacked(59, -1) and not self.attacked(58, -1)):
              out.append((60, 58, 0, 3))
          elif s == -1 and f == 4:
            if (self.castle & 4 and b[5] == 0 and b[6] == 0 and b[7] == -4
                and not self.attacked(4, 1) and not self.attacked(5, 1)
                and not self.attacked(6, 1)):
              out.append((4, 6, 0, 2))
            if (self.castle & 8 and b[3] == 0 and b[2] == 0 and b[1] == 0
                and b[0] == -4 and not self.attacked(4, 1)
                and not self.attacked(3, 1) and not self.attacked(2, 1)):
              out.append((4, 2, 0, 3))
      else:
        rl = []
        if a != 4:
          rl.append(CH_BISHOP_RAYS[f])
        if a != 3:
          rl.append(CH_ROOK_RAYS[f])
        for rays in rl:
          for ray in rays:
            for t in ray:
              q = b[t]
              if q == 0:
                if not caps:
                  out.append((f, t, 0, 0))
              else:
                if q * s < 0:
                  out.append((f, t, 0, 0))
                break
    return out

  def make(self, m):
    f, t, pr, fl = m
    b = self.board
    s = self.side
    piece = b[f]
    cap = b[t]
    capsq = t
    if fl == 1:                                  # captura al pas
      capsq = t + 8 if s == 1 else t - 8
      cap = b[capsq]
      b[capsq] = 0
    b[t] = pr * s if pr else piece
    b[f] = 0
    if fl == 2:                                  # enroc curt
      b[f + 1] = b[f + 3]
      b[f + 3] = 0
    elif fl == 3:                                # enroc llarg
      b[f - 1] = b[f - 4]
      b[f - 4] = 0
    rec = (m, piece, cap, capsq, self.castle, self.ep, self.half)
    self.castle &= CH_CMASK[f] & CH_CMASK[t]
    self.ep = (f + t) >> 1 if fl == 4 else -1
    self.half = 0 if (piece == 1 or piece == -1 or cap) else self.half + 1
    if piece == 6:
      self.kpos[0] = t
    elif piece == -6:
      self.kpos[1] = t
    self.side = -s
    return rec

  def unmake(self, rec):
    m, piece, cap, capsq, castle, ep, half = rec
    f, t, pr, fl = m
    b = self.board
    b[f] = piece
    if fl == 1:
      b[t] = 0
      b[capsq] = cap
    else:
      b[t] = cap
    if fl == 2:
      b[f + 3] = b[f + 1]
      b[f + 1] = 0
    elif fl == 3:
      b[f - 4] = b[f - 1]
      b[f - 1] = 0
    if piece == 6:
      self.kpos[0] = f
    elif piece == -6:
      self.kpos[1] = f
    self.castle, self.ep, self.half = castle, ep, half
    self.side = -self.side

  def legal_moves(self):
    s = self.side
    ki = 0 if s == 1 else 1
    res = []
    for m in self.gen():
      rec = self.make(m)
      if not self.attacked(self.kpos[ki], -s):
        res.append(m)
      self.unmake(rec)
    return res

  # ---------- estat de la partida ----------
  def key(self):
    return (tuple(self.board), self.side, self.castle, self.ep)

  def register_position(self):
    k = self.key()
    n = self.history.get(k, 0) + 1
    self.history[k] = n
    if n >= 3:
      self.draw = True
      self.draw_reason = "Repetició de posició"

  def insufficient(self):
    pcs = [(abs(p), sq) for sq, p in enumerate(self.board)
           if p and abs(p) != 6]
    if not pcs:
      return True
    if len(pcs) == 1 and pcs[0][0] in (2, 3):
      return True
    if all(k == 3 for k, _ in pcs):
      colors = {((sq >> 3) + (sq & 7)) & 1 for _, sq in pcs}
      return len(colors) == 1
    return False

  def update_status(self):
    if not self.legal_moves():
      if self.in_check():
        self.winner = "B" if self.side == 1 else "W"
        self.checkmate = True
        self.draw = False
      else:
        self.draw = True
        self.draw_reason = "Rei ofegat"
      return
    if self.draw:
      return
    if self.half >= 100:
      self.draw = True
      self.draw_reason = "Regla dels 50 moviments"
    elif self.insufficient():
      self.draw = True
      self.draw_reason = "Material insuficient"

  def snapshot(self):
    return dict(
        board=self.board[:], side=self.side, turn=self.turn,
        castle=self.castle, ep=self.ep, half=self.half, kpos=self.kpos[:],
        move_count=self.move_count, last_move=self.last_move,
        history=dict(self.history))

  def undo_one(self):
    if not self.stack:
      return False
    s = self.stack.pop()
    self.board = s["board"]
    self.side = s["side"]
    self.castle = s["castle"]
    self.ep = s["ep"]
    self.half = s["half"]
    self.kpos = s["kpos"]
    self.move_count = s["move_count"]
    self.last_move = s["last_move"]
    self.history = s["history"]
    self.winner = None
    self.checkmate = False
    self.draw = False
    self.draw_reason = ""
    self.selected = None
    self.sel_moves = []
    return True

  def play(self, m):
    self.promotion = []
    snap = self.snapshot()
    self.make(m)
    self.stack.append(snap)
    self.last_move = (m[0], m[1])
    self.move_count += 1
    self.selected = None
    self.sel_moves = []
    self.register_position()
    self.update_status()

  def handle_click(self, sq, my_role):
    """Primer clic: tria la peça. Segon clic: la mou (si el moviment és legal)."""
    if self.winner or self.draw or self.turn != my_role:
      return False
    if self.promotion:
      return False
    if self.selected is not None:
      candidates = [m for m in self.sel_moves if m[1] == sq]
      if len(candidates) > 1:
        self.promotion = candidates
        return False
      if candidates:
        self.play(candidates[0])
        return True
    if sq == self.selected:
      self.selected = None
      self.sel_moves = []
    elif self.board[sq] * self.side > 0:
      self.selected = sq
      self.sel_moves = [m for m in self.legal_moves() if m[0] == sq]
    else:
      self.selected = None
      self.sel_moves = []
    return False


# ---------------------------------------------------------------
# ESCACS: BOT (negamax + alfa-beta + quiescence + aprofundiment iteratiu)
# ---------------------------------------------------------------


