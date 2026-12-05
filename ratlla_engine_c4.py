"""RATLLA: motor de joc independent, sense interfície gràfica."""
C4_COLS, C4_ROWS = 7, 6


class Connect4:
  """grid[col][fila], fila 0 = a baix. 1 = vermells (primer), 2 = grocs."""

  def __init__(self):
    self.grid = [[0] * C4_ROWS for _ in range(C4_COLS)]
    self.turn = 1
    self.winner = None
    self.win_cells = None
    self.draw = False
    self.move_count = 0
    self.last_move = None
    self.stack = []

  def snapshot(self):
    return dict(grid=[col[:] for col in self.grid], turn=self.turn,
                move_count=self.move_count, last_move=self.last_move)

  def undo_one(self):
    if not self.stack:
      return False
    s = self.stack.pop()
    self.grid = s["grid"]
    self.turn = s["turn"]
    self.move_count = s["move_count"]
    self.last_move = s["last_move"]
    self.winner = None
    self.win_cells = None
    self.draw = False
    return True

  def legal(self, c):
    return 0 <= c < C4_COLS and self.grid[c][C4_ROWS - 1] == 0

  def find_four(self, c, r, pl):
    for dc, dr in ((1, 0), (0, 1), (1, 1), (1, -1)):
      cells = [(c, r)]
      for sgn in (1, -1):
        x, y = c + dc * sgn, r + dr * sgn
        while 0 <= x < C4_COLS and 0 <= y < C4_ROWS and self.grid[x][y] == pl:
          cells.append((x, y))
          x, y = x + dc * sgn, y + dr * sgn
      if len(cells) >= 4:
        return cells
    return None

  def drop(self, c, pl):
    if self.winner or self.draw or pl != self.turn or not self.legal(c):
      return False
    snap = self.snapshot()
    r = self.grid[c].index(0)
    self.grid[c][r] = pl
    self.last_move = (c, r)
    cells = self.find_four(c, r, pl)
    if cells:
      self.winner = pl
      self.win_cells = cells
    elif all(self.grid[x][C4_ROWS - 1] != 0 for x in range(C4_COLS)):
      self.draw = True
    else:
      self.turn = 3 - pl
    self.move_count += 1
    self.stack.append(snap)
    return True


# ---------------------------------------------------------------
# 4 EN RATLLA: BOT (bitboards + negamax + TT + aprofundiment iteratiu)
# ---------------------------------------------------------------

C4_H = C4_ROWS + 1
C4_ORDER = [3, 2, 4, 1, 5, 0, 6]
C4_COLMASK = [((1 << C4_H) - 1) << (c * C4_H) for c in range(C4_COLS)]
C4_WSCORE = (0, 1, 6, 30, 0)

try:
  _popcount = int.bit_count
except AttributeError:
  def _popcount(x):
    return bin(x).count("1")


def _c4_windows():
  res = []
  for c in range(C4_COLS):
    for r in range(C4_ROWS):
      for dc, dr in ((1, 0), (0, 1), (1, 1), (1, -1)):
        cells = [(c + dc * k, r + dr * k) for k in range(4)]
        if all(0 <= x < C4_COLS and 0 <= y < C4_ROWS for x, y in cells):
          res.append(sum(1 << (x * C4_H + y) for x, y in cells))
  return res


C4_WINDOWS = _c4_windows()
C4_CENTER = sum(1 << (3 * C4_H + r) for r in range(C4_ROWS))


def c4_has4(p):
  m = p & (p >> C4_H)
  if m & (m >> (2 * C4_H)):
    return True
  m = p & (p >> (C4_H - 1))
  if m & (m >> (2 * (C4_H - 1))):
    return True
  m = p & (p >> (C4_H + 1))
  if m & (m >> (2 * (C4_H + 1))):
    return True
  m = p & (p >> 1)
  return bool(m & (m >> 2))


