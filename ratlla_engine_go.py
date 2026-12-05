"""RATLLA: motor de joc independent, sense interfície gràfica."""
GO_N = 9
GO_NB = []
for _i in range(GO_N * GO_N):
  _r, _c = divmod(_i, GO_N)
  GO_NB.append([_r2 * GO_N + _c2 for _r2, _c2 in
                ((_r - 1, _c), (_r + 1, _c), (_r, _c - 1), (_r, _c + 1))
                if 0 <= _r2 < GO_N and 0 <= _c2 < GO_N])


def go_group(board, i):
  """Retorna (pedres del grup, llibertats) del grup que conté la pedra 'i'."""
  color = board[i]
  stack = [i]
  seen = {i}
  libs = set()
  while stack:
    x = stack.pop()
    for n in GO_NB[x]:
      v = board[n]
      if v == 0:
        libs.add(n)
      elif v == color and n not in seen:
        seen.add(n)
        stack.append(n)
  return seen, libs


def go_play(board, i, color):
  """Posa una pedra. Retorna (tauler nou, captures) o None si és suïcidi/ocupat."""
  if board[i]:
    return None
  b = board[:]
  b[i] = color
  opp = 3 - color
  cap = 0
  for n in GO_NB[i]:
    if b[n] == opp:
      grp, libs = go_group(b, n)
      if not libs:
        for x in grp:
          b[x] = 0
        cap += len(grp)
  grp, libs = go_group(b, i)
  if not libs:
    return None
  return b, cap


def go_area(board):
  """Punts per àrees: pedres + territori envoltat només per un color."""
  black = white = 0
  seen = set()
  for i, v in enumerate(board):
    if v == 1:
      black += 1
    elif v == 2:
      white += 1
    elif i not in seen:
      region = [i]
      seen.add(i)
      borders = set()
      k = 0
      while k < len(region):
        for n in GO_NB[region[k]]:
          nv = board[n]
          if nv == 0:
            if n not in seen:
              seen.add(n)
              region.append(n)
          else:
            borders.add(nv)
        k += 1
      if borders == {1}:
        black += len(region)
      elif borders == {2}:
        white += len(region)
  return black, white


class Go:
  KOMI = 7.5
  MAX_MOVES = 160            # si s'arriba aquí, la partida es puntua tal com està

  def __init__(self):
    self.board = [0] * (GO_N * GO_N)
    self.cur = 1               # 1 = negres (comencen), 2 = blanques
    self.passes = 0
    self.winner = None
    self.draw = False
    self.move_count = 0
    self.last_move = None      # índex de la casella (None = ha passat)
    self.caps = {1: 0, 2: 0}   # pedres capturades per cada color
    self.history = {tuple(self.board)}
    self.stack = []
    self.score_text = ""

  @property
  def turn(self):
    return "B" if self.cur == 1 else "W"

  def is_legal(self, i, color=None):
    res = go_play(self.board, i, color or self.cur)
    return res is not None and tuple(res[0]) not in self.history

  def snapshot(self):
    return dict(
        board=self.board[:], cur=self.cur, turn=self.turn,
        passes=self.passes, caps=dict(self.caps),
        history=set(self.history), move_count=self.move_count,
        last_move=self.last_move)

  def undo_one(self):
    if not self.stack:
      return False
    s = self.stack.pop()
    self.board = s["board"]
    self.cur = s["cur"]
    self.passes = s["passes"]
    self.caps = s["caps"]
    self.history = s["history"]
    self.move_count = s["move_count"]
    self.last_move = s["last_move"]
    self.winner = None
    self.score_text = ""
    return True

  def handle_click(self, i, role):
    if self.winner or self.turn != role:
      return False
    res = go_play(self.board, i, self.cur)
    if res is None or tuple(res[0]) in self.history:
      return False
    snap = self.snapshot()
    nb, cap = res
    self.board = nb
    self.caps[self.cur] += cap
    self.history.add(tuple(nb))
    self.passes = 0
    self.cur = 3 - self.cur
    self.move_count += 1
    self.last_move = i
    self.stack.append(snap)
    self.check_end()
    return True

  def pass_move(self, role):
    if self.winner or self.turn != role:
      return False
    snap = self.snapshot()
    self.passes += 1
    self.cur = 3 - self.cur
    self.move_count += 1
    self.last_move = None
    self.stack.append(snap)
    self.check_end()
    return True

  def check_end(self):
    if self.passes >= 2 or self.move_count >= self.MAX_MOVES:
      black, white = go_area(self.board)
      self.winner = "B" if black > white + self.KOMI else "W"
      self.score_text = (
          f"Negres {black}  -  Blanques {white} + {self.KOMI} de komi")


# ---------------------------------------------------------------
# GO: BOT (heurística tàctica + simulacions a l'atzar als nivells alts)
# ---------------------------------------------------------------


