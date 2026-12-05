import asyncio
import base64
import zlib
import json
import math
import os
import random
import sys
import time

import pygame
from ratlla_cache import SurfaceCache

# "js" només existeix al navegador (pygbag). A l'ordinador no, i els modes
# local i contra l'ordinador funcionen igualment.
try:
  import js
  HAS_JS = True
except ImportError:
  js = None
  HAS_JS = False
  if sys.platform == "emscripten":
    try:
      import platform
      if hasattr(platform, "window"):
        js = platform
        HAS_JS = True
    except Exception:
      pass

pygame.init()
pygame.font.init()

# ---------------------------------------------------------------
# CONSTANTS GENERALS
# ---------------------------------------------------------------

# Taules: si la mateixa posició (amb el mateix torn) es repeteix aquest
# nombre de cops, la partida s'acaba en empat (només local i contra el bot).
REPETITIONS_FOR_DRAW = 3

# Si una partida arriba a aquest nombre de moviments sense guanyador, taules.
MAX_MOVES = 120

# Valor que el bot dóna a una taula per repetició. És negatiu a propòsit:
# així l'evita mentre no estigui clarament perdut.
DRAW_SCORE = -12

# Punts per guanyar a cada dificultat (una taula en dóna una cinquena part).
# Si has usat desfer o pista, només en cobres la meitat.
POINTS = {"easy": 10, "medium": 30, "hard": 100, "impossible": 300}

# Punts totals necessaris per poder jugar el nivell IMPOSSIBLE.
UNLOCK_POINTS = 2000

# Punts que costa demanar una pista (com més fort és el bot, més cara).
# Si uses una pista, la victòria només dona 1 punt.
HINT_COST = {"easy": 5, "medium": 15, "hard": 50, "impossible": 150, "local": 5}

# Desfer també costa punts, però bastant menys que una pista (aprox. 1/4).
UNDO_COST = {"easy": 2, "medium": 5, "hard": 15, "impossible": 40, "local": 2}

LEVELS = ("easy", "medium", "hard", "impossible")
LEVEL_INFO = {
    "easy": ("FÀCIL", "Es despista sovint"),
    "medium": ("MITJÀ", "Veu unes quantes jugades"),
    "hard": ("DIFÍCIL", "Molt difícil de guanyar"),
    "impossible": ("IMPOSSIBLE", "No falla mai"),
}


def is_locked(level):
  return level == "impossible" and SAVE["points"] < UNLOCK_POINTS


WIDTH, HEIGHT = 700, 750
HOME_SIZE = (1080, 850)
BOARD_SIZE = 550
OFFSET_X = (WIDTH - BOARD_SIZE) // 2
OFFSET_Y = 110

if HAS_JS:
  DISPLAY = pygame.display.set_mode(HOME_SIZE)
else:
  info = pygame.display.Info()
  initial_scale = max(0.5, min((info.current_w - 70) / HOME_SIZE[0], (info.current_h - 100) / HOME_SIZE[1], 1.6))
  DISPLAY = pygame.display.set_mode(tuple(int(n * initial_scale) for n in HOME_SIZE), pygame.RESIZABLE)
_GAME_SCREEN = pygame.Surface((WIDTH, HEIGHT))
_HOME_SCREEN = None
SCREEN = _GAME_SCREEN
VIEW = (0, 0, WIDTH, HEIGHT)
VIEW_SIZE = (WIDTH, HEIGHT)
SIDEBAR_VIEW = None


def select_screen(home=False):
  global SCREEN, _HOME_SCREEN, _FRAME_SURFACE, FRAME_COLOR
  # A frame belongs to one screen only, never to the next menu.
  _FRAME_SURFACE = None
  FRAME_COLOR = (21,41,47)
  if home:
    if _HOME_SCREEN is None:
      _HOME_SCREEN = pygame.Surface(HOME_SIZE)
    SCREEN = _HOME_SCREEN
  else:
    SCREEN = _GAME_SCREEN


def logical_pos(pos):
  x, y, w, h = VIEW
  lw, lh = VIEW_SIZE
  return (math.floor((pos[0] - x) * lw / w), math.floor((pos[1] - y) * lh / h))


def mouse_pos():
  return logical_pos(pygame.mouse.get_pos())


def fitted_view(display_size, logical_size):
  w,h=display_size; lw,lh=logical_size
  scale=min(w/lw,h/lh)
  sw,sh=max(1,int(lw*scale)),max(1,int(lh*scale))
  return ((w-sw)//2,(h-sh)//2,sw,sh)

def present(app=None):
  global VIEW, VIEW_SIZE, DISPLAY, SIDEBAR_VIEW
  DISPLAY = pygame.display.get_surface()
  w, h = DISPLAY.get_size()
  VIEW_SIZE = SCREEN.get_size()
  SIDEBAR_VIEW = None
  if app is not None:
    _, VIEW, SIDEBAR_VIEW = _persistent_sidebar.layout((w,h), VIEW_SIZE)
  else:
    VIEW = fitted_view((w,h),VIEW_SIZE)
  sw,sh=VIEW[2:]
  DISPLAY.fill((21,41,47))
  # One full-canvas image, not tiled copies of the game viewport.
  if _FRAME_SURFACE is not None and _FRAME_SURFACE.get_size() == (w,h):
    DISPLAY.blit(_FRAME_SURFACE,(0,0))
  DISPLAY.blit(SCREEN if (sw, sh) == VIEW_SIZE else pygame.transform.smoothscale(SCREEN, (sw, sh)), VIEW[:2])
  if app is not None and VIEW_SIZE != HOME_SIZE:
    _persistent_sidebar.draw(pygame, DISPLAY, SIDEBAR_VIEW, app)
  pygame.display.flip()


def configure_browser():
  if not HAS_JS:
    return
  try:
    js.window.eval(r"""(() => {
      if (window.__ratllaFitInstalled) return;
      window.__ratllaFitInstalled = true;
      const style = document.createElement('style');
      style.textContent = `html, body { margin:0!important; padding:0!important;
        width:100%!important; height:100%!important; overflow:hidden!important;
        background:#15292f!important; overscroll-behavior:none!important; }
        #ratlla-game-canvas { display:block!important; position:fixed!important;
        margin:0!important; padding:0!important; border:0!important;
        transform:none!important; translate:none!important; scale:none!important;
        box-sizing:border-box!important; max-width:none!important; max-height:none!important;
        min-width:0!important; min-height:0!important; touch-action:none!important;
        z-index:100!important; }`;
      document.head.appendChild(style);
      let canvas, observer;
      const fit = () => {
        const next = document.getElementById('canvas') || document.querySelector('canvas');
        if (!next) return;
        if (next !== canvas) {
          if (observer) observer.disconnect();
          canvas = next;
          // Keep the original ID: the SDL runtime may reference it.
          canvas.setAttribute('data-ratlla-game','true');
          canvas.addEventListener('contextmenu', event => event.preventDefault());
          const rule = style.textContent.replace('#ratlla-game-canvas','canvas[data-ratlla-game]');
          if (style.textContent !== rule) style.textContent = rule;
          // A transformed ancestor changes the reference frame of a fixed element.
          if (canvas.parentElement !== document.body) document.body.appendChild(canvas);
          observer = new MutationObserver(fit);
          observer.observe(canvas,{attributes:true,attributeFilter:['style','width','height']});
        }
        const vw = Math.max(1, Math.min(window.innerWidth, document.documentElement.clientWidth || window.innerWidth));
        const vh = Math.max(1, Math.min(window.innerHeight, window.visualViewport ? window.visualViewport.height : window.innerHeight));
        const scale = Math.min(vw / 1080, vh / 850);
        const w = Math.max(1, Math.floor(1080 * scale));
        const h = Math.max(1, Math.floor(850 * scale));
        const props = { position:'fixed', left:Math.floor((vw-w)/2)+'px',
          top:Math.floor((vh-h)/2)+'px', width:w+'px', height:h+'px',
          right:'auto', bottom:'auto', margin:'0px', transform:'none',
          'max-width':'none','max-height':'none','min-width':'0px','min-height':'0px',
          'touch-action':'none','box-sizing':'border-box' };
        for (const [k,v] of Object.entries(props)) {
          if (canvas.style.getPropertyValue(k) !== v || canvas.style.getPropertyPriority(k) !== 'important')
            canvas.style.setProperty(k,v,'important');
        }
      };
      fit(); window.addEventListener('resize',fit);
      if(window.visualViewport) window.visualViewport.addEventListener('resize',fit);
      window.addEventListener('orientationchange',fit);
      setTimeout(fit,250); setTimeout(fit,1000);
    })()""")
  except Exception as exc:
    print("Ajust de pantalla:", exc)

pygame.display.set_caption("Jocs de taula")

# LA TEVA URL DE FIREBASE (només es fa servir en el mode online)
FIREBASE_URL = (
    "https://arnau-2-default-rtdb.europe-west1.firebasedatabase.app/game.json"
)

ONLINE_ENGINE = {"started": False}


def start_online_engine():
  """Injecta el motor de Firebase en JavaScript (només en mode online)."""
  if ONLINE_ENGINE["started"] or not HAS_JS:
    return

  js.window.eval(f"""
window.latestGameState = null;
window.firebaseUrl = "{FIREBASE_URL}";

setInterval(async () => {{
    try {{
        let res = await fetch(window.firebaseUrl, {{ cache: 'no-store' }});
        if (res.ok) {{
            let text = await res.text();
            if (text && text !== "null") {{
                window.latestGameState = text;
            }}
        }}
    }} catch(e) {{}}
}}, 300);

window.sendGameState = function(jsonStr) {{
    window.latestGameState = jsonStr;
    try {{
        fetch(window.firebaseUrl, {{
            method: 'PUT',
            headers: {{'Content-Type': 'application/json'}},
            body: jsonStr
        }});
    }} catch(e) {{}}
}};
""")

  ONLINE_ENGINE["started"] = True


# COLORS
BG_COLOR = (216, 228, 233)
LINE_COLOR = (72, 60, 48)
TEXT_COLOR = (46, 42, 38)
SOFT_TEXT = (112, 102, 90)
WHITE_PIECE = (240, 240, 240)
WHITE_BORDER = (100, 100, 100)
BLACK_PIECE = (40, 40, 40)
BLACK_BORDER = (0, 0, 0)
HIGHLIGHT_COLOR = (0, 220, 100)
WIN_LINE_COLOR = (30, 200, 80)
HINT_COLOR = (0, 190, 90)
LAST_COLOR = (255, 160, 0)
TIP_COLOR = (30, 120, 255)
COLOR_WIN = (30, 150, 70)
COLOR_LOSE = (190, 50, 50)
COLOR_DRAW = (190, 130, 20)

# cadenes del nivell bloquejat
CHAIN_DARK = (70, 72, 78)
CHAIN_LIGHT = (175, 178, 186)
LOCK_GOLD = (230, 180, 40)

BOARD_BLUE = (30, 80, 170)
BOARD_DARK = (18, 50, 120)
C4_COLORS = {
    1: ((215, 50, 50), (140, 20, 20)),
    2: ((245, 200, 40), (170, 130, 10)),
}

FONT = pygame.font.SysFont("arial", 20, bold=True)
SMALL = pygame.font.SysFont("arial", 16, bold=True)
TITLE_FONT = pygame.font.SysFont("arial", 28, bold=True)
RES_FONT = pygame.font.SysFont("arial", 36, bold=True)
BIG_FONT = pygame.font.SysFont("arial", 44, bold=True)

# ---------------------------------------------------------------
# BOTIGA: DADES (taulers, fitxes, marques, celebracions, extres i packs)
# ---------------------------------------------------------------
# "req" = requisit de progrés: ("wins", n) victòries contra el bot en total,
# o ("level", nivell) haver guanyat com a mínim una vegada a aquest nivell.

# Taulers: color de fons, de línies i del tauler del 4 en ratlla.
BOARD_THEMES = {
    "classic": dict(name="Clàssic", price=0, bg=(240, 217, 181),
                    line=(75, 54, 33), c4=(30, 80, 170), c4dark=(18, 50, 120),
                    desc="El tauler de sempre: beix càlid i fusta fosca."),
    "forest": dict(name="Bosc", price=250, bg=(206, 226, 188),
                   line=(44, 74, 40), c4=(34, 120, 80), c4dark=(20, 80, 52),
                   desc="Verds tranquils per pensar millor cada jugada."),
    "ocean": dict(name="Oceà", price=400, bg=(190, 224, 238),
                  line=(22, 62, 102), c4=(0, 125, 160), c4dark=(0, 84, 110),
                  desc="Blaus profunds i calmats, com una tarda a la platja."),
    "cherry": dict(name="Cirera", price=600, bg=(246, 208, 214),
                   line=(110, 30, 50), c4=(170, 40, 80), c4dark=(110, 20, 52),
                   req=("wins", 3),
                   desc="Rosa cirera. Reservat a jugadors amb una mica d'experiència."),
    "lavender": dict(name="Lavanda", price=800, bg=(222, 212, 242),
                     line=(62, 42, 110), c4=(100, 70, 170), c4dark=(62, 42, 120),
                     req=("wins", 8),
                     desc="Tons violeta suaus per a qui ja domina el tauler."),
    "sand": dict(name="Desert", price=1200, bg=(236, 200, 140),
                 line=(120, 70, 20), c4=(200, 120, 30), c4dark=(140, 80, 15),
                 req=("level", "hard"),
                 desc="Or i sorra. Només per a qui ha derrotat el nivell Difícil."),
}

# Fitxes: w/b = escacs i Tres en ratlla (blanques/negres), b/w al Go,
# c1/c2 = 4 en ratlla. Cada color és (farciment, vora). deco: 0 llisa, 1 anell, 2 gemma.
PIECE_STYLES = {
    "classic": dict(name="Clàssiques", price=0, deco=0,
                    w=((240, 240, 240), (100, 100, 100)),
                    b=((40, 40, 40), (0, 0, 0)),
                    c1=((215, 50, 50), (140, 20, 20)),
                    c2=((245, 200, 40), (170, 130, 10)),
                    desc="Blanques i negres de tota la vida."),
    "wood": dict(name="Fusta", price=200, deco=1,
                 w=((236, 206, 150), (150, 110, 60)),
                 b=((112, 70, 36), (60, 36, 16)),
                 c1=((196, 120, 60), (110, 60, 25)),
                 c2=((240, 214, 160), (150, 110, 60)),
                 desc="Peces de fusta tornejada amb un anell gravat."),
    "gem": dict(name="Gemmes", price=400, deco=2,
                w=((90, 200, 235), (30, 110, 150)),
                b=((225, 60, 110), (130, 20, 60)),
                c1=((225, 60, 110), (130, 20, 60)),
                c2=((90, 200, 235), (30, 110, 150)),
                desc="Turquesa i robí amb una brillantor al centre."),
    "gold": dict(name="Or i plata", price=700, deco=1,
                 w=((245, 205, 80), (160, 120, 10)),
                 b=((185, 190, 200), (90, 95, 105)),
                 c1=((245, 205, 80), (160, 120, 10)),
                 c2=((185, 190, 200), (90, 95, 105)),
                 req=("wins", 5),
                 desc="Un exèrcit d'or contra un de plata."),
    "neon": dict(name="Neó", price=1000, deco=2,
                 w=((90, 255, 170), (0, 140, 80)),
                 b=((200, 90, 255), (100, 20, 150)),
                 c1=((200, 90, 255), (100, 20, 150)),
                 c2=((90, 255, 170), (0, 140, 80)),
                 req=("wins", 12),
                 desc="Verd i violeta elèctrics. Per a veterans."),
    "marble": dict(name="Marbre", price=1500, deco=1,
                   w=((245, 245, 250), (150, 150, 165)),
                   b=((62, 64, 76), (25, 26, 32)),
                   c1=((90, 110, 210), (40, 55, 130)),
                   c2=((240, 240, 246), (150, 150, 165)),
                   req=("level", "impossible"),
                   desc="Marbre blanc i pissarra. El premi als qui han vençut l'Impossible."),
}

# Marques de l'última jugada (color del ressaltat).
MARK_STYLES = {
    "orange": dict(name="Taronja", price=0, color=(255, 160, 0),
                   desc="El ressaltat clàssic de l'última jugada."),
    "cyan": dict(name="Cian", price=100, color=(0, 200, 230),
                 desc="Un blau elèctric que es veu de lluny."),
    "magenta": dict(name="Magenta", price=150, color=(230, 60, 170),
                    desc="Rosa intens per no perdre mai de vista la jugada."),
    "lime": dict(name="Llimona", price=200, color=(130, 220, 30),
                 desc="Verd llima fluorescent."),
}

# Celebracions quan guanyes una partida.
FX_STYLES = {
    "none": dict(name="Cap", price=0, desc="Sense efectes. Victòries discretes."),
    "confetti": dict(name="Confeti", price=150,
                     desc="Pluja de confeti de colors quan guanyes."),
    "stars": dict(name="Estels", price=300, req=("wins", 5),
                  desc="Estels daurats que centellegen sobre la pantalla."),
    "bubbles": dict(name="Bombolles", price=400,
                    desc="Bombolles que pugen suaument mentre celebres."),
}

# Extres consumibles (es poden comprar moltes vegades).
EXTRA_ITEMS = {
    "hints": dict(name="Pack de pistes", price=120, amount=3, field="hints",
                  big="x3", small="pistes",
                  desc="3 pistes que no costen punts. Compten igual: amb pista la victòria només dona 1 punt."),
    "undos": dict(name="Pack de desfer", price=40, amount=5, field="undos",
                  big="x5", small="desfer",
                  desc="5 usos de desfer gratuïts. Si els gastes, no et cobrem punts per tornar enrere."),
    "double": dict(name="Multiplicador x2", price=250, amount=3, field="double",
                   big="x2", small="3 victòries",
                   desc="Les teves 3 properes victòries contra el bot donen el doble de punts."),
}

# Packs: conjunts amb descompte. Si ja tens alguna peça, només pagues la resta.
PACKS = {
    "natura": dict(name="Pack Natura", disc=0.25,
                   items=(("boards", "forest"), ("pieces", "wood"),
                          ("marks", "lime"), ("fx", "bubbles")),
                   desc="Bosc, fusta, llimona i bombolles. Tot l'estil verd."),
    "arcade": dict(name="Pack Arcade", disc=0.30,
                   items=(("boards", "cherry"), ("pieces", "neon"),
                          ("marks", "cyan"), ("fx", "confetti")),
                   desc="Cirera, neó, cian i confeti. Per a veterans."),
    "reial": dict(name="Pack Reial", disc=0.25,
                  items=(("boards", "lavender"), ("pieces", "gold"),
                         ("marks", "magenta"), ("fx", "stars")),
                  desc="Lavanda, or i plata, magenta i estels. Tot un llinatge."),
}

BOARD_THEMES.update({
    "mint": dict(name="Menta", price=300, bg=(200, 236, 222), line=(30, 86, 70),
                 c4=(20, 140, 110), c4dark=(10, 96, 76),
                 desc="Un verd menta fresc i net."),
    "peach": dict(name="Préssec", price=350, bg=(250, 222, 200), line=(130, 60, 40),
                  c4=(230, 110, 70), c4dark=(170, 70, 40),
                  desc="Tons de préssec ben madur."),
    "ice": dict(name="Gel", price=500, bg=(226, 240, 248), line=(50, 90, 130),
                c4=(80, 150, 210), c4dark=(40, 100, 160), req=("wins", 2),
                desc="Blanc glaçat i blaus freds."),
    "slate": dict(name="Pissarra", price=650, bg=(214, 218, 226), line=(50, 56, 72),
                  c4=(80, 90, 120), c4dark=(45, 52, 78), req=("wins", 6),
                  desc="Grisos elegants, com un tauler de torneig."),
    "rose": dict(name="Roses", price=700, bg=(244, 222, 236), line=(120, 40, 90),
                 c4=(190, 70, 140), c4dark=(130, 40, 100), req=("wins", 10),
                 desc="Un jardí de roses per a jugadors constants."),
    "sunset": dict(name="Posta de sol", price=1000, bg=(252, 216, 170),
                   line=(140, 50, 30), c4=(225, 90, 50), c4dark=(160, 55, 30),
                   req=("level", "medium"),
                   desc="Taronges i vermells d'un capvespre. Cal haver guanyat al nivell Mitjà."),
})

PIECE_STYLES.update({
    "candy": dict(name="Caramel", price=300, deco=2,
                  w=((255, 170, 200), (200, 90, 130)), b=((120, 200, 240), (50, 120, 170)),
                  c1=((255, 110, 150), (190, 50, 90)), c2=((120, 200, 240), (50, 120, 170)),
                  desc="Rosa i blau de llaminadura."),
    "coral": dict(name="Corall", price=450, deco=1,
                  w=((120, 220, 230), (20, 110, 130)), b=((240, 140, 110), (150, 60, 40)),
                  c1=((240, 140, 110), (150, 60, 40)), c2=((120, 220, 230), (20, 110, 130)),
                  desc="Turquesa de mar contra corall."),
    "emerald": dict(name="Maragda", price=550, deco=2, req=("wins", 4),
                    w=((130, 230, 170), (30, 130, 80)), b=((20, 90, 60), (5, 45, 30)),
                    c1=((30, 140, 90), (10, 80, 50)), c2=((200, 245, 220), (80, 160, 110)),
                    desc="Verds profunds amb brillantor de gemma."),
    "royal": dict(name="Reial", price=650, deco=1,
                  w=((120, 150, 255), (40, 60, 170)), b=((250, 210, 90), (160, 120, 10)),
                  c1=((250, 210, 90), (160, 120, 10)), c2=((120, 150, 255), (40, 60, 170)),
                  desc="Blau de cort i or de corona."),
    "ruby": dict(name="Robí", price=800, deco=2, req=("wins", 7),
                 w=((255, 225, 230), (170, 90, 110)), b=((170, 20, 50), (90, 5, 25)),
                 c1=((190, 25, 60), (100, 8, 30)), c2=((255, 225, 230), (170, 90, 110)),
                 desc="Perla clara contra robí fosc."),
    "shadow": dict(name="Ombra", price=1200, deco=1, req=("level", "hard"),
                   w=((200, 205, 230), (90, 95, 130)), b=((30, 28, 44), (5, 5, 12)),
                   c1=((120, 90, 200), (60, 40, 120)), c2=((200, 205, 230), (90, 95, 130)),
                   desc="Plata fantasma i ombra de nit. Cal haver vençut el nivell Difícil."),
})

MARK_STYLES.update({
    "red": dict(name="Vermell", price=100, color=(235, 60, 60),
                desc="Vermell viu, impossible de perdre de vista."),
    "blue": dict(name="Blau", price=120, color=(50, 110, 240),
                 desc="Un blau net i serè."),
    "pink": dict(name="Rosa", price=150, color=(255, 120, 170),
                 desc="Rosa suau per a un tauler amable."),
    "purple": dict(name="Lila", price=150, color=(150, 80, 220),
                   desc="Lila profund."),
    "teal": dict(name="Verd aigua", price=200, color=(0, 170, 150),
                 desc="Verd aigua refrescant."),
    "gold": dict(name="Daurat", price=300, color=(240, 190, 40),
                 desc="El color dels campions."),
})

FX_STYLES.update({
    "snow": dict(name="Neu", price=250,
                 desc="Flocs de neu que cauen suaument quan guanyes."),
    "sparks": dict(name="Espurnes", price=350,
                   desc="Espurnes de foc que surten volant cap amunt."),
    "petals": dict(name="Pètals", price=400, req=("wins", 3),
                   desc="Pètals rosats que ballen mentre cauen."),
    "coins": dict(name="Monedes", price=600, req=("wins", 10),
                  desc="Una pluja de monedes d'or per a un gran guanyador."),
})

EXTRA_ITEMS.update({
    "hints_xl": dict(name="Pistes XL", price=350, amount=10, field="hints",
                     big="x10", small="pistes",
                     desc="10 pistes gratuïtes a millor preu (35 punts cada una)."),
    "undos_xl": dict(name="Desfer XL", price=100, amount=15, field="undos",
                     big="x15", small="desfer",
                     desc="15 usos de desfer gratuïts. Cada un surt a menys de 7 punts."),
    "double_xl": dict(name="Multiplicador XL", price=700, amount=10, field="double",
                      big="x2", small="10 victòries",
                      desc="Les teves 10 properes victòries contra el bot donen el doble de punts."),
})

PACKS.update({
    "hivern": dict(name="Pack Hivern", disc=0.25,
                   items=(("boards", "ice"), ("pieces", "royal"),
                          ("marks", "blue"), ("fx", "snow")),
                   desc="Gel, blau reial, blau i neu. Tot l'estil fred."),
    "dolc": dict(name="Pack Caramel", disc=0.25,
                 items=(("boards", "peach"), ("pieces", "candy"),
                        ("marks", "pink"), ("fx", "petals")),
                 desc="Préssec, caramel, rosa i pètals. Dolç de dalt a baix."),
})


def _by_price(table):
  return dict(sorted(table.items(), key=lambda kv: kv[1]["price"]))


BOARD_THEMES = _by_price(BOARD_THEMES)
PIECE_STYLES = _by_price(PIECE_STYLES)
MARK_STYLES = _by_price(MARK_STYLES)
FX_STYLES = _by_price(FX_STYLES)
EXTRA_ITEMS = {k: EXTRA_ITEMS[k] for k in (
    "hints", "hints_xl", "undos", "undos_xl", "double", "double_xl")}

BOARD_THEMES.update({
 "walnut":dict(name="Noguera",price=480,bg=(197,159,110),line=(70,45,31),c4=(116,76,49),c4dark=(61,39,27),material="wood",desc="Vetes de fusta natural, marc de noguera i textura a les caselles."),
 "marble_stone":dict(name="Marbre",price=760,bg=(221,223,221),line=(57,65,72),c4=(112,122,129),c4dark=(58,65,69),material="marble",desc="Vetes de pedra clara i fosca, acabat polit."),
 "obsidian":dict(name="Obsidiana",price=980,bg=(174,166,148),line=(27,30,37),c4=(57,61,68),c4dark=(23,26,31),material="obsidian",desc="Pedra volcànica fosca amb contrast bronze."),
 "cyber":dict(name="Cyberpunk",price=1100,bg=(133,200,210),line=(24,49,76),c4=(40,81,105),c4dark=(13,35,52),material="cyber",desc="Caselles de cristall amb contorns lluminosos."),
 "medieval":dict(name="Medieval",price=840,bg=(188,181,160),line=(72,68,61),c4=(103,98,86),c4dark=(52,49,43),material="stone",desc="Pedra gravada amb textura mineral."),
 "crystal_ice":dict(name="Cristall de gel",price=680,bg=(202,232,246),line=(70,120,156),c4=(87,157,192),c4dark=(37,87,126),material="glass",desc="Reflexos de cristall i superfície glaçada."),
})
PIECE_STYLES.update({
 "faceted":dict(name="Cristall tallat",price=520,deco=3,w=((190,229,243),(53,108,145)),b=((104,75,158),(42,29,73)),c1=((104,75,158),(42,29,73)),c2=((190,229,243),(53,108,145)),desc="Fitxes facetades amb una gemma hexagonal."),
 "bronze":dict(name="Bronze forjat",price=780,deco=4,w=((223,183,119),(116,76,39)),b=((85,104,108),(29,48,52)),c1=((223,183,119),(116,76,39)),c2=((85,104,108),(29,48,52)),desc="Fitxes amb anells gravats i relleu metàl·lic."),
})
MARK_STYLES.update({"rune":dict(name="Runa",price=360,color=(226,180,89),symbol="rune",desc="Un diamant gravat sobre les caselles de l’última jugada.")})
PACKS.update({"atelier":dict(name="Pack Atelier",disc=.25,items=(("boards","walnut"),("pieces","bronze"),("marks","rune"),("fx","sparks")),desc="Fusta natural, bronze forjat i marques de runes.")})
BOARD_THEMES=_by_price(BOARD_THEMES); PIECE_STYLES=_by_price(PIECE_STYLES); MARK_STYLES=_by_price(MARK_STYLES)

BACKGROUND_THEMES = {
    "auto": dict(name="Original", price=0, desc="El paisatge propi de cada joc. També permet recuperar el fons original."),
    "alps": dict(name="Muntanyes", price=180, desc="Ideal per a paisatges alpins o valls verdes.", palette=((240,246,250),(187,212,227),(112,149,181)), motif="photo", image="mountains.jpg"),
    "forestlake": dict(name="Bosc i llac", price=240, desc="Un fons natural tranquil, amb aigua i arbres.", palette=((237,247,240),(178,212,187),(105,146,113)), motif="photo", image="forest_lake.jpg"),
    "citylights": dict(name="Ciutat de nit", price=320, desc="Llums urbanes i cel nocturn per a un toc modern.", palette=((237,241,250),(158,176,212),(76,100,148)), motif="photo", image="city_night.jpg"),
    "desert": dict(name="Desert", price=380, desc="Dunes i tons càlids, perfecte per al Dino Run.", palette=((255,244,229),(237,198,142),(191,140,84)), motif="photo", image="desert.jpg"),
    "coast": dict(name="Costa", price=420, desc="Mar, roques i horitzó clar.", palette=((236,248,252),(176,216,224),(89,156,176)), motif="photo", image="coast.jpg"),
    "sakura": dict(name="Jardí japonès", price=520, desc="Molt adequat per a Shogi i taulers zen.", palette=((250,241,245),(230,196,211),(181,132,152)), motif="photo", image="japanese_garden.jpg"),
    "casino": dict(name="Neó nocturn", price=690, desc="Arquitectura nocturna amb llums de neó.", palette=((249,239,252),(206,174,221),(112,74,149)), motif="photo", image="casino.jpg"),
    "mist": dict(name="Boira blava", price=120, desc="Blau grisós i formes suaus.", palette=((241,247,250),(189,213,226),(145,179,199)), motif="waves"),
    "forest": dict(name="Bosc zen", price=250, desc="Verd sàlvia amb fulles discretes.", palette=((242,247,232),(192,218,188),(130,167,127)), motif="leaves"),
    "sunset": dict(name="Capvespre", price=350, desc="Tons préssec amb un horitzó càlid.", palette=((255,244,229),(244,199,170),(204,143,120)), motif="hills"),
    "paper": dict(name="Paper japonès", price=450, desc="Paper ivori i ones japoneses.", palette=((252,247,233),(231,218,193),(174,148,112)), motif="waves"),
    "violet": dict(name="Lila astral", price=600, desc="Lavanda amb constel·lacions subtils.", palette=((246,240,252),(207,199,235),(159,140,197)), motif="stars"),
    "marble": dict(name="Marbre", price=800, desc="Gris perla i vetes geomètriques.", palette=((250,251,251),(210,218,223),(155,170,184)), motif="grid"),
}
BACKGROUND_DEFAULTS = {
    "menu": ((240,245,244),(207,223,225),(82,123,130),"ratlla"),
    "morris": ((251,245,224),(230,205,159),(175,139,91),"grid"),
    "c4": ((237,248,255),(183,213,241),(99,155,205),"dots"),
    "chess": ((244,247,249),(198,213,228),(125,155,181),"grid"),
    "go": ((245,248,231),(193,215,172),(129,163,111),"leaves"),
    "shogi": ((253,244,229),(239,211,184),(189,143,116),"waves"),
    "mines": ((181,211,199),(86,137,133),(42,83,90),"grid"),
    "dino": ((250,248,234),(239,219,177),(185,151,106),"hills"),
}
BG_TARGETS = {"menu":"Tots els menús", "morris":"Tres en ratlla", "c4":"4 en ratlla", "chess":"Escacs", "go":"Go", "shogi":"Shogi", "dino":"Dino Run", "mines":"Buscamines"}
SHOP_BG_TARGET = "menu"

SHOP_TABS = (("backgrounds", "Fons"), ("boards", "Taulers"), ("pieces", "Fitxes"), ("marks", "Marques"),
             ("fx", "Victòria"))
TAB_NAMES = {"backgrounds": "fons", "boards": "tauler", "pieces": "fitxes", "marks": "marca", "fx": "efecte"}
COSMETIC_TABS = ("boards", "pieces", "marks", "fx")
DEAL_DISCOUNT = 0.30
STOCK_MAX = 99

RARITIES = ((900, "Llegendari", (210, 140, 0)), (500, "Èpic", (150, 60, 200)),
            (150, "Rar", (30, 120, 220)), (0, "Comú", (120, 110, 100)))


def _lighter(c):
  return tuple(min(255, v + 70) for v in c)


def shop_table(tab):
  return {"backgrounds": BACKGROUND_THEMES, "boards": BOARD_THEMES, "pieces": PIECE_STYLES, "marks": MARK_STYLES,
          "fx": FX_STYLES, "extras": EXTRA_ITEMS, "packs": PACKS}[tab]


def rarity(price):
  for th, name, col in RARITIES:
    if price >= th:
      return name, col
  return RARITIES[-1][1], RARITIES[-1][2]


def total_wins():
  """Victòries contra el bot, sumant tots els jocs i nivells."""
  return sum(SAVE["records"][g][k][0] for g in GAMES for k in LEVELS)


def beat_level(level):
  """Has guanyat com a mínim una vegada a aquest nivell (o a un de superior)?"""
  return any(SAVE["records"][g][k][0] > 0
             for g in GAMES for k in LEVELS[LEVELS.index(level):])


def req_check(req):
  """(compleix, text) d'un requisit de progrés."""
  if not req:
    return True, ""
  if req[0] == "wins":
    w = total_wins()
    return w >= req[1], f"Cal guanyar {req[1]} partides al bot ({min(w, req[1])}/{req[1]})"
  return beat_level(req[1]), f"Cal guanyar al nivell {LEVEL_INFO[req[1]][0].capitalize()}"


def deal_key():
  """L'oferta del dia: un element de la botiga amb un 30% de descompte."""
  pool = [(t, k) for t in COSMETIC_TABS for k, it in shop_table(t).items()
          if it["price"] > 0]
  return random.Random(time.strftime("%Y-%m-%d")).choice(pool)


def is_owned(tab, key):
  if tab == "extras":
    return False
  if tab == "packs":
    return not pack_unowned(PACKS[key])
  return key in SAVE["owned"][tab]


def pack_unowned(pack):
  return [(t, k) for t, k in pack["items"] if k not in SAVE["owned"][t]]


def pack_price(pack):
  total = sum(shop_table(t)[k]["price"] for t, k in pack_unowned(pack))
  return int(round(total * (1 - pack["disc"]) / 5.0)) * 5


def pack_req(pack):
  for t, k in pack_unowned(pack):
    ok, why = req_check(shop_table(t)[k].get("req"))
    if not ok:
      return False, f"{shop_table(t)[k]['name']}: {why}"
  return True, ""


def price_of(tab, key):
  """(preu, preu original o None si no hi ha descompte)."""
  item = shop_table(tab)[key]
  if tab == "packs":
    return pack_price(item), None
  base = item["price"]
  if base > 0 and (tab, key) == deal_key() and key not in SAVE["owned"].get(tab, []):
    return max(5, int(round(base * (1 - DEAL_DISCOUNT) / 5.0)) * 5), base
  return base, None


def base_price(tab, key):
  item = shop_table(tab)[key]
  return pack_price(item) if tab == "packs" else item["price"]


def shop_primary(tab, key):
  """(text del botó principal, activat) per a la finestra de detall."""
  item = shop_table(tab)[key]
  price, _orig = price_of(tab, key)
  pts = SAVE["points"]
  if tab == "extras":
    if SAVE["items"][item["field"]] + item["amount"] > STOCK_MAX:
      return "Ja en tens molts", False
    return f"Comprar ({price})", pts >= price
  if tab == "packs":
    if not pack_unowned(item):
      return "Ja tens el pack", False
    if not pack_req(item)[0]:
      return "Bloquejat", False
    return f"Comprar pack ({price})", pts >= price
  if key in SAVE["owned"][tab]:
    if (SAVE["backgrounds"][SHOP_BG_TARGET] if tab == "backgrounds" else SAVE["equipped"][tab]) == key:
      return "Equipat", False
    return "Equipar", True
  if not req_check(item.get("req"))[0]:
    return "Bloquejat", False
  return f"Comprar ({price})", pts >= price


def wrap_text(text, font, maxw):
  lines, cur = [], ""
  for w in text.split():
    t = (cur + " " + w).strip()
    if font.render(t, True, (0, 0, 0)).get_width() <= maxw:
      cur = t
    else:
      lines.append(cur)
      cur = w
  if cur:
    lines.append(cur)
  return lines




# ---------------------------------------------------------------
# DESAT (localStorage al navegador, fitxer a l'ordinador)
# ---------------------------------------------------------------

SAVE_KEY = "jocs_de_taula_save_v1"
SAVE_FILE = os.path.join(os.path.expanduser("~"), ".jocs_de_taula.json")
GAMES = ("morris", "c4", "chess", "go", "shogi")


def default_save():
  return {
      "points": 0,
      "preferences_v7": {"sound": True, "volume": 60, "motion": True},
      "difficulty": "hard",
      "rules": {"pieces": 7, "fly": True, "diag": False},
      "unlocked": False,
      "slots": [None] * 10,
      "streaks": {}, "best_streaks": {}, "achievements": [],
      "clean_wins": 0,
      "backgrounds": {k: "auto" for k in BG_TARGETS},
      "owned": {"backgrounds": ["auto"], "boards": ["classic"], "pieces": ["classic"],
                "marks": ["orange"], "fx": ["none"]},
      "equipped": {"boards": "classic", "pieces": "classic",
                   "marks": "orange", "fx": "none"},
      "items": {"hints": 0, "undos": 0, "double": 0},
      "mine_profile": {"wins":{},"best":{}},
      "mine_attempts_v6": {"wins":0,"losses":0},
      "dino_best": 0,
      "dino_profile": {"runs":0,"coins":0,"time":0,"sprint":0,"expedition":0,"skin":0,"mode":"endless"},
      "records": {
          g: {k: [0, 0, 0] for k in LEVELS + ("local",)} for g in GAMES
      },
  }


def load_save():
  data = default_save()
  try:
    raw = None
    if HAS_JS:
      raw = js.window.localStorage.getItem(SAVE_KEY)
      raw = None if raw is None else str(raw)
    elif os.path.exists(SAVE_FILE):
      with open(SAVE_FILE, "r", encoding="utf-8") as f:
        raw = f.read()
    if raw and raw not in ("null", "None", "undefined"):
      loaded = json.loads(raw)
      data["points"] = int(loaded.get("points", 0))
      from ratlla_academy import normalize as academy_normalize
      data["academy"] = academy_normalize(loaded.get("academy"), data["points"])
      prefs = loaded.get("preferences_v7", {})
      if isinstance(prefs, dict):
        for k in ("sound", "motion"):
          if isinstance(prefs.get(k), bool): data["preferences_v7"][k] = prefs[k]
        if type(prefs.get("volume")) is int: data["preferences_v7"]["volume"] = max(0, min(100, prefs["volume"]))
      if loaded.get("difficulty") in LEVELS:
        data["difficulty"] = loaded["difficulty"]
      if isinstance(loaded.get("rules"), dict):
        data["rules"].update(loaded["rules"])
      for g in GAMES:
        for k in LEVELS + ("local",):
          rec = loaded.get("records", {}).get(g, {}).get(k)
          if isinstance(rec, list) and len(rec) == 3:
            data["records"][g][k] = [int(x) for x in rec]
      tables = (("boards", BOARD_THEMES), ("pieces", PIECE_STYLES),
                ("marks", MARK_STYLES), ("fx", FX_STYLES))
      owned = loaded.get("owned")
      if isinstance(owned, dict):
        for k, table in tables:
          lst = owned.get(k)
          if isinstance(lst, list):
            first = next(iter(table))
            data["owned"][k] = [first] + [
                x for x in dict.fromkeys(lst) if x in table and x != first]
      eq = loaded.get("equipped")
      if isinstance(eq, dict):
        for k, table in tables:
          if eq.get(k) in table and eq[k] in data["owned"][k]:
            data["equipped"][k] = eq[k]
      bg_owned = loaded.get("owned", {}).get("backgrounds", [])
      if isinstance(bg_owned, list):
        data["owned"]["backgrounds"] = ["auto"] + [k for k in BACKGROUND_THEMES if k != "auto" and k in bg_owned]
      bg_eq = loaded.get("backgrounds", {})
      if isinstance(bg_eq, dict):
        for k in BG_TARGETS:
          if bg_eq.get(k) in data["owned"]["backgrounds"]:
            data["backgrounds"][k] = bg_eq[k]
      its = loaded.get("items")
      if isinstance(its, dict):
        for k in data["items"]:
          try:
            data["items"][k] = max(0, min(STOCK_MAX, int(its.get(k, 0))))
          except Exception:
            pass
      for key in ("streaks", "best_streaks"):
        if isinstance(loaded.get(key), dict):
          data[key] = loaded[key]
      if isinstance(loaded.get("achievements"), list):
        data["achievements"] = loaded["achievements"]
      if isinstance(loaded.get("slots"), list):
        data["slots"] = (loaded["slots"] + [None] * 10)[:10]
      data["clean_wins"] = max(0, int(loaded.get("clean_wins", 0)))
      data["dino_best"] = max(0, int(loaded.get("dino_best", 0)))
      mp=loaded.get("mine_profile",{})
      if isinstance(mp,dict):
        for field in ("wins","best"):
          if isinstance(mp.get(field),dict):
            for k,v in mp[field].items():
              if k in ("mine_easy","mine_normal","mine_hard","mine_classic","mine_quick","mine_treasure") and isinstance(v,(int,float)) and v>=0: data["mine_profile"][field][k]=v
      attempts=loaded.get("mine_attempts_v6",{})
      if isinstance(attempts,dict):
        for field in ("wins","losses"):
          v=attempts.get(field,0)
          if isinstance(v,int) and v>=0: data["mine_attempts_v6"][field]=v
      profile=loaded.get("dino_profile",{})
      if isinstance(profile,dict):
        for k in ("runs","coins","time","sprint","expedition","skin"):
          try: data["dino_profile"][k]=max(0,int(profile.get(k,0)))
          except (ValueError,TypeError): pass
        if profile.get("mode") in ("endless","sprint","expedition"): data["dino_profile"]["mode"]=profile["mode"]
  except Exception:
    pass
  data["unlocked"] = data["points"] >= UNLOCK_POINTS
  # si el nivell desat és l'impossible però encara està bloquejat, torna al difícil
  if data["difficulty"] == "impossible" and not data["unlocked"]:
    data["difficulty"] = "hard"
  return data


def write_save():
  SAVE["unlocked"] = not is_locked("impossible")
  if "refresh_achievements" in globals():
    refresh_achievements()
  if is_locked(SAVE["difficulty"]):
    SAVE["difficulty"] = "hard"
  try:
    raw = json.dumps(SAVE)
    if HAS_JS:
      js.window.localStorage.setItem(SAVE_KEY, raw)
    else:
      with open(SAVE_FILE + ".tmp", "w", encoding="utf-8") as f:
        f.write(raw)
        f.flush()
      os.replace(SAVE_FILE + ".tmp", SAVE_FILE)
  except Exception:
    pass


# Revisió 2: articles nous; els identificadors i preus originals es conserven.
BACKGROUND_THEMES.update({
 'mineral_luxe':dict(name='Mineral oceànic',price=850,desc='Pedra natural blau petroli amb vetes minerals.',palette=((24,51,58),(29,55,61),(120,156,154)),motif='photo',image='mineral.jpg'),
 'obsidian_hall':dict(name='Obsidiana polida',price=950,desc='Superfície volcànica fosca i reflexos minerals.',palette=((28,34,40),(39,46,51),(170,176,179)),motif='photo',image='obsidian.jpg'),
 'bronze_atelier':dict(name='Bronze gravat',price=1050,desc='Metall artesanal amb ornamentació en relleu.',palette=((61,45,29),(92,69,43),(185,149,96)),motif='photo',image='bronze.jpg'),
 'valley_prime':dict(name='Vall salvatge',price=740,desc='Vall de muntanya amb paisatge natural.',palette=((45,60,55),(63,83,72),(155,178,158)),motif='photo',image='prehistoric_valley.jpg'),
 'volcanic_land':dict(name='Terra volcànica',price=920,desc='Muntanya volcànica i contrast de llum càlida.',palette=((38,40,44),(79,46,37),(211,136,83)),motif='photo',image='volcano.jpg'),
 'canyon_rocks':dict(name='Canyó rocós',price=680,desc='Congost de pedra erosionada.',palette=((65,48,40),(106,82,60),(180,151,112)),motif='photo',image='canyon.jpg'),
 'glacial_peak':dict(name='Glacera',price=820,desc='Paisatge de muntanya cobert de neu.',palette=((40,62,78),(86,108,129),(175,208,228)),motif='photo',image='glacier.jpg'),
})
for _bgkey,_photo in {'mist':'mist_forest.jpg','forest':'mist_forest.jpg','sunset':'canyon.jpg','paper':'paper.jpg','violet':'mineral.jpg','marble':'marble.jpg'}.items():
 BACKGROUND_THEMES[_bgkey].update(image=_photo,motif='photo')
BOARD_THEMES.update({
 'jade_inlay':dict(name='Jade incrustat',price=920,bg=(139,172,137),line=(37,65,49),c4=(53,117,94),c4dark=(23,51,43),material='jade',desc='Pedra verda polida i vetes minerals amb marc fosc.'),
 'steel_forged':dict(name='Acer forjat',price=1080,bg=(161,179,183),line=(46,62,70),c4=(102,126,136),c4dark=(34,53,61),material='steel',desc='Acer raspallat amb acabat industrial.'),
 'bronze_inlay':dict(name='Bronze imperial',price=1250,bg=(188,151,90),line=(73,46,25),c4=(143,92,43),c4dark=(68,39,22),material='bronze',desc='Bronze gravat amb relleu ornamental.'),
 'onyx_glass':dict(name='Ònix i cristall',price=1420,bg=(171,180,181),line=(37,43,53),c4=(53,60,72),c4dark=(20,25,33),material='obsidian',desc='Pedra volcànica polida, veta negra i contrast mineral.'),
})
PIECE_STYLES.update({
 'ivory_carved':dict(name='Ivori tallat',price=720,deco=5,w=((226,211,172),(83,75,53)),b=((112,69,39),(25,39,34)),c1=((226,211,172),(83,75,53)),c2=((112,69,39),(25,39,34)),desc='Discs de marbre clar i noguera amb segell gravat.'),
 'onyx_facet':dict(name='Ònix facetat',price=980,deco=6,w=((233,231,223),(83,75,53)),b=((47,53,62),(25,39,34)),c1=((233,231,223),(83,75,53)),c2=((47,53,62),(25,39,34)),desc='Peces hexagonals de pedra polida.'),
 'steel_circuit':dict(name='Acer amb circuits',price=1140,deco=7,w=((187,206,211),(83,75,53)),b=((34,109,116),(25,39,34)),c1=((187,206,211),(83,75,53)),c2=((34,109,116),(25,39,34)),desc='Discs metàl·lics amb pistes gravades.'),
 'jade_lotus':dict(name='Jade de lotus',price=1320,deco=8,w=((188,219,160),(83,75,53)),b=((64,102,75),(25,39,34)),c1=((188,219,160),(83,75,53)),c2=((64,102,75),(25,39,34)),desc='Pedra verda amb motiu floral tallat.'),
})
MARK_STYLES.update({
 'compass':dict(name='Brúixola',price=420,color=(240,205,124),symbol='compass',desc='Quatre puntes de llum indiquen la jugada.'),
 'brackets':dict(name='Visor',price=480,color=(123,231,222),symbol='brackets',desc='Quatre cantonades de precisió.'),
 'orbit':dict(name='Òrbita',price=540,color=(215,191,246),symbol='orbit',desc='Dos anells al voltant de la casella.'),
})
FX_STYLES.update({
 'aurora':dict(name='Aurora',price=650,desc='Arcs de llum mineral que s’expandeixen.'),
 'celestial':dict(name='Celestial',price=850,desc='Constel·lacions i estels de quatre puntes.'),
 'gold_rain':dict(name='Pluja imperial',price=1000,desc='Traços de bronze i espurnes daurades.'),
})

SAVE = load_save()


# ---------------------------------------------------------------
# TRES EN RATLLA: TAULER I REGLES
# ---------------------------------------------------------------

POINTS_CONFIG = [
    (0, 0, 0), (0, 0, 1), (0, 0, 2), (0, 1, 2), (0, 2, 2), (0, 2, 1),
    (0, 2, 0), (0, 1, 0),
    (1, 0, 0), (1, 0, 1), (1, 0, 2), (1, 1, 2), (1, 2, 2), (1, 2, 1),
    (1, 2, 0), (1, 1, 0),
    (2, 0, 0), (2, 0, 1), (2, 0, 2), (2, 1, 2), (2, 2, 2), (2, 2, 1),
    (2, 2, 0), (2, 1, 0),
]


def point_to_str(p):
  return f"{p[0]}_{p[1]}_{p[2]}"


def str_to_point(s):
  try:
    parts = s.split("_")
    return (int(parts[0]), int(parts[1]), int(parts[2]))
  except Exception:
    return None


def get_screen_coords(point):
  layer, r, c = point
  margin = 50 + layer * 70
  size = BOARD_SIZE - 2 * margin
  x = OFFSET_X + margin + c * (size // 2)
  y = OFFSET_Y + margin + r * (size // 2)
  return int(x), int(y)


POINT_POSITIONS = {p: get_screen_coords(p) for p in POINTS_CONFIG}

ADJACENCY = {
    (0, 0, 0): [(0, 0, 1), (0, 1, 0)],
    (0, 0, 1): [(0, 0, 0), (0, 0, 2), (1, 0, 1)],
    (0, 0, 2): [(0, 0, 1), (0, 1, 2)],
    (0, 1, 2): [(0, 0, 2), (0, 2, 2), (1, 1, 2)],
    (0, 2, 2): [(0, 1, 2), (0, 2, 1)],
    (0, 2, 1): [(0, 2, 2), (0, 2, 0), (1, 2, 1)],
    (0, 2, 0): [(0, 2, 1), (0, 1, 0)],
    (0, 1, 0): [(0, 2, 0), (0, 0, 0), (1, 1, 0)],
    (1, 0, 0): [(1, 0, 1), (1, 1, 0)],
    (1, 0, 1): [(1, 0, 0), (1, 0, 2), (0, 0, 1), (2, 0, 1)],
    (1, 0, 2): [(1, 0, 1), (1, 1, 2)],
    (1, 1, 2): [(1, 0, 2), (1, 2, 2), (0, 1, 2), (2, 1, 2)],
    (1, 2, 2): [(1, 1, 2), (1, 2, 1)],
    (1, 2, 1): [(1, 2, 2), (1, 2, 0), (0, 2, 1), (2, 2, 1)],
    (1, 2, 0): [(1, 2, 1), (1, 1, 0)],
    (1, 1, 0): [(1, 2, 0), (1, 0, 0), (0, 1, 0), (2, 1, 0)],
    (2, 0, 0): [(2, 0, 1), (2, 1, 0)],
    (2, 0, 1): [(2, 0, 0), (2, 0, 2), (1, 0, 1)],
    (2, 0, 2): [(2, 0, 1), (2, 1, 2)],
    (2, 1, 2): [(2, 0, 2), (2, 2, 2), (1, 1, 2)],
    (2, 2, 2): [(2, 1, 2), (2, 2, 1)],
    (2, 2, 1): [(2, 2, 2), (2, 2, 0), (1, 2, 1)],
    (2, 2, 0): [(2, 2, 1), (2, 1, 0)],
    (2, 1, 0): [(2, 2, 0), (2, 0, 0), (1, 1, 0)],
}

LINES_OF_THREE = [
    [(0, 0, 0), (0, 0, 1), (0, 0, 2)],
    [(0, 2, 0), (0, 2, 1), (0, 2, 2)],
    [(1, 0, 0), (1, 0, 1), (1, 0, 2)],
    [(1, 2, 0), (1, 2, 1), (1, 2, 2)],
    [(2, 0, 0), (2, 0, 1), (2, 0, 2)],
    [(2, 2, 0), (2, 2, 1), (2, 2, 2)],
    [(0, 1, 0), (1, 1, 0), (2, 1, 0)],
    [(2, 1, 2), (1, 1, 2), (0, 1, 2)],
    [(0, 0, 0), (0, 1, 0), (0, 2, 0)],
    [(0, 0, 2), (0, 1, 2), (0, 2, 2)],
    [(1, 0, 0), (1, 1, 0), (1, 2, 0)],
    [(1, 0, 2), (1, 1, 2), (1, 2, 2)],
    [(2, 0, 0), (2, 1, 0), (2, 2, 0)],
    [(2, 0, 2), (2, 1, 2), (2, 2, 2)],
    [(0, 0, 1), (1, 0, 1), (2, 0, 1)],
    [(2, 2, 1), (1, 2, 1), (0, 2, 1)],
]

# Variant amb diagonals: les cantonades dels tres quadrats formen línies
CORNERS = [(0, 0), (0, 2), (2, 0), (2, 2)]
DIAG_LINES = [[(0, r, c), (1, r, c), (2, r, c)] for r, c in CORNERS]


def _build_adjacency(diag):
  adj = {p: list(v) for p, v in ADJACENCY.items()}
  if diag:
    for r, c in CORNERS:
      for a, b in (((0, r, c), (1, r, c)), ((1, r, c), (2, r, c))):
        adj[a].append(b)
        adj[b].append(a)
  return adj


_RULE_TABLES = {
    False: (LINES_OF_THREE, _build_adjacency(False)),
    True: (LINES_OF_THREE + DIAG_LINES, _build_adjacency(True)),
}


class Rules:
  """Regles configurables de Tres en ratlla."""

  def __init__(self, pieces=7, fly=True, diag=False):
    self.pieces = pieces if pieces in (5, 7, 9) else 7
    self.fly = bool(fly)
    self.diag = bool(diag)

  @property
  def lines(self):
    return _RULE_TABLES[self.diag][0]

  @property
  def adj(self):
    return _RULE_TABLES[self.diag][1]

  def to_dict(self):
    return {"pieces": self.pieces, "fly": self.fly, "diag": self.diag}

  @staticmethod
  def from_dict(d):
    return Rules(d.get("pieces", 7), d.get("fly", True), d.get("diag", False))


def can_move_to(origin, target, board, rules):
  """Una fitxa pot anar de 'origin' a 'target' (que ha d'estar buit).

  Amb vol lliure, a qualsevol punt buit; si no, només als adjacents.
  """
  if board[target] is not None:
    return False
  if rules.fly:
    return True
  return target in rules.adj[origin]


# ---------------------------------------------------------------
# ONLINE
# ---------------------------------------------------------------


def check_firebase_state():
  if not HAS_JS:
    return None
  try:
    raw = js.window.latestGameState
    if raw and str(raw) != "null":
      return json.loads(str(raw))
  except Exception:
    pass
  return None


def push_firebase_state(data):
  if not HAS_JS:
    return
  try:
    js.window.sendGameState(json.dumps(data))
  except Exception:
    pass


def detect_online_role():
  """Mira la URL (també la de la pàgina contenidora): si hi surt 'black', jugues amb negres."""
  if not HAS_JS:
    return "W"

  try:
    js_detect_role = """
        (function() {
            try {
                var url = window.location.href + " " + window.location.hash;
                if (window.top) url += " " + window.top.location.href + " " + window.top.location.hash;
                if (window.parent) url += " " + window.parent.location.href + " " + window.parent.location.hash;
                return url;
            } catch(e) {
                return window.location.href;
            }
        })()
        """
    full_url = str(js.window.eval(js_detect_role)).lower()
    return "B" if "black" in full_url else "W"
  except Exception:
    return "W"


# ---------------------------------------------------------------
# TRES EN RATLLA: JOC
# ---------------------------------------------------------------


class Morris:

  def __init__(self, rules=None, track=False):
    self.rules = rules or Rules()
    self.board = {p: None for p in POINTS_CONFIG}
    self.turn = "W"
    self.unplaced = {"W": self.rules.pieces, "B": self.rules.pieces}
    self.selected_point = None
    self.winner = None
    self.winning_line = None
    self.blocked = False          # guanya perquè l'altre no pot moure
    self.move_count = 0           # versió, per evitar race conditions online
    self.last_move = None         # (origen|None, destí)
    self.track = track            # controla taules per repetició
    self.draw = False
    self.history = {}
    self.stack = []               # per desfer

  # ---------- online ----------
  def to_dict(self):
    last = None
    if self.last_move:
      src, dst = self.last_move
      last = [point_to_str(src) if src else "", point_to_str(dst)]
    return {
        "board": {
            point_to_str(k): v for k, v in self.board.items() if v is not None
        },
        "turn": self.turn,
        "unplaced": self.unplaced,
        "winner": self.winner,
        "winning_line": (
            [point_to_str(p) for p in self.winning_line]
            if self.winning_line else None
        ),
        "move_count": self.move_count,
        "last": last,
    }

  def from_dict(self, data):
    if not data or not isinstance(data, dict):
      return

    remote_count = int(data.get("move_count", 0))

    # Només actualitza si la dada rebuda és MÉS RECENT que la local
    if remote_count <= self.move_count and self.move_count > 0:
      return

    self.move_count = remote_count

    new_board = {p: None for p in POINTS_CONFIG}
    raw_board = data.get("board")
    if isinstance(raw_board, dict):
      for k, v in raw_board.items():
        pt = str_to_point(k)
        if pt in new_board:
          new_board[pt] = v
    self.board = new_board

    self.turn = data.get("turn", "W")
    if self.turn not in ("W", "B"):
      self.turn = "W"

    raw_unplaced = data.get("unplaced")
    n = self.rules.pieces
    if isinstance(raw_unplaced, dict):
      self.unplaced = {
          "W": int(raw_unplaced.get("W", n)),
          "B": int(raw_unplaced.get("B", n)),
      }
    else:
      self.unplaced = {"W": n, "B": n}

    self.winner = data.get("winner", None)
    if self.winner not in ("W", "B"):
      self.winner = None

    raw_w_line = data.get("winning_line")
    if isinstance(raw_w_line, list):
      parsed_line = [
          str_to_point(p) for p in raw_w_line if str_to_point(p) is not None
      ]
      self.winning_line = parsed_line if len(parsed_line) == 3 else None
    else:
      self.winning_line = None

    self.last_move = None
    raw_last = data.get("last")
    if isinstance(raw_last, list) and len(raw_last) == 2:
      dst = str_to_point(raw_last[1])
      src = str_to_point(raw_last[0]) if raw_last[0] else None
      if dst in self.board:
        self.last_move = (src, dst)

    self.selected_point = None

  # ---------- desfer ----------
  def snapshot(self):
    return dict(
        board=dict(self.board), turn=self.turn, unplaced=dict(self.unplaced),
        winner=self.winner, winning_line=self.winning_line,
        move_count=self.move_count, draw=self.draw,
        history=dict(self.history), last_move=self.last_move,
        blocked=self.blocked,
    )

  def undo_one(self):
    if not self.stack:
      return False
    s = self.stack.pop()
    self.board = s["board"]
    self.turn = s["turn"]
    self.unplaced = s["unplaced"]
    self.winner = s["winner"]
    self.winning_line = s["winning_line"]
    self.move_count = s["move_count"]
    self.draw = s["draw"]
    self.history = s["history"]
    self.last_move = s["last_move"]
    self.blocked = s["blocked"]
    self.selected_point = None
    return True

  # ---------- regles ----------
  def check_win(self, player):
    for line in self.rules.lines:
      if all(self.board[p] == player for p in line):
        self.winning_line = line
        return True
    return False

  def has_moves(self, player):
    if not any(v is None for v in self.board.values()):
      return False
    if self.unplaced[player] > 0:
      return True
    for p in POINTS_CONFIG:
      if self.board[p] == player:
        if self.rules.fly:
          return True
        if any(self.board[q] is None for q in self.rules.adj[p]):
          return True
    return False

  def register_position(self):
    """Compta les repeticions de posició i declara taules si cal."""
    if not self.track or self.winner:
      return
    key = (
        tuple(self.board[p] for p in POINTS_CONFIG),
        self.turn,
        self.unplaced["W"],
        self.unplaced["B"],
    )
    self.history[key] = self.history.get(key, 0) + 1
    if self.history[key] >= REPETITIONS_FOR_DRAW or self.move_count >= MAX_MOVES:
      self.draw = True

  def handle_click(self, point, my_role):
    if self.winner or self.draw or self.turn != my_role:
      return False

    snap = self.snapshot()
    opponent = "B" if self.turn == "W" else "W"
    moved = False
    src = None

    # FASE 1: COL·LOCACIÓ DE FITXES
    if self.unplaced[self.turn] > 0:
      if self.board[point] is None:
        self.board[point] = self.turn
        self.unplaced[self.turn] -= 1
        if self.check_win(self.turn):
          self.winner = self.turn
        else:
          self.turn = opponent
        moved = True

    # FASE 2: MOVIMENT DE FITXES
    else:
      if self.selected_point is None:
        if self.board[point] == self.turn:
          self.selected_point = point
      else:
        if point == self.selected_point:
          self.selected_point = None
        elif self.board[point] == self.turn:
          self.selected_point = point
        elif can_move_to(self.selected_point, point, self.board, self.rules):
          src = self.selected_point
          self.board[point] = self.turn
          self.board[src] = None
          self.selected_point = None
          if self.check_win(self.turn):
            self.winner = self.turn
          else:
            self.turn = opponent
          moved = True

    if moved:
      self.last_move = (src, point)
      if not self.winner and not self.has_moves(opponent):
        self.winner = my_role      # l'altre es queda bloquejat
        self.blocked = True
      self.move_count += 1
      self.stack.append(snap)
      self.register_position()

    return moved


# ---------------------------------------------------------------
# TRES EN RATLLA: BOT (minimax + alfa-beta + aprofundiment iteratiu)
# ---------------------------------------------------------------

IDX = {p: i for i, p in enumerate(POINTS_CONFIG)}
WIN = 10000
INF = 10 ** 9
_SYM = (None, "W", "B")
_IDX_CACHE = {}


def idx_tables(rules):
  if rules.diag not in _IDX_CACHE:
    lines = [tuple(IDX[p] for p in l) for l in rules.lines]
    lop = [[l for l in lines if i in l] for i in range(24)]
    adj = [[IDX[q] for q in rules.adj[p]] for p in POINTS_CONFIG]
    _IDX_CACHE[rules.diag] = (lines, lop, adj)
  return _IDX_CACHE[rules.diag]


class Timeout(Exception):
  pass


class Bot:
  """1 = blanques, 2 = negres.

  think: segons màxims de reflexió. max_depth: profunditat màxima.
  blunder: probabilitat de fer una jugada a l'atzar (nivells fàcils).
  """

  def __init__(self, think=0.8, max_depth=12, blunder=0.0):
    self.think = think
    self.max_depth = max_depth
    self.blunder = blunder
    self.b = [0] * 24
    self.unp = {1: 7, 2: 7}
    self.deadline = 0
    self.nodes = 0
    self.fly = True
    self.lines, self.lop, self.adj = idx_tables(Rules())

  # ---------- regles ----------
  def reachable(self, pl, e, line):
    if self.unp[pl] > 0 or self.fly:
      return True
    return any(self.b[n] == pl and n not in line for n in self.adj[e])

  def win_points(self, pl):
    """Punts buits on 'pl' completaria una línia el proper torn."""
    pts = set()
    b = self.b
    for line in self.lines:
      cnt, empty = 0, None
      for i in line:
        if b[i] == pl:
          cnt += 1
        elif b[i] == 0:
          empty = i
      if cnt == 2 and empty is not None and self.reachable(pl, empty, line):
        pts.add(empty)
    return pts

  def moves(self, pl, only=None):
    b = self.b
    empt = [i for i in range(24) if b[i] == 0 and (only is None or i == only)]
    if self.unp[pl] > 0:
      return [(None, d) for d in empt]
    res = []
    for s in range(24):
      if b[s] == pl:
        if self.fly:
          res.extend((s, d) for d in empt)
        else:
          res.extend((s, d) for d in self.adj[s]
                     if b[d] == 0 and (only is None or d == only))
    return res

  def apply(self, pl, m):
    s, d = m
    if s is None:
      self.unp[pl] -= 1
    else:
      self.b[s] = 0
    self.b[d] = pl
    return any(all(self.b[i] == pl for i in l) for l in self.lop[d])

  def undo(self, pl, m):
    s, d = m
    self.b[d] = 0
    if s is None:
      self.unp[pl] += 1
    else:
      self.b[s] = pl

  def key_after(self, pl, m):
    """Clau de posició (la mateixa que fa servir Morris.register_position)."""
    self.apply(pl, m)
    key = (
        tuple(_SYM[v] for v in self.b),
        "B" if pl == 1 else "W",
        self.unp[1],
        self.unp[2],
    )
    self.undo(pl, m)
    return key

  # ---------- heurística ----------
  def order(self, pl, m):
    s_, d = m
    sc = 0
    for l in self.lop[d]:
      a = o = 0
      for i in l:
        if i == s_:
          continue
        v = self.b[i]
        if v == pl:
          a += 1
        elif v:
          o += 1
      if o == 0:
        sc += (1, 4, 0)[a]
      elif a == 0:
        sc += (0, 2, 3)[o]
    return sc

  def evaluate(self, pl):
    s = 0
    b = self.b
    for l in self.lines:
      a = o = 0
      for i in l:
        v = b[i]
        if v == pl:
          a += 1
        elif v:
          o += 1
      if o == 0:
        s += (0, 2, 6, 0)[a]
      elif a == 0:
        s -= (0, 2, 6, 0)[o]
    return s

  # ---------- cerca ----------
  def nega(self, pl, depth, alpha, beta, ply):
    self.nodes += 1
    if self.nodes & 255 == 0 and time.time() > self.deadline:
      raise Timeout
    opp = 3 - pl
    if self.win_points(pl):
      return WIN - ply
    threats = self.win_points(opp)
    if len(threats) >= 2:
      return -(WIN - ply - 1)
    if depth == 0:
      return self.evaluate(pl)
    only = next(iter(threats)) if threats else None
    mv = self.moves(pl, only)
    if not mv:
      return -(WIN - ply - 1)
    mv.sort(key=lambda m: -self.order(pl, m))
    best = -INF
    for m in mv:
      self.apply(pl, m)
      sc = -self.nega(opp, depth - 1, -beta, -alpha, ply + 1)
      self.undo(pl, m)
      if sc > best:
        best = sc
        if sc > alpha:
          alpha = sc
          if alpha >= beta:
            break
    return best

  def choose(self, game, role):
    """Retorna (origen|None, destí) en índexs, o None si no pot moure."""
    pl = 1 if role == "W" else 2
    opp = 3 - pl
    self.fly = game.rules.fly
    self.lines, self.lop, self.adj = idx_tables(game.rules)
    self.b = [0] * 24
    for p, v in game.board.items():
      if v:
        self.b[IDX[p]] = 1 if v == "W" else 2
    self.unp = {1: game.unplaced["W"], 2: game.unplaced["B"]}

    mv = self.moves(pl)
    if not mv:
      return None
    random.shuffle(mv)                       # varietat entre jugades iguals
    for m in mv:                             # victòria immediata
      won = self.apply(pl, m)
      self.undo(pl, m)
      if won:
        return m
    if self.blunder and random.random() < self.blunder:
      return random.choice(mv)               # nivells fàcils: despistades
    threats = self.win_points(opp)
    if len(threats) == 1:                    # bloqueig obligat
      forced = [m for m in mv if m[1] in threats]
      if forced:
        mv = forced
    if len(mv) == 1:
      return mv[0]
    mv.sort(key=lambda m: -self.order(pl, m))

    # Evitar taules: una jugada que repeteix la posició per tercer cop
    # val DRAW_SCORE (negatiu), i les que s'hi acosten tenen una petita
    # penalització perquè el bot no es posi a fer voltes.
    hist = getattr(game, "history", {})
    pen = {}
    for m in mv:
      c = hist.get(self.key_after(pl, m), 0)
      pen[m] = None if c + 1 >= REPETITIONS_FOR_DRAW else c * 3

    best = mv[0]
    snap = (self.b[:], dict(self.unp))
    self.deadline = time.time() + self.think
    self.nodes = 0
    for depth in range(1, self.max_depth + 1):
      try:
        cur, cur_sc, alpha = None, -INF, -INF
        for m in mv:
          if pen[m] is None:
            sc = DRAW_SCORE
          else:
            self.apply(pl, m)
            sc = -self.nega(opp, depth - 1, -INF, -alpha, 1) - pen[m]
            self.undo(pl, m)
          if sc > cur_sc:
            cur_sc, cur = sc, m
            alpha = max(alpha, sc)
        best = cur
        mv.remove(cur)
        mv.insert(0, cur)                    # el millor primer a la següent profunditat
        if abs(cur_sc) >= WIN - 100:         # victòria/derrota forçada trobada
          break
      except Timeout:
        self.b, self.unp = snap
        break
    return best

  def play(self, game, role):
    m = self.choose(game, role)
    if m is None:
      return
    s, d = m
    if s is not None:
      game.handle_click(POINTS_CONFIG[s], role)   # selecciona la fitxa
    game.handle_click(POINTS_CONFIG[d], role)     # i la mou / col·loca


# ---------------------------------------------------------------
# 4 EN RATLLA: JOC
# ---------------------------------------------------------------

from ratlla_engine_c4 import (
    Connect4, C4_COLS, C4_ROWS, C4_H, C4_ORDER, C4_COLMASK, C4_WSCORE, _popcount, _c4_windows, C4_WINDOWS, C4_CENTER, c4_has4,
)
class C4Bot:

  def __init__(self, think=0.8, max_depth=14, blunder=0.0):
    self.think = think
    self.max_depth = max_depth
    self.blunder = blunder
    self.deadline = 0
    self.nodes = 0
    self.tt = {}

  def evaluate(self, me, opp):
    s = (_popcount(me & C4_CENTER) - _popcount(opp & C4_CENTER)) * 3
    for w in C4_WINDOWS:
      a = _popcount(me & w)
      o = _popcount(opp & w)
      if o == 0:
        s += C4_WSCORE[a]
      elif a == 0:
        s -= C4_WSCORE[o]
    return s

  def nega(self, me, opp, mask, depth, alpha, beta, ply):
    self.nodes += 1
    if self.nodes & 255 == 0 and time.time() > self.deadline:
      raise Timeout
    moves = []
    for c in C4_ORDER:
      if not ((mask >> (c * C4_H + C4_ROWS - 1)) & 1):
        b = (mask + (1 << (c * C4_H))) & C4_COLMASK[c]
        if c4_has4(me | b):
          return WIN - ply
        moves.append(b)
    if not moves:
      return 0
    if depth == 0:
      return self.evaluate(me, opp)

    key = (me, mask)
    alpha0 = alpha
    e = self.tt.get(key)
    if e is not None and e[0] >= depth:
      flag, val = e[1], e[2]
      if flag == 0:
        return val
      if flag == 1:
        alpha = max(alpha, val)
      else:
        beta = min(beta, val)
      if alpha >= beta:
        return val

    best = -INF
    for b in moves:
      sc = -self.nega(opp, me | b, mask | b, depth - 1, -beta, -alpha, ply + 1)
      if sc > best:
        best = sc
        if sc > alpha:
          alpha = sc
          if alpha >= beta:
            break
    if abs(best) < WIN - 100:
      flag = 2 if best <= alpha0 else (1 if best >= beta else 0)
      self.tt[key] = (depth, flag, best)
    return best

  def choose(self, game, pl):
    opp = 3 - pl
    p = [0, 0, 0]
    mask = 0
    for c in range(C4_COLS):
      for r in range(C4_ROWS):
        v = game.grid[c][r]
        if v:
          bit = 1 << (c * C4_H + r)
          p[v] |= bit
          mask |= bit

    moves = [c for c in C4_ORDER if game.legal(c)]
    if not moves:
      return None

    def bit_of(c):
      return (mask + (1 << (c * C4_H))) & C4_COLMASK[c]

    for c in moves:                          # victòria immediata
      if c4_has4(p[pl] | bit_of(c)):
        return c
    if self.blunder and random.random() < self.blunder:
      return random.choice(moves)
    for c in moves:                          # bloqueig obligat
      if c4_has4(p[opp] | bit_of(c)):
        return c
    if len(moves) == 1:
      return moves[0]

    self.tt = {}
    self.nodes = 0
    self.deadline = time.time() + self.think
    best = moves[0]
    for depth in range(1, self.max_depth + 1):
      try:
        cur, cur_sc, alpha = None, -INF, -INF
        for c in moves:
          b = bit_of(c)
          sc = -self.nega(p[opp], p[pl] | b, mask | b, depth - 1, -INF, -alpha, 1)
          if sc > cur_sc:
            cur_sc, cur = sc, c
            alpha = max(alpha, sc)
        best = cur
        moves.remove(cur)
        moves.insert(0, cur)
        if abs(cur_sc) >= WIN - 100:
          break
      except Timeout:
        break
    return best

  def play(self, game, pl):
    c = self.choose(game, pl)
    if c is not None:
      game.drop(c, pl)


BOT_PARAMS = {
    "morris": {
        "easy": dict(think=0.05, max_depth=1, blunder=0.4),
        "medium": dict(think=0.2, max_depth=3, blunder=0.1),
        "hard": dict(think=0.5 if HAS_JS else 0.8, max_depth=12),
        "impossible": dict(think=1.5 if HAS_JS else 3.0, max_depth=40),
    },
    "c4": {
        "easy": dict(think=0.05, max_depth=2, blunder=0.35),
        "medium": dict(think=0.2, max_depth=4, blunder=0.08),
        "hard": dict(think=0.5 if HAS_JS else 0.8, max_depth=14),
        "impossible": dict(think=1.5 if HAS_JS else 3.0, max_depth=42),
    },
    "chess": {
        "easy": dict(think=0.05, max_depth=1, blunder=0.35),
        "medium": dict(think=0.3, max_depth=2, blunder=0.08),
        "hard": dict(think=0.6 if HAS_JS else 1.0, max_depth=4),
        "impossible": dict(think=1.5 if HAS_JS else 3.0, max_depth=8),
    },
    "go": {
        "easy": dict(think=0, blunder=0.3, playouts=False),
        "medium": dict(think=0, blunder=0.06, playouts=False),
        "hard": dict(think=0.6 if HAS_JS else 1.0, blunder=0, playouts=True, top=6),
        "impossible": dict(think=1.5 if HAS_JS else 3.0, blunder=0, playouts=True, top=8),
    },
}

# La pista fa servir sempre el bot més fort, així és la millor jugada possible
HINT_PARAMS = {k: BOT_PARAMS[k]["impossible"] for k in BOT_PARAMS}


# ---------------------------------------------------------------
# ESCACS: JOC (regles completes, sense promoció triada: sempre dama)
# ---------------------------------------------------------------
# Tauler de 64 caselles: índex = fila * 8 + columna, fila 0 = dalt (negres).
# Peces: 1 peó, 2 cavall, 3 alfil, 4 torre, 5 dama, 6 rei.
# Positiu = blanques, negatiu = negres.
from ratlla_engine_chess import (
    CH_KNIGHT, CH_KING, CH_BISHOP_RAYS, CH_ROOK_RAYS, _init_chess_tables, CH_START, CH_CMASK, CH_VAL, CH_MATE, _build_pst, CH_PST_W, CH_PST_B, Chess,
)
class ChessBot:

  def __init__(self, think=0.8, max_depth=4, blunder=0.0):
    self.think = think
    self.max_depth = max_depth
    self.blunder = blunder
    self.deadline = 0
    self.nodes = 0

  def evaluate(self, pos):
    sc = 0
    for sq, p in enumerate(pos.board):
      if p:
        if p > 0:
          sc += CH_VAL[p] + CH_PST_W[p][sq]
        else:
          sc -= CH_VAL[-p] + CH_PST_B[-p][sq]
    return sc if pos.side == 1 else -sc

  def order(self, pos, moves):
    b = pos.board

    def key(m):
      f, t, pr, fl = m
      v = b[t]
      sc = 0
      if v:
        sc = 10 * CH_VAL[abs(v)] - CH_VAL[abs(b[f])] // 10
      elif fl == 1:
        sc = 1000
      if pr:
        sc += CH_VAL[pr]
      return -sc

    return sorted(moves, key=key)

  def qs(self, pos, alpha, beta, ply):
    self.nodes += 1
    if self.nodes & 255 == 0 and time.time() > self.deadline:
      raise Timeout
    stand = self.evaluate(pos)
    if stand >= beta:
      return stand
    if stand > alpha:
      alpha = stand
    if ply >= 8:
      return stand
    s = pos.side
    ki = 0 if s == 1 else 1
    for m in self.order(pos, pos.gen(True)):
      rec = pos.make(m)
      if pos.attacked(pos.kpos[ki], -s):
        pos.unmake(rec)
        continue
      sc = -self.qs(pos, -beta, -alpha, ply + 1)
      pos.unmake(rec)
      if sc >= beta:
        return sc
      if sc > alpha:
        alpha = sc
    return alpha

  def nega(self, pos, depth, alpha, beta, ply):
    self.nodes += 1
    if self.nodes & 255 == 0 and time.time() > self.deadline:
      raise Timeout
    if pos.half >= 100:
      return 0
    s = pos.side
    ki = 0 if s == 1 else 1
    incheck = pos.attacked(pos.kpos[ki], -s)
    if incheck and ply < 12:
      depth += 1
    if depth <= 0:
      return self.qs(pos, alpha, beta, 0)
    best = -INF
    any_legal = False
    for m in self.order(pos, pos.gen()):
      rec = pos.make(m)
      if pos.attacked(pos.kpos[ki], -s):
        pos.unmake(rec)
        continue
      any_legal = True
      sc = -self.nega(pos, depth - 1, -beta, -alpha, ply + 1)
      pos.unmake(rec)
      if sc > best:
        best = sc
        if sc > alpha:
          alpha = sc
          if alpha >= beta:
            break
    if not any_legal:
      return -(CH_MATE - ply) if incheck else 0
    return best

  def choose(self, game, role=None):
    """Retorna el moviment (f, t, promoció, marca) o None si no n'hi ha."""
    pos = game.clone()
    moves = pos.legal_moves()
    if not moves:
      return None
    if len(moves) == 1:
      return moves[0]
    random.shuffle(moves)
    if self.blunder and random.random() < self.blunder:
      return random.choice(moves)
    moves = self.order(pos, moves)

    # Evitar taules per repetició quan no cal (com els altres bots)
    hist = getattr(game, "history", {})
    s = pos.side
    pen = {}
    for m in moves:
      rec = pos.make(m)
      c = hist.get((tuple(pos.board), pos.side, pos.castle, pos.ep), 0)
      pos.unmake(rec)
      pen[m] = None if c + 1 >= 3 else c * 20

    best = moves[0]
    self.deadline = time.time() + self.think
    self.nodes = 0
    for depth in range(1, self.max_depth + 1):
      try:
        cur, cur_sc, alpha = None, -INF, -INF
        for m in moves:
          if pen[m] is None:
            sc = 0
          else:
            rec = pos.make(m)
            sc = -self.nega(pos, depth - 1, -INF, -alpha, 1) - pen[m]
            pos.unmake(rec)
          if sc > cur_sc:
            cur_sc, cur = sc, m
            alpha = max(alpha, sc)
        best = cur
        moves.remove(cur)
        moves.insert(0, cur)
        if abs(cur_sc) >= CH_MATE - 100:
          break
      except Timeout:
        break
    return best

  def play(self, game, role=None):
    m = self.choose(game, role)
    if m is not None:
      game.play(m)


# ---------------------------------------------------------------
# GO 9x9: JOC (puntuació per àrees, komi 7,5, sense empats)
# ---------------------------------------------------------------

from ratlla_engine_go import (
    GO_N, GO_NB, go_group, go_play, go_area, Go,
)
class GoBot:
  """Bot senzill de Go: captura, salva les seves pedres i evita els ulls propis.

  Als nivells alts prova les millors jugades amb partides a l'atzar.
  """

  def __init__(self, think=0.5, blunder=0.0, playouts=False, top=6):
    self.think = think
    self.blunder = blunder
    self.playouts = playouts
    self.top = top

  def heuristic(self, game, board, nb, cap, i, color):
    opp = 3 - color
    r, c = divmod(i, GO_N)
    s = 0.0
    nbs = GO_NB[i]
    if cap == 0 and all(board[n] == color for n in nbs):
      s -= 100                                   # omplir un ull propi
    grp, libs = go_group(nb, i)
    if cap == 0 and len(libs) == 1:
      s -= 12 + 8 * len(grp)                     # s'auto-posa en atari
    elif len(libs) == 2:
      s -= 2
    s += 12 * cap
    seen_opp = set()
    seen_own = set()
    for n in nbs:
      if nb[n] == opp and n not in seen_opp:
        g1, l1 = go_group(nb, n)
        seen_opp |= g1
        if len(l1) == 1:
          s += 6 + 2 * len(g1)                   # posa l'adversari en atari
        elif len(l1) == 2:
          s += 1
      elif board[n] == color and n not in seen_own:
        g0, l0 = go_group(board, n)
        seen_own |= g0
        if len(l0) == 1:                         # estava en atari: la salva?
          g2, l2 = go_group(nb, n)
          if len(l2) >= 2:
            s += 10 + 3 * len(g0)
    d = min(r, c, GO_N - 1 - r, GO_N - 1 - c)
    s += (-5, 0, 3, 4, 4)[d]
    lm = game.last_move
    if isinstance(lm, int):
      lr, lc = divmod(lm, GO_N)
      if abs(lr - r) + abs(lc - c) <= 2:
        s += 2
    return s + random.random() * 1.5

  def playout(self, board, to_move, me):
    """Partida a l'atzar fins al final. True si 'me' guanya."""
    b = board
    color = to_move
    passes = 0
    for _ in range(80):
      empt = [i for i in range(GO_N * GO_N) if b[i] == 0]
      random.shuffle(empt)
      moved = False
      for i in empt[:10]:
        if all(b[n] == color for n in GO_NB[i]):
          continue
        res = go_play(b, i, color)
        if res is not None:
          b = res[0]
          moved = True
          break
      if moved:
        passes = 0
      else:
        passes += 1
        if passes >= 2:
          break
      color = 3 - color
    black, white = go_area(b)
    return (black > white + Go.KOMI) == (me == 1)

  def choose(self, game, role):
    """Retorna l'índex de la casella, o None si el millor és passar."""
    color = 1 if role == "B" else 2
    board = game.board
    cands = []
    for i in range(GO_N * GO_N):
      if board[i]:
        continue
      res = go_play(board, i, color)
      if res is not None and tuple(res[0]) not in game.history:
        cands.append((i, res))
    if not cands:
      return None
    if game.passes >= 1:                         # l'altre ha passat: passa si guanyes
      black, white = go_area(board)
      mine, theirs = ((black, white + Go.KOMI) if color == 1
                      else (white + Go.KOMI, black))
      if mine > theirs:
        return None
    scored = sorted(
        ((self.heuristic(game, board, nb, cap, i, color), i, nb)
         for i, (nb, cap) in cands), reverse=True)
    if scored[0][0] < -40:
      return None                                # només queden jugades dolentes
    ok = [x for x in scored if x[0] > -40]
    if self.blunder and random.random() < self.blunder:
      return random.choice(ok)[1]
    if not self.playouts or len(ok) == 1:
      return ok[0][1]
    top = ok[:self.top]
    wins = [0] * len(top)
    tries = [0] * len(top)
    deadline = time.time() + self.think
    n = 0
    while time.time() < deadline:
      k = n % len(top)
      n += 1
      if self.playout(top[k][2], 3 - color, color):
        wins[k] += 1
      tries[k] += 1
    best = max(range(len(top)), key=lambda k: (
        top[k][0] * 0.6 + 30 * (wins[k] / tries[k] if tries[k] else 0.5)))
    return top[best][1]

  def play(self, game, role):
    i = self.choose(game, role)
    if i is None:
      game.pass_move(role)
    else:
      game.handle_click(i, role)


def make_bot(kind, params):
  return {"morris": Bot, "c4": C4Bot, "chess": ChessBot, "go": GoBot}[kind](**params)


# ---------------------------------------------------------------
# ANIMACIONS
# ---------------------------------------------------------------


class MoveAnim:
  """Fitxa de Tres en ratlla: llisca (src -> dst) o creix (col·locació)."""

  def __init__(self, owner, src_pos, dst_point, dur):
    self.owner = owner
    self.src = src_pos
    self.dst_point = dst_point
    self.dst = POINT_POSITIONS[dst_point]
    self.dur = dur
    self.start = time.time()

  def t(self):
    return min(1.0, (time.time() - self.start) / self.dur)

  def active(self):
    return time.time() - self.start < self.dur


class C4Anim:
  """Fitxa de 4 en ratlla caient."""

  def __init__(self, col, row, owner, dur):
    self.col = col
    self.row = row
    self.owner = owner
    self.dur = dur
    self.start = time.time()

  def t(self):
    return min(1.0, (time.time() - self.start) / self.dur)

  def active(self):
    return time.time() - self.start < self.dur


# ---------------------------------------------------------------
# MENÚS
# ---------------------------------------------------------------

NUM_KEYS = [
    (pygame.K_1, pygame.K_KP1),
    (pygame.K_2, pygame.K_KP2),
    (pygame.K_3, pygame.K_KP3),
    (pygame.K_4, pygame.K_KP4),
    (pygame.K_5, pygame.K_KP5),
    (pygame.K_6, pygame.K_KP6),
    (pygame.K_7, pygame.K_KP7), (pygame.K_8, pygame.K_KP8),
    (pygame.K_9, pygame.K_KP9),
]
C4_KEYS = [
    (pygame.K_1, pygame.K_KP1), (pygame.K_2, pygame.K_KP2),
    (pygame.K_3, pygame.K_KP3), (pygame.K_4, pygame.K_KP4),
    (pygame.K_5, pygame.K_KP5), (pygame.K_6, pygame.K_KP6),
    (pygame.K_7, pygame.K_KP7),
]


def get_buttons(n):
  return [pygame.Rect(*r) for r in _premium_secondary.rects(n)]


# ---------- cadenes i cadenat (nivell bloquejat) ----------

_LINK_CACHE = {}


def chain_link(kind, angle):
  key = (kind, round(angle))
  if key not in _LINK_CACHE:
    surf = pygame.Surface((40, 24), pygame.SRCALPHA)
    if kind == 0:
      pygame.draw.ellipse(surf, (86, 92, 103), (2, 4, 36, 16), 6)
      pygame.draw.ellipse(surf, (194, 200, 206), (7, 7, 26, 10), 2)
      pygame.draw.arc(surf, (255, 255, 255, 100), (8, 6, 20, 8), math.pi, 2 * math.pi, 2)
    else:
      pygame.draw.ellipse(surf, (92, 96, 109), (8, 2, 24, 20), 6)
      pygame.draw.ellipse(surf, (197, 201, 208), (12, 6, 16, 12), 2)
    _LINK_CACHE[key] = pygame.transform.rotate(surf, -angle)
  return _LINK_CACHE[key]


def draw_chain(p1, p2):
  dx, dy = p2[0] - p1[0], p2[1] - p1[1]
  dist = math.hypot(dx, dy)
  if dist == 0:
    return
  angle = math.degrees(math.atan2(dy, dx))
  step = 20
  for i in range(int(dist // step) + 1):
    t = i * step / dist
    s = chain_link(i % 2, angle)
    SCREEN.blit(s, (p1[0] + dx * t - s.get_width() // 2, p1[1] + dy * t - s.get_height() // 2))


def draw_padlock(cx, cy):
  pygame.draw.arc(SCREEN, (108, 112, 120), (cx - 16, cy - 31, 32, 34), 0, math.pi, 6)
  pygame.draw.arc(SCREEN, (208, 212, 216), (cx - 13, cy - 28, 26, 28), 0, math.pi, 2)
  body = pygame.Rect(cx - 22, cy - 3, 44, 34)
  pygame.draw.rect(SCREEN, (214, 164, 54), body, border_radius=8)
  pygame.draw.rect(SCREEN, (120, 84, 21), body, 3, border_radius=8)
  pygame.draw.rect(SCREEN, (236, 197, 93), (body.x + 4, body.y + 4, body.w - 8, 8), border_radius=4)
  pygame.draw.circle(SCREEN, (71, 51, 15), (cx, cy + 10), 5)
  pygame.draw.rect(SCREEN, (71, 51, 15), (cx - 2, cy + 11, 4, 10), border_radius=2)


def draw_locked_overlay(rect):
  veil = pygame.Surface(rect.size, pygame.SRCALPHA)
  pygame.draw.rect(veil, (16, 18, 22, 55), veil.get_rect(), border_radius=14)
  SCREEN.blit(veil, rect.topleft)
  prev_clip = SCREEN.get_clip()
  SCREEN.set_clip(rect.inflate(-6, -8))
  draw_chain((rect.x + 8, rect.y + 12), (rect.right - 8, rect.bottom - 12))
  draw_chain((rect.x + 8, rect.bottom - 12), (rect.right - 8, rect.y + 12))
  SCREEN.set_clip(prev_clip)


MENU_NAMES = {"morris": "Tres en ratlla", "c4": "4 en ratlla", "chess": "Escacs",
              "go": "Go", "shop": "Botiga", "settings": "Regles"}


def draw_menu_icon(key, a):
  """Dibuix que representa cada opció del menú principal, dins del rectangle 'a'."""
  st = current_style()
  cx, cy = a.centerx, a.centery
  u = min(a.width, a.height) / 100.0
  if key == "morris":
    half = int(38 * u)
    lw = max(2, int(3 * u))
    for k in (1.0, 0.64, 0.30):
      hs = int(half * k)
      pygame.draw.rect(SCREEN, LINE_COLOR, (cx - hs, cy - hs, 2 * hs, 2 * hs), lw)
    h3 = int(half * 0.30)
    for x1, y1, x2, y2 in ((cx, cy - half, cx, cy - h3), (cx, cy + h3, cx, cy + half),
                           (cx - half, cy, cx - h3, cy), (cx + h3, cy, cx + half, cy)):
      pygame.draw.line(SCREEN, LINE_COLOR, (x1, y1), (x2, y2), lw)
    m = int(half * 0.64)
    for px, py, side in ((-half, -half, "w"), (m, -m, "b"), (-m, m, "b"),
                         (half, half, "w"), (0, -half, "b")):
      fill, border = st[side]
      draw_disc((cx + px, cy + py), fill, border, st["deco"], max(6, int(8 * u)))
  elif key == "c4":
    cols, rows = 5, 4
    cell = int(min(a.width / cols, a.height / rows)) - 2
    w, h = cell * cols, cell * rows
    x0, y0 = cx - w // 2, cy - h // 2
    bt = BOARD_THEMES[SAVE["equipped"]["boards"]]
    pygame.draw.rect(SCREEN, bt["c4"], (x0, y0, w, h), border_radius=10)
    discs = {(1, 3): 1, (2, 3): 2, (3, 3): 1, (1, 2): 2, (2, 2): 1, (3, 2): 2, (2, 1): 1}
    for r in range(rows):
      for c in range(cols):
        pos = (x0 + c * cell + cell // 2, y0 + r * cell + cell // 2)
        v = discs.get((c, r))
        if v:
          fill, border = st["c%d" % v]
          pygame.draw.circle(SCREEN, fill, pos, cell // 2 - 3)
          pygame.draw.circle(SCREEN, border, pos, cell // 2 - 3, 2)
        else:
          pygame.draw.circle(SCREEN, bt["c4dark"], pos, cell // 2 - 3)
  elif key == "chess":
    fill, border = st["w"]
    draw_shadow(cx, cy + int(44 * u), int(30 * u), int(7 * u))
    draw_chess_piece(2, cx, cy + int(8 * u), int(50 * u), fill, border)
  elif key == "go":
    n = 5
    step = int(min(a.width, a.height) * 0.80 / (n - 1))
    half = step * (n - 1) // 2
    wood = _mix(BG_COLOR, (205, 160, 85), 0.65)
    pygame.draw.rect(SCREEN, wood, (cx - half - 14, cy - half - 14, 2 * half + 28, 2 * half + 28),
                     border_radius=10)
    for i in range(n):
      pygame.draw.line(SCREEN, LINE_COLOR, (cx - half, cy - half + i * step),
                       (cx + half, cy - half + i * step), 2)
      pygame.draw.line(SCREEN, LINE_COLOR, (cx - half + i * step, cy - half),
                       (cx - half + i * step, cy + half), 2)
    for c, r, side in ((1, 1, "b"), (2, 1, "w"), (2, 2, "b"), (1, 2, "w"),
                       (3, 3, "b"), (3, 2, "w")):
      fill, border = st[side]
      pos = (cx - half + c * step, cy - half + r * step)
      draw_disc(pos, fill, border, st["deco"], int(step * 0.43))
      pygame.draw.circle(SCREEN, _mix(fill, (255, 255, 255), 0.4),
                         (pos[0] - step // 5, pos[1] - step // 5), max(2, step // 9))
  elif key == "shop":
    gold, dark = (236, 170, 40), (150, 100, 20)
    pygame.draw.arc(SCREEN, dark, (cx - int(16 * u), cy - int(46 * u), int(32 * u), int(40 * u)),
                    0, math.pi, max(3, int(5 * u)))
    body = [(cx - int(32 * u), cy - int(12 * u)), (cx + int(32 * u), cy - int(12 * u)),
            (cx + int(40 * u), cy + int(38 * u)), (cx - int(40 * u), cy + int(38 * u))]
    pygame.draw.polygon(SCREEN, gold, body)
    pygame.draw.polygon(SCREEN, dark, body, 3)
    pygame.draw.circle(SCREEN, (255, 225, 120), (cx, cy + int(14 * u)), int(14 * u))
    pygame.draw.circle(SCREEN, dark, (cx, cy + int(14 * u)), int(14 * u), 3)
    pygame.draw.circle(SCREEN, dark, (cx, cy + int(14 * u)), int(6 * u), 2)
  else:                                                    # regles: un engranatge
    col = (120, 110, 100)
    r1, r2 = 24 * u, 36 * u
    for i in range(8):
      ang = i * math.pi / 4
      pts = [(cx + r1 * math.cos(ang - 0.3), cy + r1 * math.sin(ang - 0.3)),
             (cx + r2 * math.cos(ang - 0.17), cy + r2 * math.sin(ang - 0.17)),
             (cx + r2 * math.cos(ang + 0.17), cy + r2 * math.sin(ang + 0.17)),
             (cx + r1 * math.cos(ang + 0.3), cy + r1 * math.sin(ang + 0.3))]
      pygame.draw.polygon(SCREEN, col, pts)
    pygame.draw.circle(SCREEN, col, (cx, cy), int(27 * u))
    pygame.draw.circle(SCREEN, _mix(BG_COLOR, (255, 255, 255), 0.3), (cx, cy), int(11 * u))


def draw_square_menu(title, subtitle, opts, mouse_pos, hint):
  """Menú principal: quadrats amb una imatge i només el nom del joc."""
  draw_background("menu")
  t = BIG_FONT.render(title, True, _S_INK)
  SCREEN.blit(t, (WIDTH // 2 - t.get_width() // 2, 22))
  sub = FONT.render(subtitle, True, _S_MUTED)
  SCREEN.blit(sub, (WIDTH // 2 - sub.get_width() // 2, 78))

  for rect, o in zip(get_buttons(len(opts)), opts):
    key, label, desc, enabled = o[:4]
    hover = enabled and rect.collidepoint(mouse_pos)
    r = rect
    pygame.draw.rect(SCREEN, _mix(BG_COLOR, (0, 0, 0), 0.2),
                     (r.x + 3, r.y + 7, r.width, r.height))
    pygame.draw.rect(SCREEN, _S_ACTIVE if hover else _S_PANEL, r)
    pygame.draw.rect(SCREEN, _S_GOLD if hover else _S_LINE, r,
                     2)
    panel = pygame.Rect(r.x + 12, r.y + 12, r.width - 24, r.height - 62)
    pygame.draw.rect(SCREEN, _mix(BG_COLOR, (255, 255, 255), 0.25), panel)
    draw_menu_icon(key, panel)
    name = FONT.render(MENU_NAMES.get(key, label), True, _S_INK)
    SCREEN.blit(name, (r.centerx - name.get_width() // 2, r.bottom - 48))
    short = SMALL.render(desc, True, _S_MUTED)
    if short.get_width() > r.width - 12:
      short = pygame.transform.smoothscale(short, (r.width - 12, short.get_height()))
    SCREEN.blit(short, (r.centerx - short.get_width() // 2, r.bottom - 24))

  h = FONT.render(hint, True, _S_MUTED)
  SCREEN.blit(h, (WIDTH // 2 - h.get_width() // 2, HEIGHT - 34))


def draw_choice_menu(title, subtitle, opts, mouse_pos, hint):
  """opts: llista de (clau, text, descripció, activat[, bloquejat])."""
  if len(opts) >= 6:
    draw_square_menu(title, subtitle, opts, mouse_pos, hint)
    return
  draw_background("menu")

  t = BIG_FONT.render(title, True, _S_INK)
  SCREEN.blit(t, (WIDTH // 2 - t.get_width() // 2, 110))

  sub = FONT.render(subtitle, True, _S_MUTED)
  SCREEN.blit(sub, (WIDTH // 2 - sub.get_width() // 2, 180))

  for i, (rect, o) in enumerate(zip(get_buttons(len(opts)), opts)):
    key, label, desc, enabled = o[:4]
    locked = len(o) > 4 and o[4]
    hover = enabled and rect.collidepoint(mouse_pos)
    fill = (
        _S_ACTIVE if hover else _S_PANEL
    ) if enabled else (155, 155, 155)

    pygame.draw.rect(SCREEN, fill, rect)
    pygame.draw.rect(
        SCREEN, _S_GOLD if hover else _S_LINE, rect,
        2)

    if locked:
      draw_locked_overlay(rect)
      plate = pygame.Rect(rect.centerx - 133, rect.centery - 24, 266, 48)
      pygame.draw.rect(SCREEN, (204, 207, 209), plate)
      pygame.draw.rect(SCREEN, (81, 85, 90), plate, 2)
      draw_padlock(plate.x + 30, plate.centery - 6)
      title = TITLE_FONT.render(f"{i + 1} - {label}", True, (23, 24, 25))
      if title.get_width() > plate.width - 65:
        title = pygame.transform.smoothscale(title, (plate.width - 65, title.get_height()))
      SCREEN.blit(title, title.get_rect(center=(plate.centerx + 23, plate.centery)))
      # El requisit és sempre el mateix, independentment del saldo actual.
      cost = SMALL.render(f"{UNLOCK_POINTS} punts", True, (0, 0, 0))
      SCREEN.blit(cost, cost.get_rect(midtop=(rect.centerx, rect.bottom + 8)))
      continue

    color = _S_INK if enabled else (55, 55, 55)
    compact = rect.height < 80
    t1 = TITLE_FONT.render(f"{i + 1} - {label}", True, color)
    SCREEN.blit(t1, (rect.centerx - t1.get_width() // 2,
                     rect.y + (3 if compact else 10)))
    t2 = FONT.render(desc, True, color)
    if t2.get_width() > rect.width - 18:
      t2 = pygame.transform.smoothscale(t2, (rect.width - 18, t2.get_height()))
    SCREEN.blit(t2, (rect.centerx - t2.get_width() // 2,
                     rect.y + (rect.height - 27 if compact else 48)))

  h = FONT.render(hint, True, _S_MUTED)
  SCREEN.blit(h, (WIDTH // 2 - h.get_width() // 2, HEIGHT - 60))


def menu_pick(opts, events):
  """Retorna la clau escollida, 'back' (ESC / M) o None."""
  rects = get_buttons(len(opts))
  for ev in events:
    if ev.type == pygame.KEYDOWN:
      if ev.key in (pygame.K_ESCAPE, pygame.K_m):
        return "back"
      for i, ks in enumerate(NUM_KEYS[:len(opts)]):
        if ev.key in ks and opts[i][3]:
          return opts[i][0]
    elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
      for r, o in zip(rects, opts):
        if r.collidepoint(ev.pos) and o[3]:
          return o[0]
  return None


# ---------------------------------------------------------------
# TEXTOS COMUNS
# ---------------------------------------------------------------

FIRST = {"morris": "W", "c4": 1, "chess": "W", "go": "B"}
SECOND = {"morris": "B", "c4": 2, "chess": "B", "go": "W"}
SIDE_NAMES = {
    "morris": ("LES BLANQUES", "LES NEGRES"),
    "c4": ("ELS VERMELLS", "ELS GROCS"),
    "chess": ("LES BLANQUES", "LES NEGRES"),
    "go": ("LES NEGRES", "LES BLANQUES"),
}
SIDE_DESC = {
    "morris": ("les blanques", "les negres"),
    "c4": ("els vermells", "els grocs"),
    "chess": ("les blanques", "les negres"),
    "go": ("les negres", "les blanques"),
}
LOCAL_NAMES = {
    "morris": ("Blanques", "Negres"),
    "c4": ("Vermells", "Grocs"),
    "chess": ("Blanques", "Negres"),
    "go": ("Negres", "Blanques"),
}
GAME_TITLES = {"morris": "Tres en ratlla", "c4": "4 en ratlla",
               "chess": "Escacs", "go": "Go 9x9", "dino": "Dino Run", "mines": "Buscamines"}


def draw_text_for(g, kind):
  """Motiu de les taules."""
  if kind in ("chess", "shogi"):
    return g.draw_reason or "Taules"
  if kind == "morris":
    return "Posició repetida o massa moviments"
  return "Tauler ple"


def side_label(kind, p):
  return SIDE_NAMES[kind][0 if p == FIRST[kind] else 1]


def record_text(app):
  if app.mode == "bot":
    w, l, d = SAVE["records"][app.kind][app.difficulty]
    return f"{LEVEL_INFO[app.difficulty][0].capitalize()}: {w}V  {l}D  {d}T"
  if app.mode == "local":
    a, b, c = SAVE["records"][app.kind]["local"]
    n1, n2 = (side_label("c4",1),side_label("c4",2)) if app.kind=="c4" else LOCAL_NAMES[app.kind]
    return f"{n1} {a}  {n2} {b}  Taules {c}"
  return ""


def hint_cost(app):
  """Punts que costa una pista: depèn del nivell del bot (o local)."""
  return HINT_COST[app.difficulty if app.mode == "bot" else "local"]


def undo_cost(app):
  """Punts que costa desfer una jugada (menys que una pista)."""
  return UNDO_COST[app.difficulty if app.mode == "bot" else "local"]


def draw_hud(app):
  pts = SMALL.render(f"Punts: {SAVE['points']}", True, SOFT_TEXT)
  if pts.get_width()>150: pts=pygame.transform.smoothscale(pts,(150,pts.get_height()))
  SCREEN.blit(pts, (20, 20))
  rec = record_text(app)
  if rec:
    r = SMALL.render(rec, True, SOFT_TEXT)
    if r.get_width()>190: r=pygame.transform.smoothscale(r,(190,max(11,int(r.get_height()*190/r.get_width()))))
    SCREEN.blit(r, (WIDTH - 20 - r.get_width(), 20))
  pygame.draw.line(SCREEN,(82,110,112),(20,47),(WIDTH-20,47),1)


def status_text(app):
  g = app.game
  kind = app.kind
  if kind == "dino":
    if g.winner:
      return f"Fi de la cursa · puntuació {g.score} · rècord {SAVE.get('dino_best', 0)}"
    return f"Salta amb ESPAI, W, fletxa amunt o clic · puntuació {g.score}"
  if g.winner:
    if app.mode == "bot":
      base = "Has guanyat!" if g.winner == app.me else "Ha guanyat l'ordinador"
    elif app.mode == "online":
      base = "Has guanyat!" if g.winner == app.me else "Ha guanyat el rival"
    else:
      base = f"GUANYEN {side_label(kind, g.winner)}!"
    if kind == "morris" and g.blocked:
      base += " (rival bloquejat)"
    elif kind == "chess":
      base += " (escac i mat)"
    return base
  if g.draw:
    return "TAULES"
  if app.mode == "bot" and g.turn == app.bot_role:
    return "L'ordinador està pensant..."
  who = side_label(kind, g.turn)
  if kind == "c4":
    return f"Torn: {who}"
  if kind in ("chess", "shogi"):
    return f"Torn: {who}" + (" - ESCAC!" if g.in_check() else "")
  if kind == "go":
    return f"Torn: {who}" + (" (el rival ha passat)" if g.passes else "")
  left = g.unplaced.get(g.turn, 0)
  if left > 0:
    return f"Col·locació - Torn: {who} (Restants: {left})"
  if g.rules.fly:
    return f"Moviment lliure - Torn: {who} (a qualsevol lloc buit)"
  return f"Moviment - Torn: {who} (a un espai adjacent)"


def draw_button(rect, label, enabled=True, mouse=None, small=False):
  mouse = mouse or mouse_pos()
  hover = enabled and rect.collidepoint(mouse)
  if enabled:
    fill = _S_ACTIVE if hover else _S_PANEL
    border = _S_GOLD if hover else _S_LINE
    color = _S_INK
  else:
    fill, border, color = (221,226,226), (165,175,176), _S_MUTED
  pygame.draw.rect(SCREEN, fill, rect)
  pygame.draw.rect(SCREEN, border, rect, 2)
  t = (SMALL if small else FONT).render(label, True, color)
  if t.get_width() > rect.width - 8:
    t = pygame.transform.smoothscale(t, (max(1, rect.width - 8), t.get_height()))
  SCREEN.blit(t, (rect.centerx - t.get_width() // 2,
                  rect.centery - t.get_height() // 2))


def game_buttons(app):
  """Botons de la partida (per jugar des del mòbil): (rect, clau, activat)."""
  y, h = HEIGHT - 48, 40
  if app.kind == "dino":
    items = [
        ("restart", "Reiniciar", True),
        ("menu", "Menú", True),
        ("save", "Desar", not app.game.winner),
    ]
  elif app.mode == "online":
    items = [("restart", "Reiniciar", True), ("menu", "Menú", True)]
  else:
    items = [
        ("restart", "Reiniciar", True),
        ("menu", "Menú", True),
        ("undo", "Desfer", app.can_undo()),
        ("hint", "Pista", app.can_hint()),
        ("save", "Desar", not app.game.winner and not app.game.draw),
    ]
    if app.kind == "go":
      items.append(("pass", "Passar", app.can_pass()))
  gap = 10
  w = (WIDTH - 2 * 30 - gap * (len(items) - 1)) // len(items)
  return [(pygame.Rect(30 + i * (w + gap), y, w, h), key, en)
          for i, (key, _label, en) in enumerate(items)], [i[1] for i in items]


def draw_footer(app):
  info = FONT.render(status_text(app), True, TEXT_COLOR)
  if info.get_width()>WIDTH-40: info=pygame.transform.smoothscale(info,(WIDTH-40,max(12,int(info.get_height()*(WIDTH-40)/info.get_width()))))
  SCREEN.blit(info, (WIDTH // 2 - info.get_width() // 2, HEIGHT - 82))
  rects, labels = game_buttons(app)
  online = app.mode == "online"
  names = {"restart": "Reiniciar", "menu": "Menú",
           "undo": ("Desfer" if online else
                    f"Desfer (x{SAVE['items']['undos']})" if SAVE["items"]["undos"] > 0
                    else f"Desfer (-{undo_cost(app)})"),
           "hint": ("Pista" if online else
                    f"Pista (x{SAVE['items']['hints']})" if SAVE["items"]["hints"] > 0
                    else f"Pista (-{hint_cost(app)})"),
           "pass": "Passar", "save": "Desar"}
  for (rect, key, en) in rects:
    if key == "save":
      draw_footer_save(rect, en)
    else:
      draw_button(rect, names[key], en, small=len(rects) > 4)


def back_button_rect():
  return pygame.Rect(15, 15, 120, 42)


# ---------------------------------------------------------------
# DIBUIX: TRES EN RATLLA
# ---------------------------------------------------------------


def current_style():
  return PIECE_STYLES[SAVE["equipped"]["pieces"]]


def draw_disc(pos, fill, border, deco, r):
  """Fitxa rodona amb l'estil escollit (llisa, amb anell o amb gemma)."""
  pos = (int(pos[0]), int(pos[1]))
  pygame.draw.circle(SCREEN, fill, pos, r)
  pygame.draw.circle(SCREEN, border, pos, r, 2)
  if deco == 1:
    pygame.draw.circle(SCREEN, border, pos, max(2, int(r * 0.62)), 2)
  elif deco == 2:
    pygame.draw.circle(SCREEN, _lighter(fill), pos, max(2, int(r * 0.38)))
  elif deco==3:
    pts=[(round(pos[0]+r*.65*math.cos(i*math.tau/6)),round(pos[1]+r*.65*math.sin(i*math.tau/6))) for i in range(6)]
    pygame.draw.polygon(SCREEN,_lighter(fill),pts); pygame.draw.polygon(SCREEN,border,pts,2)
    for p in pts: pygame.draw.line(SCREEN,border,pos,p,1)
  elif deco==4:
    pygame.draw.circle(SCREEN,_lighter(fill),pos,max(3,r-4),2)
    pygame.draw.circle(SCREEN,border,pos,max(2,r//2),2)
    for i in range(8):
      a=i*math.tau/8; pygame.draw.circle(SCREEN,border,(round(pos[0]+r*.72*math.cos(a)),round(pos[1]+r*.72*math.sin(a))),max(1,r//12))


def draw_piece(owner, pos, r=18):
  st = current_style()
  if owner == "W":
    fill, border = st["w"]
  elif owner == "B":
    fill, border = st["b"]
  else:
    return
  draw_disc(pos, fill, border, st["deco"], r)


def draw_turn_indicator(color_fill, color_border):
  x, y, radius = WIDTH - 45, 70, 16
  label = FONT.render("Torn:", True, TEXT_COLOR)
  SCREEN.blit(label, (x - radius - label.get_width() - 8, y - 10))
  pygame.draw.circle(SCREEN, color_fill, (x, y), radius)
  pygame.draw.circle(SCREEN, color_border, (x, y), radius, 2)


def draw_morris(app):
  g = app.game
  draw_background("morris")

  title = TITLE_FONT.render("Tres en ratlla", True, TEXT_COLOR)
  if title.get_width()>260: title=pygame.transform.smoothscale(title,(260,title.get_height()))
  SCREEN.blit(title, (WIDTH // 2 - title.get_width() // 2, 15))
  draw_hud(app)

  if app.mode == "local":
    role = "Mode local"
  elif app.mode == "bot":
    me = "BLANQUES" if app.me == "W" else "NEGRES"
    role = f"Tu: {me}  -  Bot {LEVEL_INFO[app.difficulty][0].capitalize()}"
  else:
    role = f"Jugues amb: {'BLANQUES' if app.me == 'W' else 'NEGRES'}"
  SCREEN.blit(FONT.render(role, True, SOFT_TEXT), (20, 60))

  st = current_style()
  draw_turn_indicator(*(st["w"] if g.turn == "W" else st["b"]))

  counts = FONT.render(
      f"Per col·locar:  Blanques {g.unplaced['W']}   Negres {g.unplaced['B']}",
      True, SOFT_TEXT)
  SCREEN.blit(counts, (WIDTH // 2 - counts.get_width() // 2, 92))

  rr=pygame.Rect(OFFSET_X+32,OFFSET_Y+32,BOARD_SIZE-64,BOARD_SIZE-64)
  premium_board_frame(rr, SAVE["equipped"]["boards"], (204,162,113) if SAVE["equipped"]["boards"]=="classic" else BG_COLOR)
  for layer in range(3):
    margin = 50 + layer * 70
    size = BOARD_SIZE - 2 * margin
    pygame.draw.rect(
        SCREEN, LINE_COLOR,
        (OFFSET_X + margin, OFFSET_Y + margin, size, size), 4)

  mid_lines = [
      ((0, 1, 0), (2, 1, 0)), ((0, 1, 2), (2, 1, 2)),
      ((0, 0, 1), (2, 0, 1)), ((0, 2, 1), (2, 2, 1)),
  ]
  if g.rules.diag:
    mid_lines += [((0, r, c), (2, r, c)) for r, c in CORNERS]
  for p1, p2 in mid_lines:
    pygame.draw.line(
        SCREEN, LINE_COLOR, POINT_POSITIONS[p1], POINT_POSITIONS[p2], 4)

  if g.winning_line and len(g.winning_line) == 3:
    p1 = POINT_POSITIONS.get(g.winning_line[0])
    p3 = POINT_POSITIONS.get(g.winning_line[2])
    if p1 and p3:
      pygame.draw.line(SCREEN, WIN_LINE_COLOR, p1, p3, 10)

  # últim moviment (sota les fitxes)
  if g.last_move:
    src, dst = g.last_move
    if src:
      pygame.draw.line(
          SCREEN, LAST_COLOR, POINT_POSITIONS[src], POINT_POSITIONS[dst], 3)
      pygame.draw.circle(SCREEN, LAST_COLOR, POINT_POSITIONS[src], 12, 3)

  # punts on es pot moure la fitxa seleccionada
  hints = []
  if g.selected_point is not None and not g.winner and not g.draw:
    hints = [p for p in POINTS_CONFIG
             if can_move_to(g.selected_point, p, g.board, g.rules)]

  anim = app.anim if (app.anim and app.anim.active()) else None

  for point, pos in POINT_POSITIONS.items():
    owner = g.board.get(point)
    pygame.draw.circle(SCREEN, LINE_COLOR, pos, 6)

    if point in hints:
      pygame.draw.circle(SCREEN, HINT_COLOR, pos, 11)
      pygame.draw.circle(SCREEN, WHITE_PIECE, pos, 11, 2)

    if point == g.selected_point:
      pygame.draw.circle(SCREEN, HIGHLIGHT_COLOR, pos, 22, 4)

    if anim and point == anim.dst_point:
      continue                      # aquesta fitxa s'està animant
    draw_piece(owner, pos)

  if anim:
    t = anim.t()
    if anim.src is None:
      e = 1 - (1 - t) ** 2
      draw_piece(anim.owner, anim.dst, max(3, int(18 * e)))
    else:
      e = 1 - (1 - t) ** 3
      x = anim.src[0] + (anim.dst[0] - anim.src[0]) * e
      y = anim.src[1] + (anim.dst[1] - anim.src[1]) * e
      draw_piece(anim.owner, (x, y))

  if g.last_move and not anim:
    pygame.draw.circle(SCREEN, LAST_COLOR, POINT_POSITIONS[g.last_move[1]], 24, 3)

  # pista
  if app.hint and not g.winner and not g.draw:
    s, d = app.hint
    if s is not None:
      pygame.draw.circle(SCREEN, TIP_COLOR, POINT_POSITIONS[POINTS_CONFIG[s]], 25, 4)
      pygame.draw.line(
          SCREEN, TIP_COLOR, POINT_POSITIONS[POINTS_CONFIG[s]],
          POINT_POSITIONS[POINTS_CONFIG[d]], 3)
    pygame.draw.circle(SCREEN, TIP_COLOR, POINT_POSITIONS[POINTS_CONFIG[d]], 25, 4)

  draw_footer(app)


# ---------------------------------------------------------------
# DIBUIX: 4 EN RATLLA
# ---------------------------------------------------------------

C4_CELL = 80
C4_X0 = 70
C4_Y0 = 150
_C4_SURF = []


def apply_theme():
  """Aplica el tauler escollit a la botiga (colors de fons, línies i 4 en ratlla)."""
  global BG_COLOR, LINE_COLOR, BOARD_BLUE, BOARD_DARK, LAST_COLOR
  t = BOARD_THEMES[SAVE["equipped"]["boards"]]
  LAST_COLOR = MARK_STYLES[SAVE["equipped"]["marks"]]["color"]
  BG_COLOR, LINE_COLOR = t["bg"], t["line"]
  BOARD_BLUE, BOARD_DARK = t["c4"], t["c4dark"]
  _C4_SURF.clear()                 # el tauler del 4 en ratlla es torna a dibuixar


def c4_board_surface():
  if not _C4_SURF:
    w, h = C4_COLS * C4_CELL, C4_ROWS * C4_CELL
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    s.blit(material_surface(SAVE["equipped"]["boards"],_mix(BOARD_BLUE,(18,35,40),.30),(w,h)),(0,0))
    pygame.draw.rect(s,(184,149,96),(0,0,w,h),2)
    for c in range(C4_COLS):
      for r in range(C4_ROWS):
        center = (c * C4_CELL + 40, r * C4_CELL + 40)
        pygame.draw.circle(s, (184,149,96), center, 35)
        pygame.draw.circle(s, BOARD_DARK, center, 34)
        pygame.draw.circle(s, (0, 0, 0, 0), center, 32)
    _C4_SURF.append(s)
  return _C4_SURF[0]


def c4_cell_center(c, r):
  return (C4_X0 + c * C4_CELL + 40, C4_Y0 + (C4_ROWS - 1 - r) * C4_CELL + 40)


def c4_col_at(x):
  c = (x - C4_X0) // C4_CELL
  return c if 0 <= c < C4_COLS else None


def draw_c4_piece(owner, pos, r=32):
  st = current_style()
  fill, border = st["c%d" % owner]
  pos = (int(pos[0]), int(pos[1]))
  pygame.draw.circle(SCREEN, fill, pos, r)
  pygame.draw.circle(SCREEN, border, pos, r, 3)
  pygame.draw.circle(SCREEN, border, pos, r - 10, 2)
  if st["deco"] == 2:
    pygame.draw.circle(SCREEN, _lighter(fill), pos, max(2, r // 4))
  elif st["deco"] in (3,4): draw_disc(pos,fill,border,st["deco"],r)


def draw_c4(app):
  g = app.game
  draw_background("c4")

  title = TITLE_FONT.render("4 en ratlla", True, TEXT_COLOR)
  if title.get_width()>260: title=pygame.transform.smoothscale(title,(260,title.get_height()))
  SCREEN.blit(title, (WIDTH // 2 - title.get_width() // 2, 15))
  draw_hud(app)

  if app.mode == "local":
    role = "Mode local"
  else:
    me = ("BRONZE" if app.me == 1 else "PETROLI") if SAVE["equipped"]["pieces"] == "classic" else ("FITXES 1" if app.me == 1 else "FITXES 2")
    role = f"Tu: {me}  -  Bot {LEVEL_INFO[app.difficulty][0].capitalize()}"
  SCREEN.blit(FONT.render(role, True, SOFT_TEXT), (20, 60))
  draw_turn_indicator(*c4_premium_colors(g.turn))

  anim = app.anim if (app.anim and app.anim.active()) else None
  c4_premium_frame()

  # fitxes (a sota del tauler, es veuen pels forats)
  for c in range(C4_COLS):
    for r in range(C4_ROWS):
      v = g.grid[c][r]
      if v and not (anim and anim.col == c and anim.row == r):
        draw_c4_piece(v, c4_cell_center(c, r))
  if anim:
    x, y1 = c4_cell_center(anim.col, anim.row)
    y0 = C4_Y0 - 50
    t = anim.t()
    draw_c4_piece(anim.owner, (x, y0 + (y1 - y0) * t * t))

  SCREEN.blit(c4_board_surface(), (C4_X0, C4_Y0))

  # últim moviment
  if g.last_move and not anim:
    pygame.draw.circle(SCREEN, (255, 255, 255), c4_cell_center(*g.last_move), 22, 3)

  # línia guanyadora
  if g.win_cells:
    for c, r in g.win_cells:
      pygame.draw.circle(SCREEN, (255, 255, 255), c4_cell_center(c, r), 36, 5)

  # pista
  if app.hint is not None and not g.winner and not g.draw:
    c = app.hint
    if g.legal(c):
      r = g.grid[c].index(0)
      pygame.draw.circle(SCREEN, TIP_COLOR, c4_cell_center(c, r), 36, 5)
      x = C4_X0 + c * C4_CELL + 40
      pygame.draw.polygon(
          SCREEN, TIP_COLOR, [(x - 12, C4_Y0 - 22), (x + 12, C4_Y0 - 22), (x, C4_Y0 - 6)])

  # fitxa de previsualització sobre la columna del ratolí
  can_play = (
      not g.winner and not g.draw and not app.result and anim is None
      and (app.mode == "local" or g.turn == app.me)
  )
  if can_play:
    col = c4_col_at(mouse_pos()[0])
    if col is not None and g.legal(col):
      draw_c4_piece(g.turn, (C4_X0 + col * C4_CELL + 40, 112), 28)

  for c in range(C4_COLS):
    n = SMALL.render(str(c + 1), True, SOFT_TEXT)
    SCREEN.blit(n, (C4_X0 + c * C4_CELL + 40 - n.get_width() // 2,
                    C4_Y0 + C4_ROWS * C4_CELL + 10))

  draw_footer(app)


# ---------------------------------------------------------------
# PECES D'ESCACS DIBUIXADES (siluetes, sense lletres) I AJUDES DE DIBUIX
# ---------------------------------------------------------------

_ALPHA_CACHE = {}


def fill_alpha(x, y, w, h, color, alpha):
  """Omple un rectangle amb un color translúcid."""
  key = (w, h, tuple(color), alpha)
  surf = _ALPHA_CACHE.get(key)
  if surf is None:
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    surf.fill((color[0], color[1], color[2], alpha))
    _ALPHA_CACHE[key] = surf
  SCREEN.blit(surf, (x, y))


def draw_shadow(cx, cy, rx, ry):
  """Ombra el·líptica suau sota d'una peça."""
  key = ("shadow", rx, ry)
  surf = _ALPHA_CACHE.get(key)
  if surf is None:
    surf = pygame.Surface((rx * 2, ry * 2), pygame.SRCALPHA)
    pygame.draw.ellipse(surf, (0, 0, 0, 70), (0, 0, rx * 2, ry * 2))
    _ALPHA_CACHE[key] = surf
  SCREEN.blit(surf, (cx - rx, cy - ry))


_SIL_BASE = [(-0.55, 0.42), (0.55, 0.42), (0.55, 0.7), (-0.55, 0.7)]

# Cada peça: parts = polígons ("p") i cercles ("c") a coordenades unitàries
# (x, y de -1 a 1, y cap avall); det = detalls dibuixats amb el color de la vora.
CH_SIL = {
    1: dict(parts=[("p", _SIL_BASE),
                   ("p", [(-0.14, -0.18), (0.14, -0.18), (0.34, 0.42), (-0.34, 0.42)]),
                   ("p", [(-0.27, -0.2), (0.27, -0.2), (0.27, -0.08), (-0.27, -0.08)]),
                   ("c", (0, -0.5, 0.27))], det=[]),
    2: dict(parts=[("p", _SIL_BASE),
                   ("p", [(-0.45, 0.42), (-0.4, 0.05), (-0.12, -0.3), (-0.32, -0.46),
                          (-0.28, -0.62), (-0.02, -0.8), (0.12, -0.62), (0.4, -0.3),
                          (0.5, 0.1), (0.4, 0.42)])],
            det=[("c", (0.0, -0.48, 0.06)), ("l", (-0.3, -0.5, -0.12, -0.42))]),
    3: dict(parts=[("p", _SIL_BASE),
                   ("p", [(-0.2, 0.0), (0.2, 0.0), (0.38, 0.42), (-0.38, 0.42)]),
                   ("p", [(0, -0.75), (0.3, -0.3), (0.2, 0.05), (-0.2, 0.05), (-0.3, -0.3)]),
                   ("c", (0, -0.82, 0.1))],
            det=[("l", (-0.06, -0.42, 0.14, -0.18))]),
    4: dict(parts=[("p", _SIL_BASE),
                   ("p", [(-0.3, -0.45), (0.3, -0.45), (0.38, 0.42), (-0.38, 0.42)]),
                   ("p", [(-0.5, -0.8), (-0.5, -0.5), (0.5, -0.5), (0.5, -0.8),
                          (0.28, -0.8), (0.28, -0.65), (0.1, -0.65), (0.1, -0.8),
                          (-0.1, -0.8), (-0.1, -0.65), (-0.28, -0.65), (-0.28, -0.8)])],
            det=[]),
    5: dict(parts=[("p", _SIL_BASE),
                   ("p", [(-0.28, 0.0), (0.28, 0.0), (0.44, 0.42), (-0.44, 0.42)]),
                   ("p", [(-0.5, -0.62), (-0.28, -0.12), (-0.14, -0.66), (0, -0.14),
                          (0.14, -0.66), (0.28, -0.12), (0.5, -0.62), (0.4, 0.04), (-0.4, 0.04)]),
                   ("c", (-0.5, -0.66, 0.08)), ("c", (-0.14, -0.74, 0.08)),
                   ("c", (0.14, -0.74, 0.08)), ("c", (0.5, -0.66, 0.08))], det=[]),
    6: dict(parts=[("p", _SIL_BASE),
                   ("p", [(-0.3, -0.1), (0.3, -0.1), (0.46, 0.42), (-0.46, 0.42)]),
                   ("p", [(-0.34, -0.52), (0.34, -0.52), (0.4, -0.1), (-0.4, -0.1)]),
                   ("p", [(-0.07, -0.92), (0.07, -0.92), (0.07, -0.52), (-0.07, -0.52)]),
                   ("p", [(-0.2, -0.8), (0.2, -0.8), (0.2, -0.66), (-0.2, -0.66)])], det=[]),
}


def draw_chess_piece(kind, cx, cy, size, fill, border):
  """Dibuixa una peça d'escacs (1 peó ... 6 rei) com una figura, sense lletres."""
  spec = CH_SIL[kind]
  bw = 2 if size >= 16 else 1
  for typ, data in spec["parts"]:
    if typ == "p":
      pts = [(cx + x * size, cy + y * size) for x, y in data]
      pygame.draw.polygon(SCREEN, fill, pts)
      pygame.draw.polygon(SCREEN, border, pts, bw)
    else:
      x, y, r = data
      pos = (int(cx + x * size), int(cy + y * size))
      rad = max(2, int(r * size))
      pygame.draw.circle(SCREEN, fill, pos, rad)
      pygame.draw.circle(SCREEN, border, pos, rad, bw)
  for typ, data in spec["det"]:
    if typ == "c":
      x, y, r = data
      pygame.draw.circle(SCREEN, border, (int(cx + x * size), int(cy + y * size)),
                         max(1, int(r * size)))
    else:
      x1, y1, x2, y2 = data
      pygame.draw.line(SCREEN, border, (cx + x1 * size, cy + y1 * size),
                       (cx + x2 * size, cy + y2 * size), bw)


# ---------------------------------------------------------------
# DIBUIX: ESCACS
# ---------------------------------------------------------------

CH_SQ = 64
CH_X0 = 94
CH_Y0 = 100


def _mix(a, b, t):
  return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def chess_pos(sq, flip):
  """Cantonada superior esquerra de la casella (el tauler es gira si portes negres)."""
  r, c = sq >> 3, sq & 7
  if flip:
    r, c = 7 - r, 7 - c
  return CH_X0 + c * CH_SQ, CH_Y0 + r * CH_SQ


def chess_sq_at(pos, flip):
  c = (pos[0] - CH_X0) // CH_SQ
  r = (pos[1] - CH_Y0) // CH_SQ
  if not (0 <= c < 8 and 0 <= r < 8):
    return None
  if flip:
    r, c = 7 - r, 7 - c
  return r * 8 + c


def draw_chess(app):
  g = app.game
  flip = app.chess_flip()
  st = current_style()
  draw_background("chess")

  title = TITLE_FONT.render("Escacs", True, TEXT_COLOR)
  if title.get_width()>260: title=pygame.transform.smoothscale(title,(260,title.get_height()))
  SCREEN.blit(title, (WIDTH // 2 - title.get_width() // 2, 15))
  draw_hud(app)

  if app.mode == "local":
    role = "Mode local"
  else:
    me = "BLANQUES" if app.me == "W" else "NEGRES"
    role = f"Tu: {me}  -  Bot {LEVEL_INFO[app.difficulty][0].capitalize()}"
  SCREEN.blit(FONT.render(role, True, SOFT_TEXT), (20, 60))
  draw_turn_indicator(*(st["w"] if g.turn == "W" else st["b"]))

  # marc amb ombra, i caselles
  size = 8 * CH_SQ
  pygame.draw.rect(SCREEN, _mix(BG_COLOR, (0, 0, 0), 0.2),
                   (CH_X0 - 5, CH_Y0 - 3, size + 16, size + 16), border_radius=12)
  pygame.draw.rect(SCREEN, LINE_COLOR,
                   (CH_X0 - 8, CH_Y0 - 8, size + 16, size + 16), border_radius=12)
  pygame.draw.rect(SCREEN, _mix(LINE_COLOR, (255, 255, 255), 0.3),
                   (CH_X0 - 3, CH_Y0 - 3, size + 6, size + 6), 2)
  light = _mix(BG_COLOR, (255, 255, 255), 0.5)
  dark = _mix(BG_COLOR, LINE_COLOR, 0.5)
  for sq in range(64):
    x, y = chess_pos(sq, flip)
    col=light if ((sq >> 3) + (sq & 7)) % 2 == 0 else dark
    SCREEN.blit(premium_chess_tile(SAVE['equipped']['boards'],col,(CH_SQ,CH_SQ), ((sq >> 3) + (sq & 7)) % 2 == 0),(x,y))

  files = "abcdefgh"
  for i in range(8):
    f = SMALL.render(files[7 - i if flip else i], True, SOFT_TEXT)
    SCREEN.blit(f, (CH_X0 + i * CH_SQ + CH_SQ // 2 - f.get_width() // 2,
                    CH_Y0 + size + 10))
    n = SMALL.render(str(i + 1 if flip else 8 - i), True, SOFT_TEXT)
    SCREEN.blit(n, (CH_X0 - 24, CH_Y0 + i * CH_SQ + CH_SQ // 2 - n.get_height() // 2))

  # ressaltats translúcids: última jugada, escac i casella triada
  if g.last_move:
    for sq in g.last_move:
      x, y = chess_pos(sq, flip)
      if MARK_STYLES[SAVE['equipped']['marks']].get('symbol')=='rune':
        pygame.draw.rect(SCREEN,LAST_COLOR,(x+2,y+2,CH_SQ-4,CH_SQ-4),3)
        pygame.draw.polygon(SCREEN,LAST_COLOR,[(x+8,y+3),(x+13,y+8),(x+8,y+13),(x+3,y+8)],1)
      else: fill_alpha(x, y, CH_SQ, CH_SQ, LAST_COLOR, 125)
  if not g.draw and g.in_check():
    x, y = chess_pos(g.kpos[0 if g.side == 1 else 1], flip)
    fill_alpha(x, y, CH_SQ, CH_SQ, COLOR_LOSE, 150)
  if g.selected is not None:
    x, y = chess_pos(g.selected, flip)
    fill_alpha(x, y, CH_SQ, CH_SQ, HIGHLIGHT_COLOR, 140)
  targets = {m[1] for m in g.sel_moves}
  for t in targets:
    if g.board[t] == 0 and not (g.ep == t and abs(g.board[g.selected]) == 1):
      x, y = chess_pos(t, flip)
      pygame.draw.circle(
          SCREEN, HINT_COLOR, (x + CH_SQ // 2, y + CH_SQ // 2), 10)

  for sq, p in enumerate(g.board):
    if not p:
      continue
    x, y = chess_pos(sq, flip)
    cx = x + CH_SQ // 2
    fill, border = st["w"] if p > 0 else st["b"]
    draw_shadow(cx, y + CH_SQ - 12, 22, 6)
    draw_chess_piece(abs(p), cx, y + CH_SQ // 2 + 3, 31, fill, border)

  for t in targets:                      # captures: anell a sobre de la peça
    if g.board[t] != 0 or (g.ep == t and abs(g.board[g.selected]) == 1):
      x, y = chess_pos(t, flip)
      pygame.draw.circle(
          SCREEN, HINT_COLOR, (x + CH_SQ // 2, y + CH_SQ // 2), 30, 4)

  # pista
  if app.hint is not None and not g.winner and not g.draw:
    for sq in app.hint[:2]:
      x, y = chess_pos(sq, flip)
      fill_alpha(x, y, CH_SQ, CH_SQ, TIP_COLOR, 140)
    x1, y1 = chess_pos(app.hint[0], flip)
    x2, y2 = chess_pos(app.hint[1], flip)
    pygame.draw.line(
        SCREEN, TIP_COLOR, (x1 + CH_SQ // 2, y1 + CH_SQ // 2),
        (x2 + CH_SQ // 2, y2 + CH_SQ // 2), 4)

  draw_footer(app)


# ---------------------------------------------------------------
# DIBUIX: GO
# ---------------------------------------------------------------

GO_CELL = 56
GO_X0 = (WIDTH - GO_CELL * (GO_N - 1)) // 2
GO_Y0 = 160


def go_xy(i):
  return GO_X0 + (i % GO_N) * GO_CELL, GO_Y0 + (i // GO_N) * GO_CELL


def go_point_at(pos):
  c = round((pos[0] - GO_X0) / GO_CELL)
  r = round((pos[1] - GO_Y0) / GO_CELL)
  if not (0 <= c < GO_N and 0 <= r < GO_N):
    return None
  x, y = go_xy(r * GO_N + c)
  if math.hypot(pos[0] - x, pos[1] - y) > 27:
    return None
  return r * GO_N + c


def draw_go(app):
  g = app.game
  st = current_style()
  draw_background("go")

  title = TITLE_FONT.render("Go 9x9", True, TEXT_COLOR)
  if title.get_width()>260: title=pygame.transform.smoothscale(title,(260,title.get_height()))
  SCREEN.blit(title, (WIDTH // 2 - title.get_width() // 2, 15))
  draw_hud(app)

  if app.mode == "local":
    role = "Mode local"
  else:
    me = "NEGRES" if app.me == "B" else "BLANQUES"
    role = f"Tu: {me}  -  Bot {LEVEL_INFO[app.difficulty][0].capitalize()}"
  SCREEN.blit(FONT.render(role, True, SOFT_TEXT), (20, 60))
  draw_turn_indicator(*(st["b"] if g.cur == 1 else st["w"]))

  caps = FONT.render(
      f"Captures:  Negres {g.caps[1]}   Blanques {g.caps[2]}", True, SOFT_TEXT)
  SCREEN.blit(caps, (WIDTH // 2 - caps.get_width() // 2, 92))

  size = GO_CELL * (GO_N - 1)
  panel = pygame.Rect(GO_X0 - 34, GO_Y0 - 34, size + 68, size + 68)
  premium_board_frame(panel,SAVE["equipped"]["boards"],_mix(BG_COLOR,(205,160,85),.35))
  pygame.draw.rect(SCREEN, LINE_COLOR, panel, 3, border_radius=10)
  for i in range(GO_N):
    pygame.draw.line(SCREEN, LINE_COLOR, (GO_X0, GO_Y0 + i * GO_CELL),
                     (GO_X0 + size, GO_Y0 + i * GO_CELL), 2)
    pygame.draw.line(SCREEN, LINE_COLOR, (GO_X0 + i * GO_CELL, GO_Y0),
                     (GO_X0 + i * GO_CELL, GO_Y0 + size), 2)
  for r, c in ((2, 2), (2, 6), (6, 2), (6, 6), (4, 4)):
    pygame.draw.circle(SCREEN, LINE_COLOR, go_xy(r * GO_N + c), 5)

  for i, v in enumerate(g.board):
    if v:
      fill, border = st["b"] if v == 1 else st["w"]
      x, y = go_xy(i)
      draw_shadow(x + 2, y + 4, 24, 20)
      draw_disc((x, y), fill, border, st["deco"], 24)
      pygame.draw.circle(SCREEN, _mix(fill, (255, 255, 255), 0.4), (x - 8, y - 8), 5)

  if isinstance(g.last_move, int):
    pygame.draw.circle(SCREEN, LAST_COLOR, go_xy(g.last_move), 9, 3)

  # pista (una casella, o passar)
  if app.hint is not None and not g.winner:
    if app.hint >= 0:
      pygame.draw.circle(SCREEN, TIP_COLOR, go_xy(app.hint), 28, 4)
    else:
      t = FONT.render("Pista: passa", True, TIP_COLOR)
      SCREEN.blit(t, (WIDTH // 2 - t.get_width() // 2, GO_Y0 + size + 40))

  # previsualització de la pedra sota el ratolí
  can_play = (not g.winner and not app.result
              and (app.mode == "local" or g.turn == app.me))
  if can_play:
    i = go_point_at(mouse_pos())
    if i is not None and g.board[i] == 0 and g.is_legal(i):
      fill, _border = st["b"] if g.cur == 1 else st["w"]
      pygame.draw.circle(SCREEN, fill, go_xy(i), 11)

  draw_footer(app)


# ---------------------------------------------------------------
# PANTALLA DE RESULTAT (victòria / derrota / taules)
# ---------------------------------------------------------------


def result_buttons():
  panel = pygame.Rect(WIDTH // 2 - 270, 215, 540, 330)
  again = pygame.Rect(panel.x + 30, panel.bottom - 70, 230, 48)
  menu = pygame.Rect(panel.right - 260, panel.bottom - 70, 230, 48)
  return panel, again, menu


def draw_result(app):
  res = app.result
  veil = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
  veil.fill((0, 0, 0, 120))
  SCREEN.blit(veil, (0, 0))
  if getattr(app, "fx", None):
    fx_draw(app.fx)

  panel, again, menu = result_buttons()
  premium_panel(panel, (27,46,50), (184,149,96))
  pygame.draw.rect(SCREEN, (184,149,96), panel, 2)

  t = RES_FONT.render(res["title"], True, (229,223,211))
  SCREEN.blit(t, (panel.centerx - t.get_width() // 2, panel.y + 28))

  for i, line in enumerate(res["lines"][:6]):
    s = FONT.render(line, True, (229,223,211))
    SCREEN.blit(s, (panel.centerx - s.get_width() // 2, panel.y + 90 + i * 28))

  for rect, label in ((again, "Torna a jugar (R)"), (menu, "Menú (M)")):
    premium_button(rect,label,True,rect == again)



# ---------------------------------------------------------------
# APLICACIÓ
# ---------------------------------------------------------------


# ---------------------------------------------------------------
# BOTIGA (pantalla)
# ---------------------------------------------------------------

CONFETTI_COLORS = ((235, 70, 70), (70, 170, 240), (250, 200, 50),
                   (90, 200, 110), (200, 100, 230))


FX_FALLING = ("confetti", "snow", "petals", "coins")


def fx_new(style, n=70, area=None):
  """Partícules per a la celebració. area = rectangle (per a la vista prèvia)."""
  x0, y0, w, h = ((0, 0, WIDTH, HEIGHT) if area is None
                  else (area.x, area.y, area.width, area.height))
  ps = []
  for _ in range(n):
    p = dict(x=x0 + random.random() * w, y=y0 + random.random() * h,
             ph=random.random() * 6.28, s=random.randint(6, 11),
             c=random.choice(CONFETTI_COLORS),
             vx=random.uniform(-40, 40), vy=random.uniform(110, 250))
    if style == "stars":
      p.update(s=random.randint(6, 15), vx=0, vy=random.uniform(-30, -6),
               c=(255, random.randint(200, 235), random.randint(60, 140)))
    elif style == "bubbles":
      p.update(s=random.randint(5, 16), vx=random.uniform(-15, 15),
               vy=-random.uniform(60, 140), c=(185, 228, 255))
    elif style == "snow":
      p.update(s=random.randint(3, 7), vx=random.uniform(-25, 25),
               vy=random.uniform(50, 110), c=(240, 248, 255))
    elif style == "petals":
      p.update(s=random.randint(6, 10), vx=random.uniform(-30, 30),
               vy=random.uniform(50, 100),
               c=random.choice(((255, 170, 200), (255, 200, 220), (250, 140, 180))))
    elif style == "coins":
      p.update(s=random.randint(7, 11), vx=random.uniform(-20, 20),
               vy=random.uniform(140, 260), c=(250, 200, 50))
    elif style == "sparks":
      p.update(s=random.randint(2, 5), vx=random.uniform(-30, 30),
               vy=-random.uniform(120, 260),
               c=random.choice(((255, 160, 40), (255, 210, 70), (255, 110, 30))))
    if area is None:                       # a pantalla completa, entren de fora
      if style in FX_FALLING:
        p["y"] = y0 - random.random() * 500
      elif style in ("bubbles", "sparks"):
        p["y"] = y0 + h + random.random() * 300
    ps.append(p)
  return dict(style=style, ps=ps, last=time.time(), box=(x0, y0, w, h))


def fx_draw(fx, animate=True):
  now = time.time()
  dt = min(0.1, now - fx["last"]) if animate else 0
  fx["last"] = now
  x0, y0, w, h = fx["box"]
  style = fx["style"]
  for p in fx["ps"]:
    p["x"] += p["vx"] * dt
    p["y"] += p["vy"] * dt
    if style in ("snow", "petals"):
      p["x"] += math.sin(now * 2 + p["ph"]) * 20 * dt          # balanceig
    if animate:
      if style in FX_FALLING and p["y"] > y0 + h + 20:
        p["y"] = y0 - 20
      elif style not in FX_FALLING and p["y"] < y0 - 20:
        p["y"] = y0 + h + 20
    x, y = int(p["x"]), int(p["y"])
    if style == "confetti":
      pygame.draw.rect(SCREEN, p["c"], (x, y, p["s"], max(3, p["s"] * 2 // 3)))
    elif style == "stars":
      k = 0.6 + 0.4 * abs(math.sin(now * 3 + p["ph"]))
      r = p["s"] * k
      ri = r * 0.35
      pygame.draw.polygon(SCREEN, p["c"], [
          (x, y - r), (x + ri, y - ri), (x + r, y), (x + ri, y + ri),
          (x, y + r), (x - ri, y + ri), (x - r, y), (x - ri, y - ri)])
    elif style == "snow":
      pygame.draw.circle(SCREEN, p["c"], (x, y), p["s"])
    elif style == "petals":
      pygame.draw.ellipse(SCREEN, p["c"], (x, y, int(p["s"] * 1.5), p["s"]))
    elif style == "coins":
      pygame.draw.circle(SCREEN, p["c"], (x, y), p["s"])
      pygame.draw.circle(SCREEN, (190, 130, 10), (x, y), p["s"], 2)
      pygame.draw.circle(SCREEN, (190, 130, 10), (x, y), max(1, p["s"] // 2), 1)
    elif style == "sparks":
      pygame.draw.rect(SCREEN, p["c"], (x, y, p["s"], p["s"] * 2))
    else:
      pygame.draw.circle(SCREEN, p["c"], (x, y), p["s"], 2)


_FX_PREVIEW = {}


def fx_preview(style, area):
  """Vista prèvia estàtica d'una celebració dins d'un rectangle."""
  key = (style, area.x, area.y, area.width, area.height)
  if key not in _FX_PREVIEW:
    _FX_PREVIEW[key] = fx_new(style, 28, area)
  prev = SCREEN.get_clip()
  SCREEN.set_clip(area)
  fx_draw(_FX_PREVIEW[key], animate=False)
  SCREEN.set_clip(prev)


def draw_shop_scene(area, board_key, style_key, mark_key):
  """Mini tauler d'escacs amb marc, peces dibuixades i la marca de l'última jugada."""
  bt = BOARD_THEMES[board_key]
  st = PIECE_STYLES[style_key]
  mk = MARK_STYLES[mark_key]["color"]
  cols, rows = 8, 4
  pad = max(3, area.height // 22)
  sq = min((area.width - 2 * pad) // cols, (area.height - 2 * pad) // rows)
  bw, bh = sq * cols, sq * rows
  ox = area.x + (area.width - bw) // 2
  oy = area.y + (area.height - bh) // 2
  frame = (ox - pad, oy - pad, bw + 2 * pad, bh + 2 * pad)
  pygame.draw.rect(SCREEN, _mix(bt["bg"], (0, 0, 0), 0.28),
                   (frame[0] + 2, frame[1] + 3, frame[2], frame[3]), border_radius=pad + 3)
  pygame.draw.rect(SCREEN, bt["line"], frame, border_radius=pad + 3)
  light = _mix(bt["bg"], (255, 255, 255), 0.5)
  dark = _mix(bt["bg"], bt["line"], 0.5)
  for r in range(rows):
    for c in range(cols):
      pygame.draw.rect(SCREEN, light if (r + c) % 2 == 0 else dark,
                       (ox + c * sq, oy + r * sq, sq, sq))
  for c, r in ((2, 2), (2, 1)):                       # última jugada
    fill_alpha(ox + c * sq, oy + r * sq, sq, sq, mk, 125)
  pieces = [(2, 1, "w", 1), (5, 1, "b", 2), (4, 3, "w", 6), (1, 0, "b", 4),
            (6, 2, "w", 5), (3, 2, "w", 3), (4, 0, "b", 6), (1, 3, "w", 4),
            (6, 0, "b", 1)]
  if sq < 24:
    pieces = pieces[:6]
  for c, r, side, kind in sorted(pieces, key=lambda p: p[1]):
    fill, border = st[side]
    cx, cy = ox + c * sq + sq // 2, oy + r * sq + sq // 2
    if sq >= 24:
      draw_shadow(cx, cy + int(sq * 0.3), int(sq * 0.34), max(2, int(sq * 0.09)))
    draw_chess_piece(kind, cx, cy + int(sq * 0.03), sq * 0.46, fill, border)


def draw_c4_mini(area, board_key, style_key):
  bt = BOARD_THEMES[board_key]
  st = PIECE_STYLES[style_key]
  cols, rows = 7, 5
  cell = min(area.width // cols, area.height // rows)
  w, h = cell * cols, cell * rows
  x0, y0 = area.x + (area.width - w) // 2, area.y + (area.height - h) // 2
  pygame.draw.rect(SCREEN, bt["c4"], (x0, y0, w, h), border_radius=8)
  discs = {(3, 4): 1, (3, 3): 2, (2, 4): 2, (4, 4): 1, (2, 3): 1}
  for r in range(rows):
    for c in range(cols):
      pos = (x0 + c * cell + cell // 2, y0 + r * cell + cell // 2)
      v = discs.get((c, r))
      if v:
        fill, border = st["c%d" % v]
        pygame.draw.circle(SCREEN, fill, pos, cell // 2 - 3)
        pygame.draw.circle(SCREEN, border, pos, cell // 2 - 3, 2)
      else:
        pygame.draw.circle(SCREEN, bt["c4dark"], pos, cell // 2 - 3)


def pack_keys(pack):
  """(tauler, fitxes, marca) que mostra un pack (el que no inclou, l'actual)."""
  d = dict(pack["items"])
  eq = SAVE["equipped"]
  return (d.get("boards", eq["boards"]), d.get("pieces", eq["pieces"]),
          d.get("marks", eq["marks"]))


def draw_item_visual(tab, key, area, big=False):
  """Vista prèvia d'un element de la botiga dins de 'area'."""
  item = shop_table(tab)[key]
  eq = SAVE["equipped"]
  if tab == "backgrounds":
    SCREEN.blit(background_surface(SHOP_BG_TARGET, key, area.size), area.topleft)
  elif tab == "boards":
    draw_shop_scene(area, key, eq["pieces"], eq["marks"])
  elif tab == "pieces":
    draw_shop_scene(area, eq["boards"], key, eq["marks"])
  elif tab == "marks":
    draw_shop_scene(area, eq["boards"], eq["pieces"], key)
  elif tab == "packs":
    draw_shop_scene(area, *pack_keys(item))
  elif tab == "fx":
    pygame.draw.rect(SCREEN, (40, 36, 52), area, border_radius=8)
    if key == "none":
      t = FONT.render("Sense efectes", True, (200, 190, 210))
      SCREEN.blit(t, (area.centerx - t.get_width() // 2,
                      area.centery - t.get_height() // 2))
    else:
      fx_preview(key, area)
  else:                                         # extres
    pygame.draw.rect(SCREEN, (250, 240, 215), area, border_radius=8)
    t = (BIG_FONT if big else TITLE_FONT).render(item["big"], True, TEXT_COLOR)
    SCREEN.blit(t, (area.centerx - t.get_width() // 2, area.centery - t.get_height()))
    s = FONT.render(item["small"], True, SOFT_TEXT)
    SCREEN.blit(s, (area.centerx - s.get_width() // 2, area.centery + 4))


def shop_tab_rects():
  return [(pygame.Rect(20 + i * 95, 100, 90, 40), key, label)
          for i, (key, label) in enumerate(SHOP_TABS)]


def shop_cards(tab, page=0):
  keys = list(shop_table(tab))[page * 6:(page + 1) * 6]
  cards = []
  for i, key in enumerate(keys):
    col, row = i % 3, i // 3
    cards.append((pygame.Rect(35 + col * 215, 160 + row * 200, 200, 190), key))
  return cards


def shop_pages(tab):
  return max(1, (len(shop_table(tab)) + 5) // 6)


def shop_page_rects():
  return pygame.Rect(235, 556, 60, 30), pygame.Rect(405, 556, 60, 30)


def shop_modal_rects():
  panel = pygame.Rect(60, 110, 580, 490)
  primary = pygame.Rect(panel.x + 30, panel.bottom - 70, 270, 52)
  close = pygame.Rect(panel.right - 230, panel.bottom - 70, 200, 52)
  return panel, primary, close


def draw_grad_panel(rect, top, bottom, border=(160,131,94), radius=18, shine=True):
  surf = pygame.Surface(rect.size, pygame.SRCALPHA)
  for y in range(rect.height):
    k = y / max(1, rect.height - 1)
    col = tuple(round(a + (b - a) * k) for a, b in zip(top, bottom))
    pygame.draw.line(surf, col, (0, y), (rect.width, y))
  mask = pygame.Surface(rect.size, pygame.SRCALPHA)
  pygame.draw.rect(mask, (255, 255, 255), (0, 0, rect.width, rect.height), border_radius=radius)
  surf.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
  if shine:
    pygame.draw.rect(surf, (255,255,255,44), (10, 8, rect.width - 20, max(12, rect.height // 6)), border_radius=radius)
  SCREEN.blit(surf, rect.topleft)
  pygame.draw.rect(SCREEN, border, rect, 2, border_radius=radius)


def draw_shop_card(rect, tab, key, hover):
  item = shop_table(tab)[key]
  price, orig = price_of(tab, key)
  rar_name, rar_col = rarity(base_price(tab, key))
  owned = is_owned(tab, key)
  equipped = (SAVE["backgrounds"][SHOP_BG_TARGET] == key if tab == "backgrounds" else tab in COSMETIC_TABS and SAVE["equipped"][tab] == key)
  if tab == "packs":
    locked = not owned and not pack_req(item)[0]
  else:
    locked = tab != "extras" and not owned and not req_check(item.get("req"))[0]

  shadow = rect.move(0, 5)
  pygame.draw.rect(SCREEN, (176, 187, 191), shadow, border_radius=18)
  top = (255, 248, 230) if hover else (252, 243, 219)
  bottom = (243, 227, 190) if hover else (238, 220, 183)
  draw_grad_panel(rect, top, bottom, HIGHLIGHT_COLOR if equipped else (160, 131, 94), 18)
  pygame.draw.rect(SCREEN, rar_col, (rect.x + 14, rect.y + 8, rect.width - 28, 5), border_radius=4)

  area = pygame.Rect(rect.x + 14, rect.y + 18, rect.width - 28, 84)
  pygame.draw.rect(SCREEN, (255, 251, 240), area, border_radius=12)
  pygame.draw.rect(SCREEN, (214, 195, 164), area, 1, border_radius=12)
  draw_item_visual(tab, key, area)
  if locked:
    draw_padlock(area.centerx, area.centery)

  if equipped:
    badge = pygame.Rect(rect.right - 88, rect.y + 14, 72, 22)
    pygame.draw.rect(SCREEN, COLOR_WIN, badge, border_radius=8)
    lab = SMALL.render("ACTIU", True, (255,255,255))
    SCREEN.blit(lab, lab.get_rect(center=badge.center))
  elif owned:
    badge = pygame.Rect(rect.right - 88, rect.y + 14, 72, 22)
    pygame.draw.rect(SCREEN, (56, 126, 196), badge, border_radius=8)
    lab = SMALL.render("TEU", True, (255,255,255))
    SCREEN.blit(lab, lab.get_rect(center=badge.center))
  elif locked:
    badge = pygame.Rect(rect.right - 96, rect.y + 14, 80, 22)
    pygame.draw.rect(SCREEN, COLOR_LOSE, badge, border_radius=8)
    lab = SMALL.render("BLOQUEJAT", True, (255,255,255))
    SCREEN.blit(lab, lab.get_rect(center=badge.center))

  if (tab, key) == deal_key() and orig:
    tag = pygame.Rect(area.x + 6, area.y + 6, 54, 22)
    pygame.draw.rect(SCREEN, COLOR_LOSE, tag, border_radius=7)
    s = SMALL.render("-30%", True, (255, 255, 255))
    SCREEN.blit(s, s.get_rect(center=tag.center))

  name = FONT.render(item["name"], True, TEXT_COLOR)
  SCREEN.blit(name, (rect.centerx - name.get_width() // 2, rect.y + 110))

  if equipped:
    txt, col = "Equipat", COLOR_WIN
  elif owned:
    txt, col = ("Clica per equipar", (0, 100, 200)) if tab != "packs" else ("Ja el tens", COLOR_WIN)
  elif locked:
    txt, col = "Bloquejat", COLOR_LOSE
  elif orig:
    txt, col = f"{price} (abans {orig})", COLOR_LOSE
  else:
    txt, col = f"{price} punts", (TEXT_COLOR if SAVE["points"] >= price else COLOR_LOSE)
  price_box = pygame.Rect(rect.x + 18, rect.y + 138, rect.width - 36, 24)
  pygame.draw.rect(SCREEN, (246, 238, 214), price_box, border_radius=10)
  s = SMALL.render(txt, True, col)
  SCREEN.blit(s, s.get_rect(center=price_box.center))

  r = SMALL.render(rar_name, True, rar_col)
  SCREEN.blit(r, (rect.centerx - r.get_width() // 2, rect.y + 168))

def draw_shop_detail(app):
  tab, key = app.shop_sel
  item = shop_table(tab)[key]
  panel, primary, close = shop_modal_rects()
  price, orig = price_of(tab, key)
  rar_name, rar_col = rarity(base_price(tab, key))
  mouse = mouse_pos()

  veil = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
  veil.fill((0, 0, 0, 150))
  SCREEN.blit(veil, (0, 0))
  premium_panel(panel, (27,46,50), (184,149,96))
  pygame.draw.rect(SCREEN, rar_col, panel, 6, border_radius=18)

  t = TITLE_FONT.render(item["name"], True, TEXT_COLOR)
  SCREEN.blit(t, (panel.x + 30, panel.y + 18))
  r = FONT.render(rar_name, True, rar_col)
  SCREEN.blit(r, (panel.right - 30 - r.get_width(), panel.y + 22))

  area = pygame.Rect(panel.x + 30, panel.y + 66, 520, 160)
  eq = SAVE["equipped"]
  if tab in ("boards", "pieces", "marks", "packs"):
    scene = pygame.Rect(area.x, area.y, 320, 160)
    if tab == "packs":
      bk, pk, _mk = pack_keys(item)
    else:
      bk = key if tab == "boards" else eq["boards"]
      pk = key if tab == "pieces" else eq["pieces"]
    draw_item_visual(tab, key, scene, big=True)
    draw_c4_mini(pygame.Rect(area.x + 340, area.y, 180, 160), bk, pk)
  else:
    draw_item_visual(tab, key, area, big=True)

  y = panel.y + 240
  for line in wrap_text(item["desc"], SMALL, 520)[:3]:
    SCREEN.blit(SMALL.render(line, True, TEXT_COLOR), (panel.x + 30, y))
    y += 21

  y = panel.y + 312
  pts = SAVE["points"]
  owned = is_owned(tab, key)
  if tab == "packs":
    names = ", ".join(shop_table(t2)[k2]["name"] for t2, k2 in item["items"])
    for line in wrap_text(f"Inclou: {names}", SMALL, 520)[:2]:
      SCREEN.blit(SMALL.render(line, True, SOFT_TEXT), (panel.x + 30, y))
      y += 21
    ok, why = pack_req(item)
    if not owned and not ok:
      for line in wrap_text(why, SMALL, 520)[:2]:
        SCREEN.blit(SMALL.render(line, True, COLOR_LOSE), (panel.x + 30, y))
        y += 21
  elif tab == "extras":
    stock = SAVE["items"][item["field"]]
    SCREEN.blit(SMALL.render(f"Ara en tens: {stock}", True, SOFT_TEXT), (panel.x + 30, y))
    y += 21
  elif not owned:
    ok, why = req_check(item.get("req"))
    if not ok:
      SCREEN.blit(SMALL.render(why, True, COLOR_LOSE), (panel.x + 30, y))
      y += 21
  if not owned or tab == "extras":
    ptxt = f"Preu: {price} punts" + (f"  (abans {orig}, oferta del dia)" if orig else "")
    SCREEN.blit(FONT.render(ptxt, True, TEXT_COLOR), (panel.x + 30, panel.y + 372))
    if pts < price:
      miss = SMALL.render(f"Et falten {price - pts} punts", True, COLOR_LOSE)
      SCREEN.blit(miss, (panel.right - 30 - miss.get_width(), panel.y + 376))
  if app.shop_msg and time.time() - app.shop_msg[2] < 2.5:
    m = FONT.render(app.shop_msg[0], True, app.shop_msg[1])
    SCREEN.blit(m, (panel.centerx - m.get_width() // 2, panel.y + 404))

  label, enabled = shop_primary(tab, key)
  for rect, text, en in ((primary, label, enabled), (close, "Tanca", True)):
    hover = en and rect.collidepoint(mouse)
    fill = ((255, 240, 205) if hover else (245, 226, 185)) if en else (222, 208, 182)
    pygame.draw.rect(SCREEN, fill, rect, border_radius=12)
    pygame.draw.rect(SCREEN, HIGHLIGHT_COLOR if hover else (LINE_COLOR if en else (170, 155, 130)),
                     rect, 4 if hover else 3, border_radius=12)
    s = FONT.render(text, True, TEXT_COLOR if en else (160, 148, 128))
    SCREEN.blit(s, (rect.centerx - s.get_width() // 2, rect.centery - s.get_height() // 2))


def draw_shop(app):
  draw_background("menu")
  mouse = mouse_pos()
  modal = app.shop_sel is not None

  main_panel = pygame.Rect(14, 16, WIDTH - 28, HEIGHT - 32)
  draw_grad_panel(main_panel, (244, 247, 244), (225, 234, 230), (182, 195, 190), 22)

  header = pygame.Rect(28, 24, WIDTH - 56, 64)
  draw_grad_panel(header, (251, 238, 214), (242, 225, 186), (167, 135, 95), 20)
  home_label("Botiga", (WIDTH // 2, 38), BIG_FONT, TEXT_COLOR)
  if app.shop_tab == "backgrounds":
    sub = SMALL.render("Fons, paisatges i estils per a cada joc", True, SOFT_TEXT)
  else:
    sub = SMALL.render("Aspectes, efectes i extres", True, SOFT_TEXT)
  SCREEN.blit(sub, sub.get_rect(center=(WIDTH // 2, 72)))

  pts_box = pygame.Rect(WIDTH - 214, 28, 170, 38)
  pygame.draw.rect(SCREEN, (252, 239, 206), pts_box, border_radius=19)
  pygame.draw.circle(SCREEN, (183,126,41), (pts_box.x + 20, pts_box.centery), 10)
  pygame.draw.circle(SCREEN, (253,223,123), (pts_box.x + 20, pts_box.centery), 6, 2)
  pts = FONT.render(f"{SAVE['points']} punts", True, TEXT_COLOR)
  SCREEN.blit(pts, (pts_box.centerx - pts.get_width() // 2 + 8, pts_box.centery - pts.get_height() // 2))

  # Barra de pestanyes
  tabs_bg = pygame.Rect(18, 94, WIDTH - 36, 52)
  draw_grad_panel(tabs_bg, (241, 231, 205), (236, 220, 187), (173, 147, 111), 18, shine=False)
  for rect, key, label in shop_tab_rects():
    sel = key == app.shop_tab
    hover = not modal and rect.collidepoint(mouse)
    pygame.draw.rect(SCREEN, (255, 246, 219) if (sel or hover) else (244, 229, 194),
                     rect, border_radius=12)
    pygame.draw.rect(SCREEN, HIGHLIGHT_COLOR if sel else LINE_COLOR, rect,
                     4 if sel else 2, border_radius=12)
    s = SMALL.render(label, True, TEXT_COLOR)
    SCREEN.blit(s, (rect.centerx - s.get_width() // 2, rect.centery - s.get_height() // 2))

  if app.shop_tab == "backgrounds":
    left, right = background_selector_rects()
    draw_button(left, "<", small=True)
    draw_button(right, ">", small=True)
    chip = pygame.Rect(266, 58, 168, 28)
    pygame.draw.rect(SCREEN, (245, 236, 209), chip, border_radius=14)
    pygame.draw.rect(SCREEN, (183,160,118), chip, 2, border_radius=14)
    home_label(BG_TARGETS[SHOP_BG_TARGET], chip.center, SMALL, TEXT_COLOR)
    home_label("Aplica a:", (190,72), SMALL, SOFT_TEXT)

  body = pygame.Rect(18, 150, WIDTH - 36, 420)
  draw_grad_panel(body, (249, 244, 231), (240, 230, 203), (188, 168, 135), 20, shine=False)
  for rect, key in shop_cards(app.shop_tab, app.shop_page):
    draw_shop_card(rect, app.shop_tab, key, not modal and rect.collidepoint(mouse))

  pages = shop_pages(app.shop_tab)
  if pages > 1:
    left, right = shop_page_rects()
    draw_button(left, "<", app.shop_page > 0 and not modal)
    draw_button(right, ">", app.shop_page < pages - 1 and not modal)
    pg = FONT.render(f"{app.shop_page + 1} / {pages}", True, SOFT_TEXT)
    SCREEN.blit(pg, (WIDTH // 2 - pg.get_width() // 2, 560))

  footer = pygame.Rect(18, 584, WIDTH - 36, 118)
  draw_grad_panel(footer, (240, 233, 214), (232, 223, 198), (175, 154, 121), 20, shine=False)
  dt, dk = deal_key()
  dname = shop_table(dt)[dk]["name"]
  deal = SMALL.render(f"Oferta del dia: {TAB_NAMES[dt]} {dname} amb un 30% de descompte", True, COLOR_LOSE)
  SCREEN.blit(deal, deal.get_rect(center=(WIDTH // 2, 602)))
  it = SAVE["items"]
  stock = SMALL.render(f"Tens: {it['hints']} pistes  ·  {it['undos']} desfer  ·  x2 en {it['double']} victòries", True, SOFT_TEXT)
  SCREEN.blit(stock, stock.get_rect(center=(WIDTH // 2, 626)))
  w = SMALL.render(f"Victòries contra el bot: {total_wins()}  ·  Categoria: {app.shop_tab}", True, SOFT_TEXT)
  SCREEN.blit(w, w.get_rect(center=(WIDTH // 2, 648)))
  h = SMALL.render("Clica un element per veure'n el detall", True, SOFT_TEXT)
  SCREEN.blit(h, h.get_rect(center=(WIDTH // 2, 674)))

  draw_button(back_button_rect(), "< Enrere")

  if modal:
    draw_shop_detail(app)

def point_at(mouse_pos):
  mx, my = mouse_pos
  for point, pos in POINT_POSITIONS.items():
    if math.hypot(mx - pos[0], my - pos[1]) <= 20:
      return point
  return None


class App:

  def __init__(self):
    self.running = True
    self.state = "main"        # main, modes, diff, side, settings, play
    self.kind = "morris"       # morris | c4
    self.mode = "local"        # local | bot | online
    self.difficulty = SAVE["difficulty"]
    self.rules = Rules.from_dict(SAVE["rules"])
    self.human_first = True
    self.game = None
    self.bot = None
    self.me = None
    self.bot_role = None
    self.bot_due = None
    self.hint = None
    self.assisted = False      # ha usat desfer o pista
    self.hinted = False        # ha usat alguna pista
    self.result = None
    self.over_time = None
    self.anim = None
    self.anim_key = None
    self.shop_tab = "backgrounds"   # backgrounds | boards | pieces | marks | fx
    self.shop_sel = None       # (pestanya, clau) de la finestra de detall oberta
    self.shop_page = 0         # pàgina de la pestanya (6 elements per pàgina)
    self.shop_msg = None       # (text, color, instant)
    self.slot = None
    self.page = 0
    self.save_mode = False
    self.demo = -1
    self.fx = None             # celebració de victòria en marxa
    apply_theme()

  # ---------- menús ----------
  def menu_def(self):
    s = self.state
    if s == "main":
      return ("Jocs", f"Punts totals: {SAVE['points']}", [
          ("morris", "TRES EN RATLLA", "Tres quadrats", True),
          ("c4", "4 EN RATLLA", "Fitxes que cauen", True),
          ("chess", "ESCACS", "Escac i mat", True),
          ("go", "GO 9x9", "Domina el territori", True),
          ("shogi", "SHOGI", "Escacs japonesos", True),
          ("dino", "DINO RUN", "Sense connexió", True),
          ("mines", "BUSCAMINES", "Rescat de robots", True),
          ("shop", "BOTIGA", "Personalitza", True),
          ("settings", "CONFIGURACIÓ", "Opcions del joc", True),
          ("saves", "PARTIDES", "Desa i continua", True),
          ("achievements", "ASSOLIMENTS", "Els teus reptes", True),
          ("stats", "ESTADÍSTIQUES", "El teu historial", True),
      ], "Tria un joc per començar")
    if s == "modes":
      if self.kind == "mines":
        return ("Buscamines", "Tria la teva missió", [(k,name.upper(),f"{n} × {n} · {m} mines · "+("5 gemmes · Radar" if k=="mine_treasure" else "Sense escut" if k=="mine_classic" else f"+{pts} punts"),True) for k,(name,n,m,pts) in MINE_LEVELS.items()]+[("guide","COM ES JUGA","Aprèn amb exemples",True)], "Tria una missió · M = enrere")
      if self.kind == "dino":
        return (GAME_TITLES[self.kind], "Tria què vols fer", [
            ("solo", "JUGAR", "Corre, salta i esquiva obstacles", True),
            ("guide", "COM ES JUGA", "Controls i demostració", True),
        ], "Clica una opció o prem 1 / 2   -   M = enrere")
      online_ok = False
      online_desc = "En desenvolupament"
      return (GAME_TITLES[self.kind], "Tria el mode de joc", [
          ("local", "JUGAR EN LOCAL", "Dos jugadors a la mateixa pantalla", True),
          ("bot", "CONTRA L'ORDINADOR", "Guanya punts per cada victòria", True),
          ("online", "JUGAR EN LÍNIA", online_desc, online_ok),
          ("guide", "COM ES JUGA", "Regles i demostració", True),
      ], "Clica una opció o prem 1 / 2 / 3   -   M = enrere")
    if s == "diff":
      opts = []
      for k in LEVELS:
        locked = is_locked(k)
        if locked:
          desc = f"Et falten {UNLOCK_POINTS - SAVE['points']} punts per desbloquejar"
        else:
          desc = f"{LEVEL_INFO[k][1]} (+{POINTS[k]} punts)"
        opts.append((k, LEVEL_INFO[k][0], desc, not locked, locked))
      return ("Dificultat", "Com de fort vols el bot?", opts,
              "Clica una opció o prem 1 / 2 / 3 / 4   -   M = enrere")
    if s == "side":
      a, b = SIDE_DESC[self.kind]
      if self.kind=="c4": a,b=("les fitxes de bronze","les fitxes de petroli") if SAVE["equipped"]["pieces"]=="classic" else ("les fitxes del jugador 1","les fitxes del jugador 2")
      return ("Qui comença?", "El primer jugador comença la partida", [
          ("first", "COMENCES TU", f"Tu portes {a}", True),
          ("second", "COMENÇA L'ORDINADOR", f"Tu portes {b}", True),
          ("random", "A L'ATZAR", "Es decideix a l’atzar", True),
      ], "Clica una opció o prem 1 / 2 / 3   -   M = enrere")
    r = self.rules
    return ("Configuració", "Regles de Tres en ratlla (es desen soles)", [
        ("pieces", f"FITXES: {r.pieces}", "Prem per canviar (5 / 7 / 9)", True),
        ("fly", f"MOVIMENT: {'LLIURE' if r.fly else 'ADJACENT'}",
         "Quan no queden fitxes per col·locar", True),
        ("diag", f"DIAGONALS: {'SÍ' if r.diag else 'NO'}",
         "Línies de tres per les cantonades", True),
        ("back", "TORNA", "", True),
    ], "Els canvis es desen automàticament")

  def process_menu(self, events):
    title, sub, opts, hint = self.menu_def()
    pick = main_menu_pick(opts, events, self) if self.state == "main" else menu_pick(opts, events)
    if pick is None and self.state in ("modes", "diff", "side", "settings"):
      for ev in events:
        if (ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1
            and back_button_rect().collidepoint(ev.pos)):
          pick = "back"
    if pick is None:
      return
    s = self.state
    if s == "main":
      if pick == 'continue_home':
        index = _premium_home.eligible_slot(SAVE, getattr(self,'home_selected','chess'))
        if index is not None: load_slot(self,index)
        return
      if pick == 'guide_home':
        self.kind = getattr(self,'home_selected','chess')
        self.state = 'guide'
        self.demo = -1
        self.guide_reveal = False
        return
      if pick in GAMES or pick in ("dino","mines"):
        self.kind = pick
        self.state = "modes"
      elif pick == "shop":
        self.state = "shop"
        self.shop_msg = None
        self.shop_sel = None
      elif pick == "settings":
        self.state = "settings"
      elif pick in ("saves", "achievements", "stats"):
        self.state = pick
        self.save_mode = False
        self.page = 0
        self.stats_tab = 0
        self.delete_pending = None
    elif s == "modes":
      if pick == "back":
        self.state = "main"
      elif pick == "guide":
        self.state = "guide"
        self.demo = -1
        self.guide_reveal = False
      else:
        self.mode = pick
        if self.kind == "mines":
          self.mine_level=pick; self.start_game()
        elif self.kind == "dino":
          self.start_game()
        elif pick == "bot":
          self.state = "diff"
        else:
          self.start_game()
    elif s == "diff":
      if pick == "back":
        self.state = "modes"
      elif is_locked(pick):
        return                    # nivell bloquejat: no es pot triar
      else:
        self.difficulty = pick
        SAVE["difficulty"] = pick
        write_save()
        self.state = "side"
    elif s == "side":
      if pick == "back":
        self.state = "diff"
      else:
        self.human_first = (
            random.random() < 0.5 if pick == "random" else pick == "first")
        self.start_game()
    elif s == "settings":
      if pick == "back":
        self.state = "main"
        return
      if pick in ("sound_v7", "volume_v7", "motion_v7"):
        prefs=SAVE['preferences_v7']
        if pick=='sound_v7': prefs['sound']=not prefs['sound']
        elif pick=='motion_v7': prefs['motion']=not prefs['motion']
        else: prefs['volume']=(prefs['volume']+20)%120 if prefs['volume']%20==0 else 60
        write_save(); return
      if pick == "pieces":
        self.rules.pieces = {5: 7, 7: 9, 9: 5}[self.rules.pieces]
      elif pick == "fly":
        self.rules.fly = not self.rules.fly
      elif pick == "diag":
        self.rules.diag = not self.rules.diag
      SAVE["rules"] = self.rules.to_dict()
      write_save()

  # ---------- escacs / go ----------
  def chess_flip(self):
    """Si portes negres contra el bot, el tauler es gira."""
    return self.kind == "chess" and self.mode == "bot" and self.me == "B"

  def board_click(self, target):
    g = self.game
    if target is None or self.result:
      return
    if self.mode == "bot" and g.turn != self.me:
      return
    role = g.turn if self.mode == "local" else self.me
    if g.handle_click(target, role):
      self.hint = None

  def can_pass(self):
    g = self.game
    if g.winner or self.result:
      return False
    return self.mode == "local" or g.turn == self.me

  def go_pass(self):
    if not self.can_pass():
      return
    g = self.game
    role = g.turn if self.mode == "local" else self.me
    if g.pass_move(role):
      self.hint = None

  # ---------- botiga ----------
  def process_shop(self, events):
    global SHOP_BG_TARGET
    for ev in events:
      if ev.type == pygame.QUIT:
        self.running = False
        return
      if ev.type == pygame.KEYDOWN and ev.key in (pygame.K_ESCAPE, pygame.K_m):
        if self.shop_sel:
          self.shop_sel = None
        else:
          self.state = "main"
        return
      if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
        if self.shop_sel:
          panel, primary, close = shop_modal_rects()
          tab, key = self.shop_sel
          if close.collidepoint(ev.pos) or not panel.collidepoint(ev.pos):
            self.shop_sel = None
          elif primary.collidepoint(ev.pos) and shop_primary(tab, key)[1]:
            self.shop_action(tab, key)
          return
        if shop_back_rect().collidepoint(ev.pos):
          self.state = "main"
          return
        if self.shop_tab == "backgrounds":
          left, right = background_selector_rects()
          if left.collidepoint(ev.pos) or right.collidepoint(ev.pos):
            targets = list(BG_TARGETS)
            SHOP_BG_TARGET = targets[(targets.index(SHOP_BG_TARGET) + (-1 if left.collidepoint(ev.pos) else 1)) % len(targets)]
            self.shop_msg = None
            return
        for rect, key, _label in shop_tab_rects():
          if rect.collidepoint(ev.pos):
            self.shop_tab = key
            self.shop_page = 0
            self.shop_msg = None
            return
        pages = shop_pages(self.shop_tab)
        if pages > 1:
          left, right = shop_page_rects()
          if left.collidepoint(ev.pos):
            self.shop_page = max(0, self.shop_page - 1)
            return
          if right.collidepoint(ev.pos):
            self.shop_page = min(pages - 1, self.shop_page + 1)
            return
        for rect, key in shop_cards(self.shop_tab, self.shop_page):
          if rect.collidepoint(ev.pos):
            self.shop_sel = (self.shop_tab, key)
            self.shop_msg = None
            return

  def shop_say(self, text, ok=True):
    self.shop_msg = (text, COLOR_WIN if ok else COLOR_LOSE, time.time())

  def shop_action(self, tab, key):
    """Compra (o equipa) l'element obert a la finestra de detall."""
    item = shop_table(tab)[key]
    price, _orig = price_of(tab, key)
    if tab == "backgrounds":
      if key not in SAVE["owned"][tab]:
        if SAVE["points"] < price:
          return self.shop_say(f"Et falten {price - SAVE['points']} punts", False)
        SAVE["points"] -= price
        SAVE["owned"][tab].append(key)
      SAVE["backgrounds"][SHOP_BG_TARGET] = key
      write_save()
      return self.shop_say("Fons equipat!")
    if tab == "extras":
      if SAVE["points"] < price:
        return self.shop_say(f"Et falten {price - SAVE['points']} punts", False)
      field = item["field"]
      if SAVE["items"][field] + item["amount"] > STOCK_MAX:
        return self.shop_say("Ja en tens molts", False)
      SAVE["points"] -= price
      SAVE["items"][field] += item["amount"]
      msg = f"Comprat: {item['name']}!"
    elif tab == "packs":
      if not pack_unowned(item):
        return self.shop_say("Ja tens tot el pack", False)
      ok, why = pack_req(item)
      if not ok:
        return self.shop_say(why, False)
      if SAVE["points"] < price:
        return self.shop_say(f"Et falten {price - SAVE['points']} punts", False)
      SAVE["points"] -= price
      for t, k in item["items"]:
        if k not in SAVE["owned"][t]:
          SAVE["owned"][t].append(k)
        SAVE["equipped"][t] = k            # el pack s'equipa sencer
      msg = f"Pack comprat i equipat: {item['name']}!"
    elif key in SAVE["owned"][tab]:
      SAVE["equipped"][tab] = key
      msg = "Equipat!"
    else:
      ok, why = req_check(item.get("req"))
      if not ok:
        return self.shop_say(why, False)
      if SAVE["points"] < price:
        return self.shop_say(f"Et falten {price - SAVE['points']} punts", False)
      SAVE["points"] -= price
      SAVE["owned"][tab].append(key)
      SAVE["equipped"][tab] = key
      msg = f"Comprat: {item['name']}!"
    apply_theme()
    write_save()
    self.shop_say(msg)

  # ---------- inici / final de partida ----------
  def start_game(self):
    if self.kind == "mines":
      self.game=MinesRun(getattr(self,"mine_level","mine_normal")); self.slot=None
      self.me=self.bot_role=self.bot=None; self.mode="solo"; self.reset_view()
      self.assisted=self.hinted=False; self.state="play"; return
    if self.kind == "dino":
      self.game = DinoRun()
      self.slot = None
      self.me = self.bot_role = self.bot = None
      self.mode = "solo"
      self.reset_view()
      self.assisted = False
      self.hinted = False
      self.state = "play"
      return
    firsts = (FIRST[self.kind], SECOND[self.kind])
    if self.kind == "morris":
      rules = Rules() if self.mode == "online" else self.rules
      self.game = Morris(rules, track=(self.mode != "online"))
    elif self.kind == "c4":
      self.game = Connect4()
    elif self.kind == "chess":
      self.game = Chess()
    elif self.kind == "go":
      self.game = Go()
    else:
      self.game = Shogi()
    self.slot = None

    # seguretat: sense 2000 punts no es pot jugar l'impossible
    if self.mode == "bot" and is_locked(self.difficulty):
      self.difficulty = "hard"

    self.me = self.bot_role = self.bot = None
    if self.mode == "bot":
      self.me = firsts[0] if self.human_first else firsts[1]
      self.bot_role = firsts[1] if self.human_first else firsts[0]
      params = BOT_PARAMS[self.kind][self.difficulty]
      self.bot = make_bot(self.kind, params)
    elif self.mode == "online":
      start_online_engine()
      self.me = detect_online_role()
    self.reset_view()
    self.assisted = False
    self.hinted = False
    self.state = "play"

  def reset_view(self):
    self.fx = None
    self.hint = None
    self.result = None
    self.over_time = None
    self.bot_due = None
    self.reset_anim()

  def reset_anim(self):
    self.anim = None
    if self.game:
      self.anim_key = (self.game.move_count, self.game.last_move)

  def restart(self):
    if self.kind in ("dino","mines") and self.slot is not None:
      SAVE["slots"][self.slot]=None; self.slot=None; write_save()
    if self.mode == "online":
      new_count = self.game.move_count + 1
      self.game = Morris(Rules(), track=False)
      self.game.move_count = new_count
      push_firebase_state(self.game.to_dict())
      self.reset_view()
      self.assisted = False
      self.hinted = False
    else:
      self.start_game()

  def leave(self):
    self.state = "main"
    self.reset_view()

  def finish(self):
    g, kind, mode = self.game, self.kind, self.mode
    if kind == "mines":
      if g.rewarded: return
      g.rewarded=True; won=g.winner=='win'; points=g.reward if won else 0
      SAVE['mine_attempts_v6']['wins' if won else 'losses']+=1
      profile=SAVE['mine_profile']; best=profile['best'].get(g.level)
      if won:
        profile['wins'][g.level]=profile['wins'].get(g.level,0)+1
        profile['best'][g.level]=round(g.seconds,1) if best is None else min(best,round(g.seconds,1))
      SAVE['points']+=points
      self.result=dict(title='MISSIÓ COMPLETADA!' if won else 'FI DE LA MISSIÓ',color=COLOR_WIN if won else COLOR_LOSE,lines=[f"Temps: {g.seconds:.1f} s"+(f" · Gemmes: {len(g.collected)}/5" if g.level=='mine_treasure' else f" · Robots: {len(g.rescued)}/3" if g.level!='mine_classic' else " · Clàssic"),f"Caselles segures: {len(g.opened)}/{g.n*g.n-g.total}",f"Botiga: +{points} punts",f"Millor temps: {profile['best'][g.level]:.1f} s" if g.level in profile['best'] else 'Torna-ho a provar!'])
      if self.slot is not None: SAVE['slots'][self.slot]=None; self.slot=None
      write_save(); return
    if kind == "dino":
      if g.rewarded: return
      g.rewarded=True
      best=SAVE.get("dino_best",0)
      SAVE["dino_best"]=max(best,g.score)
      profile=SAVE['dino_profile']; profile['runs']+=1; profile['coins']+=g.coins; profile['time']=max(profile['time'],int(g.seconds))
      if g.complete and g.mode_id in ('sprint','expedition'): profile[g.mode_id]+=1
      reward=g.reward(); SAVE["points"]+=reward
      SAVE["unlocked"]=SAVE["points"]>=UNLOCK_POINTS
      self.result=dict(title="OBJECTIU COMPLETAT!" if g.complete else "NOU RÈCORD!" if g.score>best else "FI DE LA CURSA",color=COLOR_WIN if g.score>best else COLOR_DRAW,
        lines=[f"Temps: {g.seconds:.1f} s  ·  Punts: {g.score}",f"Monedes: {g.coins}  ·  Obstacles: {g.cleared}",f"Rècord: {SAVE['dino_best']}  ·  Botiga: +{reward}",f"Reptes: {len(g.tasks)}/3 · Combo màxim: {g.max_combo}"])
      if self.slot is not None:
        SAVE["slots"][self.slot]=None; self.slot=None
      write_save(); return
    winner, draw = g.winner, g.draw
    res = dict(title="", lines=[], color=COLOR_DRAW)
    lines = res["lines"]
    blocked = kind == "morris" and g.blocked and winner

    if mode == "bot":
      rec = SAVE["records"][kind][self.difficulty]
      base = POINTS[self.difficulty]
      if winner == self.me:
        if self.hinted:
          pts = 1                       # amb pista: només 1 punt
        elif self.assisted:
          pts = max(1, base // 2)       # amb desfer: la meitat
        else:
          pts = base
        doubled = SAVE["items"]["double"] > 0
        if doubled:                     # multiplicador x2 de la botiga
          pts *= 2
          SAVE["items"]["double"] -= 1
        rec[0] += 1
        res["title"], res["color"] = "HAS GUANYAT!", COLOR_WIN
        if blocked:
          lines.append("L'ordinador s'ha quedat sense moviments")
        lines.append(f"+{pts} punts")
        if self.hinted:
          lines.append("(només 1 punt per haver usat la pista)")
        elif self.assisted:
          lines.append("(meitat de punts per haver usat desfer)")
        if doubled:
          lines.append(f"Multiplicador x2! (en queden {SAVE['items']['double']})")
      elif draw:
        pts = max(1, base // 5)
        if self.hinted:
          pts = 1
        elif self.assisted:
          pts = max(1, pts // 2)
        rec[2] += 1
        res["title"], res["color"] = "TAULES", COLOR_DRAW
        lines.append(draw_text_for(g, kind))
        lines.append(f"+{pts} punts")
      else:
        pts = 0
        rec[1] += 1
        res["title"], res["color"] = "HAS PERDUT...", COLOR_LOSE
        if blocked:
          lines.append("T'has quedat sense moviments")
        lines.append("Torna-ho a provar!")
      was_locked = is_locked("impossible")
      SAVE["points"] += pts
      if SAVE["points"] >= UNLOCK_POINTS:
        SAVE["unlocked"] = True              # saldo actual suficient
      lines.append(f"Total: {SAVE['points']} punts")
      if was_locked and not is_locked("impossible"):
        lines.append("Has desbloquejat el nivell IMPOSSIBLE!")

    elif mode == "local":
      rec = SAVE["records"][kind]["local"]
      if draw:
        rec[2] += 1
        res["title"] = "TAULES"
        lines.append(draw_text_for(g, kind))
      else:
        rec[0 if winner == FIRST[kind] else 1] += 1
        res["title"], res["color"] = f"GUANYEN {side_label(kind, winner)}!", COLOR_WIN
        if blocked:
          lines.append("L'adversari s'ha quedat sense moviments")

    else:
      if winner == self.me:
        res["title"], res["color"] = "HAS GUANYAT!", COLOR_WIN
      else:
        res["title"], res["color"] = "HAS PERDUT...", COLOR_LOSE

    if kind == "go" and g.score_text:
      lines.insert(0, g.score_text)
    if res["color"] == COLOR_WIN and SAVE["equipped"]["fx"] != "none":
      self.fx = fx_new(SAVE["equipped"]["fx"])      # celebració de la botiga
    self.result = res
    if mode == "bot":
      key = kind + ":" + self.difficulty
      streak = SAVE["streaks"].get(key, 0) + 1 if winner == self.me else 0
      SAVE["streaks"][key] = streak
      SAVE["best_streaks"][key] = max(streak, SAVE["best_streaks"].get(key, 0))
      if winner == self.me and not self.assisted:
        SAVE["clean_wins"] += 1
    if self.slot is not None:
      SAVE["slots"][self.slot] = None
      self.slot = None
    refresh_achievements()
    write_save()

  # ---------- ajudes ----------
  def can_undo(self):
    if self.kind == "dino":
      return False
    g = self.game
    if self.mode == "online" or g.winner or g.draw or self.result:
      return False
    if SAVE["items"]["undos"] <= 0 and SAVE["points"] < undo_cost(self):
      return False                          # ni estoc ni punts
    if self.mode == "local":
      return bool(g.stack)
    return any(s["turn"] == self.me for s in g.stack)

  def can_hint(self):
    if self.kind == "dino":
      return False
    g = self.game
    if self.mode == "online" or g.winner or g.draw or self.result:
      return False
    if self.hint is not None:               # ja n'hi ha una pista a la pantalla
      return False
    if SAVE["items"]["hints"] <= 0 and SAVE["points"] < hint_cost(self):
      return False                          # ni estoc ni punts
    return self.mode != "bot" or g.turn == self.me

  def press(self, key):
    if key == "restart":
      self.restart()
    elif key == "menu":
      self.leave()
    elif key == "undo":
      self.do_undo()
    elif key == "hint":
      self.do_hint()
    elif key == "pass":
      self.go_pass()
    elif key == "save":
      self.state = "saves"
      self.save_mode = True
      self.page = 0
      self.delete_pending = None

  def do_undo(self):
    g = self.game
    if self.mode == "online" or g.winner or g.draw or self.result:
      return
    if SAVE["items"]["undos"] <= 0 and SAVE["points"] < undo_cost(self):
      return
    changed = False
    if self.mode == "local":
      changed = g.undo_one()
    elif any(s["turn"] == self.me for s in g.stack):
      while g.stack:
        g.undo_one()
        changed = True
        if g.turn == self.me:
          break
    if changed:
      if SAVE["items"]["undos"] > 0:         # primer es gasta l'estoc del pack
        SAVE["items"]["undos"] -= 1
      else:
        SAVE["points"] -= undo_cost(self)    # si no, desfer costa punts
      self.assisted = True
      self.hint = None
      self.bot_due = None
      self.reset_anim()
      write_save()

  def do_hint(self):
    g = self.game
    if self.mode == "online" or g.winner or g.draw or self.result:
      return
    if self.mode == "bot" and g.turn != self.me:
      return
    if self.anim and self.anim.active():
      return
    if self.hint is not None:
      return
    if SAVE["items"]["hints"] <= 0 and SAVE["points"] < hint_cost(self):
      return
    # la pista usa el bot més fort: sempre és la millor jugada que sap trobar
    h = make_bot(self.kind, HINT_PARAMS[self.kind]).choose(g, g.turn)
    if self.kind == "go" and h is None:
      h = -1                                # la millor jugada és passar
    if h is None:
      return
    self.hint = h
    if SAVE["items"]["hints"] > 0:          # primer es gasta l'estoc del pack
      SAVE["items"]["hints"] -= 1
    else:
      SAVE["points"] -= hint_cost(self)     # si no, la pista costa punts
    self.assisted = True
    self.hinted = True
    write_save()

  # ---------- entrada ----------
  def process(self, events):
    for ev in events:
      if ev.type == pygame.QUIT:
        self.running = False
        return
    if self.state in ("saves", "achievements", "guide", "stats"):
      self.process_extra(events)
    elif self.state == "play":
      if getattr(self.game, "promotion", []):
        self.process_promotion(events)
      else:
        self.process_play(events)
    elif self.state == "shop":
      self.process_shop(events)
    else:
      self.process_menu(events)

  def c4_click(self, col):
    g = self.game
    if col is None or (self.anim and self.anim.active()):
      return
    if self.mode == "bot" and g.turn != self.me:
      return
    role = g.turn if self.mode == "local" else self.me
    if g.drop(col, role):
      self.hint = None

  def process_play(self, events):
    if self.kind == "mines": process_mines(self,events); return
    if self.kind == "dino":
      process_dino(self, events)
      return
    for ev in events:
      if ev.type == pygame.KEYDOWN:
        k = ev.key
        if k in (pygame.K_m, pygame.K_ESCAPE):
          self.leave()
          return
        if k == pygame.K_r:
          self.restart()
        elif k == pygame.K_z:
          self.do_undo()
        elif k == pygame.K_h:
          self.do_hint()
        elif k == pygame.K_p and self.kind == "go":
          self.go_pass()
        elif self.kind == "c4" and not self.result:
          for i, ks in enumerate(C4_KEYS):
            if k in ks:
              self.c4_click(i)
        elif self.kind == "dino" and k in (pygame.K_SPACE, pygame.K_UP, pygame.K_w):
          self.game.jump()

      elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
        if self.result:
          _, again, menu = result_buttons()
          if again.collidepoint(ev.pos):
            self.restart()
          elif menu.collidepoint(ev.pos):
            self.leave()
            return
          continue
        rects, _ = game_buttons(self)
        pressed = False
        for rect, key, en in rects:
          if rect.collidepoint(ev.pos):
            pressed = True
            if en:
              self.press(key)
            break
        if pressed:
          if self.state != "play":
            return
          continue
        g = self.game
        if self.kind == "morris":
          point = point_at(ev.pos)
          if point is None:
            continue
          if self.mode == "local":
            ok = g.handle_click(point, g.turn)
          elif self.mode == "bot":
            ok = g.turn == self.me and g.handle_click(point, self.me)
          else:
            ok = g.handle_click(point, self.me)
            if ok:
              push_firebase_state(g.to_dict())
          if ok:
            self.hint = None
        elif self.kind == "c4":
          if 90 <= ev.pos[1] <= C4_Y0 + C4_ROWS * C4_CELL + 20:
            self.c4_click(c4_col_at(ev.pos[0]))
        elif self.kind == "chess":
          self.board_click(chess_sq_at(ev.pos, self.chess_flip()))
        elif self.kind == "go":
          self.board_click(go_point_at(ev.pos))
        elif self.kind == "dino":
          self.game.jump()
        else:
          self.board_click(shogi_target(ev.pos, self))

  # ---------- actualització ----------
  def sync_anim(self):
    g = self.game
    key = (g.move_count, g.last_move)
    if key == self.anim_key:
      return
    self.anim_key = key
    self.anim = None
    if self.kind in ("chess", "go", "shogi"):
      return                      # sense animació en aquests jocs
    lm = g.last_move
    if not lm:
      return
    if self.kind == "morris":
      src, dst = lm
      owner = g.board.get(dst)
      if owner is None:
        return
      self.anim = MoveAnim(
          owner, POINT_POSITIONS[src] if src else None, dst, 0.3 if src else 0.18)
    else:
      c, r = lm
      self.anim = C4Anim(c, r, g.grid[c][r], 0.2 + 0.06 * (C4_ROWS - 1 - r))

  def update(self):
    if self.state != "play":
      return
    g = self.game
    if self.kind in ("dino","mines"):
      g.update(getattr(self, "frame_dt", 1/60))
      if g.winner and self.result is None:
        self.finish()
      return
    if self.mode == "online":
      remote = check_firebase_state()
      if remote:
        g.from_dict(remote)
    self.sync_anim()

    over = bool(g.winner or g.draw)
    if self.result and not over:
      self.result = None
      self.over_time = None
    if over and self.result is None:
      if self.over_time is None:
        self.over_time = time.time()
      elif (time.time() - self.over_time > 0.8
            and not (self.anim and self.anim.active())):
        self.finish()

  def bot_step(self):
    """Torn del bot: després del flip, perquè 'pensant...' ja s'hagi dibuixat."""
    if self.state != "play" or self.mode != "bot" or self.result:
      return
    g = self.game
    if g.winner or g.draw or g.turn != self.bot_role:
      self.bot_due = None
      return
    if self.anim and self.anim.active():
      self.bot_due = None
      return
    now = pygame.time.get_ticks()
    if self.bot_due is None:
      self.bot_due = now + 250
    elif now >= self.bot_due:
      self.bot.play(g, self.bot_role)
      self.bot_due = None
      self.hint = None

  # ---------- dibuix ----------
  def draw(self):
    global ACTIVE_BACKGROUND
    select_screen(self.state == "main")
    ACTIVE_BACKGROUND = self.kind if self.state == "play" else "menu"
    if self.state in ("saves", "achievements", "guide", "stats"):
      self.draw_extra()
    elif self.state == "play":
      {"morris": draw_morris, "c4": draw_c4,
       "chess": draw_chess, "go": draw_go, "shogi": draw_shogi, "dino": draw_dino, "mines": draw_mines}[self.kind](self)
      if getattr(self.game, "promotion", []):
        self.draw_promotion()
      if self.result:
        draw_result(self)
    elif self.state == "shop":
      draw_shop(self)
    else:
      title, sub, opts, hint = self.menu_def()
      if self.state == "main":
        draw_home_menu(self, opts, mouse_pos())
      else:
        draw_premium_secondary(self, title, sub, opts, hint)


# ---------------------------------------------------------------
# SHOGI: moviments, promocions, captures i peces a la mà
# ---------------------------------------------------------------
import copy

from ratlla_engine_shogi import (
    SH_NAMES, SH_PROM, SH_BASE, SH_VALUE, Shogi,
)
class ShogiBot:
  def __init__(self, depth=1, blunder=0): self.depth=depth; self.blunder=blunder
  def evaluate(self,g):
    return g.side*(sum((1 if p>0 else -1)*SH_VALUE[abs(p)] for p in g.board if p)+
                   sum(side*sum(SH_VALUE[p]*n for p,n in hand.items()) for side,hand in g.hands.items()))
  def ordered(self,g,moves):
    return sorted(moves,key=lambda m: (SH_VALUE.get(abs(g.board[m[1]]),0)*3 + (SH_VALUE.get(m[2],0)-SH_VALUE.get(abs(g.board[m[0]]),0) if m[2] and m[0]>=0 else 0)),reverse=True)
  def search(self,g,depth,alpha,beta,deadline):
    if time.monotonic()>deadline: raise TimeoutError
    if depth<=0: return self.evaluate(g)
    moves=g.legal_moves()
    if not moves: return -100000
    for m in self.ordered(g,moves):
      rec=g.make(m)
      try: v=-self.search(g,depth-1,-beta,-alpha,deadline)
      finally: g.unmake(rec)
      if v>=beta: return v
      alpha=max(alpha,v)
    return alpha
  def choose(self,g,role=None):
    moves=self.ordered(g,g.legal_moves())
    if not moves: return None
    if random.random()<self.blunder: return random.choice(moves)
    best=moves[0]; deadline=time.monotonic()+0.8
    for depth in range(1,self.depth+1):
      value=-float('inf'); candidate=best
      try:
        for m in moves:
          rec=g.make(m)
          try: score=-self.search(g,depth-1,-float('inf'),-value,deadline)
          finally: g.unmake(rec)
          if score>value: value,candidate=score,m
      except TimeoutError: break
      best=candidate
      moves=[best]+[m for m in moves if m!=best]
    return best
  def play(self,g,role=None):
    m=self.choose(g,role)
    if m is not None: g.play(m)

BOT_PARAMS['shogi']={'easy':dict(depth=1,blunder=.55),'medium':dict(depth=1,blunder=.15),'hard':dict(depth=2),'impossible':dict(depth=3)}
HINT_PARAMS['shogi']=BOT_PARAMS['shogi']['impossible']
_old_make_bot=make_bot
def make_bot(kind,params): return ShogiBot(**params) if kind=='shogi' else _old_make_bot(kind,params)
FIRST['shogi']='W'; SECOND['shogi']='B'
SIDE_NAMES['shogi']=('SENTE','GOTE'); SIDE_DESC['shogi']=('Sente (primer)','Gote (segon)')
LOCAL_NAMES['shogi']=('Sente','Gote'); GAME_TITLES['shogi']='Shogi'
MENU_NAMES.update(shogi='Shogi',saves='Partides',achievements='Assoliments',dino='Dino Run')
LEVEL_INFO['impossible']=('IMPOSSIBLE','El nivell més exigent')
SH_X,SH_Y,SH_CELL=107,105,54

def _shogi_icon_surface(kind, size, promoted=False):
  surf = pygame.Surface((size, size), pygame.SRCALPHA)
  c = (74, 42, 18)
  hi = (150, 35, 35)
  ink = hi if promoted else c
  cx = cy = size // 2
  s = max(1, size // 14)

  def poly(pts, fill=False):
    pts = [(cx + int(px * s), cy + int(py * s)) for px, py in pts]
    pygame.draw.polygon(surf, ink, pts, 0 if fill else 2)

  def line(a, b, w=2):
    pygame.draw.line(surf, ink, (cx + int(a[0] * s), cy + int(a[1] * s)),
                     (cx + int(b[0] * s), cy + int(b[1] * s)), max(1, w))

  def rect(x, y, w, h, width=0, br=0):
    pygame.draw.rect(surf, ink, pygame.Rect(cx + int(x * s), cy + int(y * s), int(w * s), int(h * s)), width, border_radius=br)

  def circle(x, y, r, width=0):
    pygame.draw.circle(surf, ink, (cx + int(x * s), cy + int(y * s)), max(1, int(r * s)), width)

  base = SH_BASE.get(kind, kind)
  if base == 1:  # peó
    line((0, -5), (0, 5), 3)
    poly([(-2, -1), (0, -6), (2, -1)], fill=True)
    rect(-3, 4, 6, 2, 0, 2)
  elif base == 2:  # llança
    line((0, -6), (0, 5), 3)
    poly([(-2, -2), (0, -7), (2, -2)], fill=True)
    rect(-3, 5, 6, 2, 0, 2)
  elif base == 3:  # cavall
    poly([(-4, 5), (-4, -2), (-1, -6), (3, -4), (1, -1), (4, 2), (2, 5)], False)
    circle(2, -4, 0.7, 0)
    line((-2, 5), (0, 2), 2); line((1, 5), (3, 2), 2)
  elif base == 4:  # plata
    poly([(0, -6), (2, -1), (6, -1), (3, 2), (4, 6), (0, 4), (-4, 6), (-3, 2), (-6, -1), (-2, -1)], False)
  elif base == 5:  # or
    poly([(0, -6), (5, -2), (3, 4), (0, 6), (-3, 4), (-5, -2)], False)
    line((-2, 0), (2, 0), 2)
  elif base == 6:  # alfil
    line((-5, -5), (5, 5), 2); line((-5, 5), (5, -5), 2)
    circle(0, 0, 3.2, 2)
    circle(0, 0, 1.1, 0)
  elif base == 7:  # torre
    rect(-4, 1, 8, 5, 2, 1)
    rect(-2, -4, 4, 5, 2, 1)
    rect(-5, -6, 10, 2, 0, 1)
    for dx in (-5, -1, 3):
      rect(dx, -8, 2, 3, 0, 1)
    rect(-6, 6, 12, 2, 0, 1)
  elif base == 8:  # rei
    line((0, -6), (0, 4), 2); line((-4, -2), (4, -2), 2)
    poly([(-5, 4), (5, 4), (3, 7), (-3, 7)], False)
    circle(-2, -5, 1.0, 0); circle(2, -5, 1.0, 0)
  if promoted:
    circle(5, -5, 2.1, 0)
    line((3.8, -5), (6.2, -5), 2)
    line((5, -6.2), (5, -3.8), 2)
  return surf


def shogi_piece(p,rect,small=False):
  x,y=rect.center; w=rect.width//2-3; h=rect.height//2-3
  sign=1 if p>0 else -1
  pts=[(x,y-sign*h),(x+w,y-sign*(h//2)),(x+w-3,y+sign*h),(x-w+3,y+sign*h),(x-w,y-sign*(h//2))]
  pygame.draw.polygon(SCREEN,(250,218,149) if p>0 else (211,162,96),pts)
  pygame.draw.polygon(SCREEN,(100,62,30),pts,2)
  promoted = abs(p) >= 9
  icon_size = max(14, min(rect.width, rect.height) - (16 if small else 12))
  icon = _shogi_icon_surface(abs(p), icon_size, promoted)
  if p < 0:
    icon = pygame.transform.rotate(icon, 180)
  SCREEN.blit(icon, icon.get_rect(center=(x, y + (1 if small else 2))))

def shogi_hand_rect(side,p): return pygame.Rect(150+(p-1)*60, 57 if side<0 else 600,54,36)

def shogi_target(pos,app):
  for p in range(1,8):
    if shogi_hand_rect(app.game.side,p).collidepoint(pos): return -p
  x,y=pos
  if SH_X<=x<SH_X+9*SH_CELL and SH_Y<=y<SH_Y+9*SH_CELL: return (y-SH_Y)//SH_CELL*9+(x-SH_X)//SH_CELL
  return None

def draw_shogi(app):
  g=app.game; draw_background("shogi"); draw_hud(app)
  t=TITLE_FONT.render('Shogi',True,TEXT_COLOR); SCREEN.blit(t,t.get_rect(center=(350,30)))
  for i,p in enumerate(g.board):
    r,c=divmod(i,9); rect=pygame.Rect(SH_X+c*SH_CELL,SH_Y+r*SH_CELL,SH_CELL,SH_CELL)
    bg=(235,198,132) if (r+c)%2==0 else (224,181,114)
    if i==g.selected or g.last_move and i==g.last_move[1]: bg=(172,210,141)
    if bg!=(172,210,141):
      bg=bg if SAVE["equipped"]["boards"]=="classic" else _mix(BG_COLOR,LINE_COLOR,.16 if (r+c)%2==0 else .27)
      SCREEN.blit(material_surface(SAVE["equipped"]["boards"],bg,rect.size),rect.topleft)
    else: pygame.draw.rect(SCREEN,bg,rect)
    pygame.draw.rect(SCREEN,LINE_COLOR,rect,1)
    if p: shogi_piece(p,rect)
    if any(m[1]==i for m in g.sel_moves): pygame.draw.circle(SCREEN,HINT_COLOR,rect.center,20 if p else 7,3 if p else 0)
    if app.hint and i==app.hint[1]: pygame.draw.rect(SCREEN,TIP_COLOR,rect,4)
  for side in (-1,1):
    SCREEN.blit(SMALL.render('Gote' if side<0 else 'Sente',True,TEXT_COLOR),(55,65 if side<0 else 609))
    for p in range(1,8):
      rect=shogi_hand_rect(side,p); n=g.hands[side][p]
      pygame.draw.rect(SCREEN,HIGHLIGHT_COLOR if g.side==side and g.selected==-p else (245,226,185),rect,border_radius=5)
      pygame.draw.rect(SCREEN,LINE_COLOR,rect,1,border_radius=5)
      t=SMALL.render(f'{SH_NAMES[p]}:{n}',True,(38,45,44)); SCREEN.blit(t,t.get_rect(center=rect.center))
  draw_footer(app)

_old_icon=draw_menu_icon
def draw_menu_icon(key,a):
  if key=='shogi':
    for i in range(5):
      for j in range(5):
        r=pygame.Rect(a.centerx-50+i*20,a.centery-50+j*20,20,20)
        pygame.draw.rect(SCREEN,(220,180,110),r); pygame.draw.rect(SCREEN,LINE_COLOR,r,1)
    for x,y,p in ((-30,30,8),(10,10,5),(30,-30,-7),(-10,-10,-1)):
      shogi_piece(p,pygame.Rect(a.centerx+x-17,a.centery+y-20,34,40),True)
  elif key=='saves':
    r=pygame.Rect(a.centerx-38,a.centery-43,76,86); pygame.draw.rect(SCREEN,(92,117,140),r,border_radius=8)
    pygame.draw.rect(SCREEN,(220,225,230),(r.x+12,r.y+4,48,27)); pygame.draw.rect(SCREEN,(250,240,215),(r.x+12,r.y+42,52,35),border_radius=4)
  elif key=='achievements':
    x,y=a.center; pygame.draw.rect(SCREEN,(165,100,32),(x-30,y+30,60,12),border_radius=4)
    pygame.draw.rect(SCREEN,(201,142,35),(x-8,y,16,32)); pygame.draw.ellipse(SCREEN,(201,142,35),(x-49,y-35,98,45),5)
    pygame.draw.polygon(SCREEN,(231,175,48),[(x-32,y-43),(x+32,y-43),(x+25,y-5),(x,y+10),(x-25,y-5)])
  elif key=='dino':
    draw_dino_icon(a)
  else: _old_icon(key,a)

# Desament JSON tipat: conserva claus de diccionaris, tuples i conjunts.
def encode_state(v):
  if isinstance(v,Rules): return {'@rules':v.to_dict()}
  if isinstance(v,dict): return {'@dict':[[encode_state(k),encode_state(x)] for k,x in v.items()]}
  if isinstance(v,tuple): return {'@tuple':[encode_state(x) for x in v]}
  if isinstance(v,set): return {'@set':[encode_state(x) for x in v]}
  if isinstance(v,list): return [encode_state(x) for x in v]
  if v is None or isinstance(v,(str,int,float,bool)): return v
  raise TypeError(type(v))

def decode_state(v):
  if isinstance(v,list): return [decode_state(x) for x in v]
  if isinstance(v,dict):
    if '@rules' in v: return Rules.from_dict(v['@rules'])
    if '@dict' in v: return {decode_state(k):decode_state(x) for k,x in v['@dict']}
    if '@tuple' in v: return tuple(decode_state(x) for x in v['@tuple'])
    if '@set' in v: return {decode_state(x) for x in v['@set']}
  return v

ACH=[]
for level in LEVELS:
  name=LEVEL_INFO[level][0].capitalize()
  ACH.append((f'win:{level}',f'Vencedor {name}',f'Guanya un bot de nivell {name}.',False,lambda l=level:any(SAVE['records'][g][l][0] for g in GAMES)))
  for n in (3,5,10):
    ACH.append((f'streak:{level}:{n}',f'Ratxa {name} · {n}',f'Guanya {n} seguides al mateix joc i nivell {name}.',False,lambda l=level,n=n:any(SAVE['best_streaks'].get(g+':'+l,0)>=n for g in GAMES)))
for g in GAMES:
  ACH.append(('game:'+g,'Mestre de '+GAME_TITLES[g],'Guanya un bot en aquest joc.',False,lambda g=g:any(SAVE['records'][g][l][0] for l in LEVELS)))
ACH += [('wins25','Veterà','Guanya 25 partides contra bots.',False,lambda:total_wins()>=25),
        ('clean10','Sense ajuda','Guanya 10 partides sense pistes ni desfer.',False,lambda:SAVE['clean_wins']>=10),
        ('secret1','Cinc camins','Cada tauler té un últim guardià.',True,lambda:all(SAVE['records'][g]['impossible'][0]>0 for g in GAMES)),
        ('secret2','Ment de ferro','La constància venç fins i tot la dificultat extrema.',True,lambda:any(SAVE['best_streaks'].get(g+':impossible',0)>=7 for g in GAMES)),
        ('secret3','La col·lecció','El teu estil també és una forma de victòria.',True,lambda:all(len(SAVE['owned'][t])==len(shop_table(t)) for t in COSMETIC_TABS))]

def refresh_achievements():
  for key,name,desc,hidden,cond in ACH:
    if key not in SAVE['achievements'] and cond(): SAVE['achievements'].append(key)

GUIDES={
 'morris': [('Col·locació','Posa una fitxa en un punt buit. Els dos jugadors alternen torns.'),('Moviment','Quan no tens fitxes per col·locar, mou-les a punts buits segons les regles.'),('Objectiu','Forma una línia de tres fitxes del teu color per guanyar.')],
 'c4':[('Columna','Tria una columna: la fitxa cau fins al primer lloc lliure.'),('Bloqueig','Si el rival té tres fitxes seguides, intenta ocupar la quarta casella.'),('Victòria','Quatre fitxes en línia horitzontal, vertical o diagonal guanyen.')],
 'chess':[('Peces','El peó avança i captura en diagonal; el cavall salta en L.'),('Escac','Torre: rectes. Alfil: diagonals. Dama: totes dues. Rei: un pas.'),('Mat i coronació','Protegeix el rei; guanya amb escac i mat. Corona el peó a dama, torre, alfil o cavall. L’enroc protegeix el rei si no s’han mogut el rei i la torre i no hi ha escac ni caselles atacades.')],
 'go':[('Llibertats','Col·loca pedres en interseccions. Els punts buits adjacents són llibertats.'),('Captura','Envolta un grup rival sense deixar-li llibertats per retirar-lo.'),('Territori','Passa si no vols jugar. Dos passis seguits acaben i es compta l’àrea; blanques +7,5.')],
 'shogi':[('Moviments','P: un pas endavant. L: recta endavant. C: salta dues files endavant i una columna. S: diagonals o un pas endavant. O: tres direccions endavant, costats o un pas recte enrere. A: diagonals. T: rectes. R: un pas en qualsevol direcció.'),('Promoció','En entrar, sortir o moure dins les tres files rivals, pots promocionar. Peó, llança, cavall i plata es mouen com l’or; alfil i torre guanyen passos de rei. + indica promoció.'),('Captures i mà','Les peces capturades tornen a la teva mà. Clica una peça de la mà i una casella lliure. No pots duplicar peons a una columna.'),('Objectiu','Evita l’escac i fes mat al rei rival. Or i rei no promocionen.')],
 'dino':[('Controls','Espai, W, fletxa amunt o toca la pantalla per saltar. Al trampolí vermell pots fer un salt alt. P: pausa.'),('Obstacles','Salta cactus, roques, bidons, troncs, jeeps, plantes rodolants i cristalls. Ajup-te sota ocells baixos, arcs i robots. L’avís de l’esquerra anuncia una esfera rebotant.'),('Punts i ajudes','10 punts per segon, 20 per moneda, combos i reptes amb bonificació. Escut, imant, càmera lenta i monedes x2. Tria Infinit, Sprint (60 s) o Expedició (120 s). En acabar guanyes punts de botiga.')]
}

def text_center(txt,y,font=FONT,color=None):
  surf=font.render(txt,True,color or TEXT_COLOR); SCREEN.blit(surf,surf.get_rect(center=(WIDTH//2,y)))

def extra_back(app):
  app.state='play' if app.state=='saves' and app.save_mode else 'modes' if app.state=='guide' else 'main'

def slot_rect(i): return pygame.Rect(35,128+i*51,630,45)
def slot_delete(i): return pygame.Rect(594,132+i*51,65,37)

def save_slot(app,i):
  if SAVE['slots'][i] is not None and app.slot!=i: return
  if app.slot is not None and app.slot!=i: SAVE['slots'][app.slot]=None
  SAVE['slots'][i]={'kind':app.kind,'mode':app.mode,'difficulty':app.difficulty,'human_first':app.human_first,
                    'assisted':app.assisted,'hinted':app.hinted,'date':time.strftime('%d/%m/%Y %H:%M'),
                    'moves':app.game.move_count,'game':encode_state(app.game.__dict__)}
  app.slot=i; write_save(); app.state='play'

def load_slot(app,i):
  slot=SAVE['slots'][i]
  if not slot or slot['mode']=='bot' and is_locked(slot['difficulty']): return
  try:
    game={'morris':Morris,'c4':Connect4,'chess':Chess,'go':Go,'shogi':Shogi,'dino':DinoRun,'mines':MinesRun}[slot['kind']]()
    game.__dict__.update(decode_state(slot['game']))
    if slot['kind']=='dino': game.migrate()
    app.kind=slot['kind']; app.mode=slot['mode']; app.difficulty=slot['difficulty']; app.human_first=slot['human_first']
    if slot['kind']=='mines': app.mine_level=game.level
    app.start_game(); app.game=game; app.slot=i; app.assisted=slot['assisted']; app.hinted=slot['hinted']; app.reset_view()
  except (ValueError,KeyError,TypeError,AttributeError): return

# Les demostracions mostren exemples gràfics pas a pas, sense tocar la partida.
def draw_demo(kind,step,area):
  pygame.draw.rect(SCREEN,(250,235,204),area,border_radius=14)
  if kind=='dino':
    draw_dino_icon(area)
    if step==1: pygame.draw.arc(SCREEN,(80,130,80),(area.centerx-70,area.centery-65,140,100),0,math.pi,4)
    if step==2: home_label('Recull monedes i supera el rècord!',(area.centerx,area.y+32),FONT,TEXT_COLOR)
  elif kind=='c4':
    cell=43; ox=area.centerx-7*cell//2; oy=area.y+10
    pygame.draw.rect(SCREEN,BOARD_BLUE,(ox,oy,7*cell,5*cell),border_radius=9)
    for r in range(5):
      for c in range(7):
        color=(215,50,50) if r==4 and c in range(min(4,step+2)) else (245,200,40) if r==4 and c in (5,6) else BOARD_DARK
        pygame.draw.circle(SCREEN,color,(ox+c*cell+cell//2,oy+r*cell+cell//2),17)
  elif kind=='go':
    d=48; x=area.centerx-2*d; y=area.y+18
    for i in range(5):
      pygame.draw.line(SCREEN,LINE_COLOR,(x,y+i*d),(x+4*d,y+i*d),2); pygame.draw.line(SCREEN,LINE_COLOR,(x+i*d,y),(x+i*d,y+4*d),2)
    for j,(r,c) in enumerate(((2,1),(1,2),(2,3),(3,2))):
      if j<step+2: pygame.draw.circle(SCREEN,(30,30,30),(x+c*d,y+r*d),17)
    if step<2: pygame.draw.circle(SCREEN,(248,248,248),(x+2*d,y+2*d),17); pygame.draw.circle(SCREEN,LINE_COLOR,(x+2*d,y+2*d),17,2)
  elif kind=='morris':
    x,y=area.center; half=105
    for h in (105,70,35): pygame.draw.rect(SCREEN,LINE_COLOR,(x-h,y-h,2*h,2*h),3)
    for a,b in (((x,y-105),(x,y-35)),((x,y+35),(x,y+105)),((x-105,y),(x-35,y)),((x+35,y),(x+105,y))): pygame.draw.line(SCREEN,LINE_COLOR,a,b,3)
    points=[(x-half,y-half),(x,y-half),(x+half,y-half)]
    for i in range(min(3,step+1)): pygame.draw.circle(SCREEN,(242,242,242),points[i],12); pygame.draw.circle(SCREEN,LINE_COLOR,points[i],12,2)
    pygame.draw.circle(SCREEN,(45,45,45),(x-70,y+70),12)
    if step==2: pygame.draw.line(SCREEN,COLOR_WIN,points[0],points[2],5)
  elif kind=='chess':
    d=43; x=area.centerx-3*d; y=area.y+8
    for r in range(5):
      for c in range(6): pygame.draw.rect(SCREEN,(230,204,158) if (r+c)%2==0 else (134,94,60),(x+c*d,y+r*d,d,d))
    if step==0:
      draw_chess_piece(2,x+2*d+d//2,y+3*d+d//2,20,(245,245,245),(65,65,65))
      for c,r in ((1,1),(3,1),(0,2),(4,2),(0,4),(4,4)): pygame.draw.circle(SCREEN,HINT_COLOR,(x+c*d+d//2,y+r*d+d//2),6)
    elif step==1:
      draw_chess_piece(4,x+d+d//2,y+2*d+d//2,20,(245,245,245),(65,65,65)); pygame.draw.line(SCREEN,HINT_COLOR,(x+d+d//2,y+2*d+d//2),(x+5*d+d//2,y+2*d+d//2),4)
    else:
      for i,p in enumerate((5,4,3,2)): draw_chess_piece(p,x+(i+1)*d+d//2,y+d+d//2,20,(245,245,245),(65,65,65))
  else:
    x=area.centerx-110; y=area.y+12; d=44
    for r in range(5):
      for c in range(5):
        rect=pygame.Rect(x+c*d,y+r*d,d,d); pygame.draw.rect(SCREEN,(225,183,119),rect); pygame.draw.rect(SCREEN,LINE_COLOR,rect,1)
    shogi_piece((1,9,5,8)[step],pygame.Rect(x+2*d,y+(3 if step==0 else 1)*d,d,d))
    if step in (0,2): pygame.draw.circle(SCREEN,HINT_COLOR,(x+2*d+d//2,y+2*d+d//2),8)

def draw_extra(app):
  draw_background("menu"); draw_button(back_button_rect(),'< Enrere')
  if app.state=='saves':
    text_center('Desar partida' if app.save_mode else 'Partides desades',55,TITLE_FONT)
    text_center(f"{sum(x is not None for x in SAVE['slots'])}/10 espais compartits",95)
    for i,slot in enumerate(SAVE['slots']):
      r=slot_rect(i); blocked=slot and slot['mode']=='bot' and is_locked(slot['difficulty'])
      draw_button(r,'',True)
      desc=f'{i+1}. Espai buit' if not slot else f"{i+1}. {GAME_TITLES.get(slot['kind'],'?')} · {slot['moves']} mov. · {slot['date']}"
      if slot and slot['mode']=='bot': desc+=' · '+LEVEL_INFO[slot['difficulty']][0].capitalize()
      if blocked: desc+=' · Bloq.'
      SCREEN.blit(SMALL.render(desc,True,_S_INK),(r.x+12,r.y+12))
      if slot: draw_button(slot_delete(i),'Segur?' if getattr(app,'delete_pending',None)==i else 'Esborra',True,small=True)
    text_center('Tria un espai buit o actualitza el teu.' if app.save_mode else 'Clica una partida per reprendre-la.',690,SMALL)
  elif app.state=='achievements':
    refresh_achievements(); text_center('Assoliments',56,TITLE_FONT)
    text_center(f"{len(SAVE['achievements'])}/{len(ACH)} desbloquejats",96)
    for i,(key,name,desc,hidden,cond) in enumerate(ACH[app.page*7:(app.page+1)*7]):
      y=130+i*73; done=key in SAVE['achievements']; r=pygame.Rect(34,y,632,65)
      pygame.draw.rect(SCREEN,_S_ACTIVE if done else _S_PANEL,r)
      pygame.draw.rect(SCREEN,_S_GOLD if done else _S_LINE,r,2)
      draw_achievement_medal((63,y+26), key, done)
      title = '???' if hidden and not done else name
      hintdesc = desc
      SCREEN.blit(FONT.render(title,True,_S_INK),(95,y+6))
      for j,line in enumerate(wrap_text(hintdesc, SMALL, 545)[:2]):
        SCREEN.blit(SMALL.render(line,True,_S_MUTED),(95,y+32+j*18))
    draw_button(pygame.Rect(120,668,110,45),'Anterior',app.page>0)
    draw_button(pygame.Rect(470,668,110,45),'Següent',(app.page+1)*7<len(ACH))
    text_center(f'{app.page+1}/{(len(ACH)+6)//7}',690)
  else:
    text_center('Com es juga · '+GAME_TITLES[app.kind],58,TITLE_FONT)
    steps=GUIDES[app.kind]
    if app.demo<0:
      y=120
      for label,desc in steps:
        SCREEN.blit(FONT.render(label,True,_S_INK),(45,y)); y+=28
        for line in wrap_text(desc,SMALL,610): SCREEN.blit(SMALL.render(line,True,_S_MUTED),(45,y)); y+=22
        y+=20
      draw_button(pygame.Rect(160,635,380,55),'Veure demostració')
    else:
      label,desc=steps[app.demo]; text_center(f'{app.demo+1}/{len(steps)} · {label}',120,TITLE_FONT)
      draw_demo(app.kind,app.demo,pygame.Rect(95,162,510,255))
      for i,line in enumerate(wrap_text(desc,FONT,600)): text_center(line,463+i*27)
      draw_button(pygame.Rect(50,620,180,50),'Anterior',app.demo>0)
      draw_button(pygame.Rect(470,620,180,50),'Següent' if app.demo+1<len(steps) else 'Acaba')

def process_extra(app,events):
  for e in events:
    if e.type==pygame.KEYDOWN and e.key in (pygame.K_ESCAPE,pygame.K_m): extra_back(app); return
    if e.type!=pygame.MOUSEBUTTONDOWN or e.button!=1: continue
    if back_button_rect().collidepoint(e.pos): extra_back(app); return
    if app.state=='saves':
      for i in range(10):
        if SAVE['slots'][i] and slot_delete(i).collidepoint(e.pos):
          # Segon clic per confirmar i evitar perdre una partida per accident.
          if getattr(app,'delete_pending',None)==i:
            SAVE['slots'][i]=None
            if app.slot==i: app.slot=None
            app.delete_pending=None; write_save()
          else: app.delete_pending=i
          return
        if slot_rect(i).collidepoint(e.pos):
          app.delete_pending=None
          if app.save_mode: save_slot(app,i)
          else: load_slot(app,i)
          return
    elif app.state=='achievements':
      if pygame.Rect(120,668,110,45).collidepoint(e.pos): app.page=max(0,app.page-1)
      if pygame.Rect(470,668,110,45).collidepoint(e.pos): app.page=min((len(ACH)-1)//7,app.page+1)
    elif app.demo<0:
      if pygame.Rect(160,635,380,55).collidepoint(e.pos): app.demo=0
    else:
      if pygame.Rect(50,620,180,50).collidepoint(e.pos): app.demo=max(0,app.demo-1)
      if pygame.Rect(470,620,180,50).collidepoint(e.pos): app.demo=app.demo+1 if app.demo+1<len(GUIDES[app.kind]) else -1

def promotion_rects(app):
  n=len(app.game.promotion); return [pygame.Rect(350-n*74+i*148,335,138,105) for i in range(n)]

def draw_promotion(app):
  fill_alpha(0,0,WIDTH,HEIGHT,(0,0,0),145)
  pygame.draw.rect(SCREEN,(250,235,204),(35,245,630,250),border_radius=18)
  text_center('Tria la promoció',290,TITLE_FONT)
  for r,m in zip(promotion_rects(app),app.game.promotion):
    draw_button(r,'')
    if app.kind=='chess':
      p=m[2]; draw_chess_piece(p,r.centerx,r.y+39,28,*current_style()['w' if app.game.side==1 else 'b'])
      name={5:'Dama',4:'Torre',3:'Alfil',2:'Cavall'}[p]
    else:
      name='Promociona' if m[2] else 'Mantén peça'
      p=m[2] or abs(app.game.board[m[0]]); shogi_piece(p*app.game.side,pygame.Rect(r.centerx-24,r.y+8,48,48))
    t=SMALL.render(name,True,TEXT_COLOR); SCREEN.blit(t,t.get_rect(center=(r.centerx,r.bottom-19)))

def process_promotion(app,events):
  for e in events:
    if e.type==pygame.KEYDOWN and e.key==pygame.K_ESCAPE:
      app.game.promotion=[]; return
    if e.type==pygame.MOUSEBUTTONDOWN and e.button==1:
      for r,m in zip(promotion_rects(app),app.game.promotion):
        if r.collidepoint(e.pos): app.game.play(m); app.hint=None; return

App.draw_extra=draw_extra
App.process_extra=process_extra
App.draw_promotion=draw_promotion
App.process_promotion=process_promotion

# ---------------------------------------------------------------
# NOU MENÚ: PORTADES AL CENTRE, ACCESSOS RÀPIDS ALS QUATRE MARGES
# ---------------------------------------------------------------
# Portades incorporades al programa: píxels RGBA comprimits, sense fitxers ni còdecs externs.
MENU_IMAGE_SIZE = (356, 274)
MENU_IMAGE_KEYS = frozenset(("dino","c4","chess","go","shogi"))
_MENU_IMAGE_CACHE = SurfaceCache(36, 16 * 1024 * 1024)
HOME_DESCRIPTIONS = {"mines":"Rescat de robots","morris":"Tres quadrats", "c4":"Connecta quatre", "chess":"Escac i mat", "go":"Domina el territori", "shogi":"Escacs japonesos", "dino":"Arcade de supervivència"}
HOME_TITLES = {"mines":"Buscamines","morris":"Tres en ratlla", "c4":"4 en ratlla", "chess":"Escacs", "go":"Go 9 × 9", "shogi":"Shogi", "dino":"Dino Run"}
HOME_TOOLS = {"shop":"Botiga", "settings":"Configuració", "saves":"Partides", "achievements":"Assoliments"}


# Fase 1 — interfície independent, sense canvis en les mecàniques.
import ratlla_home as _premium_home
import ratlla_secondary as _premium_secondary
import ratlla_sidebar as _persistent_sidebar


def home_rects():
  return {k:pygame.Rect(*r) for k,r in _premium_home.rects().items()}


def main_menu_pick(opts, events, app=None):
  rects = home_rects()
  selected = getattr(app, 'home_selected', 'chess')
  enabled = {o[0] for o in opts if o[3]}
  for ev in events:
    if ev.type == pygame.KEYDOWN:
      for i, ks in enumerate(NUM_KEYS[:len(opts)]):
        if ev.key in ks and opts[i][3]:
          if app is not None and opts[i][0] in _premium_home.GAMES:
            app.home_selected = opts[i][0]
          return opts[i][0]
      if app is not None and ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
        return selected if selected in enabled else None
      if app is not None and ev.key in (pygame.K_LEFT, pygame.K_RIGHT):
        games = _premium_home.GAMES
        app.home_selected = games[(games.index(selected)+(1 if ev.key==pygame.K_RIGHT else -1))%len(games)]
        return None
    elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
      if app is not None:
        for key in _premium_home.GAMES:
          if key in enabled and rects[key].collidepoint(ev.pos):
            app.home_selected = key
            return None
        if rects['play'].collidepoint(ev.pos): return selected if selected in enabled else None
        if rects['continue'].collidepoint(ev.pos) and _premium_home.eligible_slot(SAVE,selected) is not None: return 'continue_home'
        if rects['guide'].collidepoint(ev.pos) and selected in GUIDES: return 'guide_home'
      for key in ('shop','settings','saves','achievements','stats'):
        if key in enabled and rects[key].collidepoint(ev.pos): return key
  return None


def home_label(txt, center, font, color):
  t = font.render(txt, True, color)
  SCREEN.blit(t, t.get_rect(center=center))


def draw_dino_icon(area):
  pygame.draw.rect(SCREEN, (243, 220, 171), area, border_radius=12)
  pygame.draw.line(SCREEN, (164, 131, 78), (area.x + 8, area.bottom - 16), (area.right - 8, area.bottom - 16), 3)
  body = pygame.Rect(area.x + 45, area.y + 46, 46, 32)
  pygame.draw.rect(SCREEN, (76, 78, 79), body, border_radius=4)
  pygame.draw.rect(SCREEN, (76, 78, 79), (body.x + 32, body.y - 14, 18, 18), border_radius=4)
  pygame.draw.circle(SCREEN, (245, 245, 245), (body.x + 42, body.y - 5), 2)
  for lx in (body.x + 8, body.x + 26):
    pygame.draw.line(SCREEN, (76, 78, 79), (lx, body.bottom), (lx - 3, body.bottom + 18), 4)
  pygame.draw.line(SCREEN, (76, 78, 79), (body.right - 5, body.y + 9), (body.right + 14, body.y + 15), 4)
  pygame.draw.line(SCREEN, (76, 78, 79), (body.x + 3, body.y + 6), (body.x - 16, body.y - 5), 4)
  for x in (area.right - 66, area.right - 46):
    pygame.draw.line(SCREEN, (69, 123, 76), (x, area.bottom - 16), (x, area.bottom - 44), 4)
    pygame.draw.line(SCREEN, (69, 123, 76), (x - 7, area.bottom - 33), (x + 7, area.bottom - 33), 4)


def home_cover(key, area):
  if key=="mines":
    pygame.draw.rect(SCREEN,(38,68,70),area,border_radius=12)
    cell=max(14,min(34,(area.h-12)//3))
    cols=max(1,(area.w-12)//cell)
    left=area.centerx-cols*cell//2
    top=area.centery-3*cell//2
    for i in range(3):
      for j in range(cols): pygame.draw.rect(SCREEN,(58,94,91),(left+j*cell+2,top+i*cell+2,cell-4,cell-4),border_radius=4)
    mine_icon(area.center,min(area.h-8,120),"mine",pygame.time.get_ticks()//120); return
  pygame.draw.rect(SCREEN, (242,223,186), area, border_radius=12)
  if key == "shogi":
    draw_menu_icon(key, area.inflate(-6, -6))
    return
  if key in MENU_IMAGE_KEYS:
    ck = (key, area.size)
    if ck not in _MENU_IMAGE_CACHE:
      image = None
      names = {"c4":("c4.png",), "chess":("chess.jpg","chess.png"), "go":("go.jpg","go.png"), "shogi":("shogi.jpg","shogi.png"), "dino":("dino.png","dino.jpg")}
      for root in (os.path.dirname(os.path.abspath(__file__)), os.getcwd()):
        for name in names.get(key, ()):
          try:
            image = pygame.image.load(os.path.join(root,"assets","menu",name)).convert_alpha()
            break
          except (OSError, pygame.error):
            pass
        if image is not None: break
      if image is None:
        try:
          from ratlla_legacy_covers import MENU_IMAGE_DATA
          raw = zlib.decompress(base64.b64decode(MENU_IMAGE_DATA[key]))
          image = pygame.image.fromstring(raw, MENU_IMAGE_SIZE, "RGBA").convert_alpha()
        except Exception as exc:
          print("Portada", key, exc)
      if image is not None:
        iw,ih=image.get_size(); aw,ah=area.size
        if key == "c4":
          f = min((aw - 8) / iw, (ah - 8) / ih)
        elif key == "dino":
          f = min((aw - 4) / iw, (ah - 4) / ih) * 1.45
        else:
          f = max(aw / iw, ah / ih)
        w,h=max(1,round(iw*f)),max(1,round(ih*f))
        tile=pygame.Surface(area.size,pygame.SRCALPHA)
        tile.blit(pygame.transform.smoothscale(image,(w,h)),((aw-w)//2,(ah-h)//2))
        mask=pygame.Surface(area.size,pygame.SRCALPHA)
        pygame.draw.rect(mask,(255,255,255,255),mask.get_rect(),border_radius=12)
        tile.blit(mask,(0,0),special_flags=pygame.BLEND_RGBA_MULT)
        _MENU_IMAGE_CACHE[ck]=tile
      else:
        _MENU_IMAGE_CACHE[ck]=None
    if _MENU_IMAGE_CACHE[ck] is not None:
      SCREEN.blit(_MENU_IMAGE_CACHE[ck],area.topleft)
      return
  if key=="dino": draw_dino_icon(area)
  else: draw_menu_icon(key,area.inflate(-10,-10))


def home_tool_icon(key, center, color, size=54):
  icon=pygame.Surface((100,100),pygame.SRCALPHA)
  x,y=50,50; c=color
  if key=='shop':
    pygame.draw.arc(icon,c,(32,8,36,42),0,math.pi,7)
    pygame.draw.polygon(icon,c,[(25,34),(75,34),(87,87),(13,87)])
    pygame.draw.circle(icon,(247,232,200),(50,60),12,4)
  elif key=='settings':
    for i in range(8):
      a=i*math.pi/4
      pts=[(x+r*math.cos(a+d),y+r*math.sin(a+d)) for r,d in ((30,-.24),(44,-.17),(44,.17),(30,.24))]
      pygame.draw.polygon(icon,c,pts)
    pygame.draw.circle(icon,c,(50,50),34); pygame.draw.circle(icon,(0,0,0,0),(50,50),14)
  elif key=='saves':
    pygame.draw.polygon(icon,c,[(15,12),(72,12),(86,26),(86,87),(15,87)])
    pygame.draw.rect(icon,(247,232,200),(29,15,42,27),border_radius=3)
    pygame.draw.rect(icon,(247,232,200),(27,54,47,30),border_radius=4)
    pygame.draw.rect(icon,c,(59,18,8,18),border_radius=2)
  else:
    pygame.draw.arc(icon,c,(7,16,55,51),math.pi/2,3*math.pi/2,6)
    pygame.draw.arc(icon,c,(38,16,55,51),-math.pi/2,math.pi/2,6)
    pygame.draw.polygon(icon,c,[(24,12),(76,12),(72,43),(62,59),(50,64),(38,59),(28,43)])
    pygame.draw.rect(icon,c,(45,59,10,21)); pygame.draw.rect(icon,c,(29,78,42,9),border_radius=4)
  icon=pygame.transform.smoothscale(icon,(size,size))
  SCREEN.blit(icon,icon.get_rect(center=center))


def draw_home_menu(app, opts, mouse):
  painter = getattr(app, '_premium_painter', None)
  if painter is None or painter.surface is not SCREEN:
    painter = app._premium_painter = _premium_home.PygamePainter(pygame, SCREEN)
  # Preserve purchased menu backgrounds with a contrast tint behind the new UI.
  bg_key = SAVE['backgrounds'].get('menu','auto')
  if getattr(app, '_premium_bg_key', None) != bg_key:
    painter.custom_background = None
    if bg_key != 'auto':
      custom = background_surface('menu',bg_key,HOME_SIZE,fit=True).copy()
      tint = pygame.Surface(HOME_SIZE, pygame.SRCALPHA)
      tint.fill((23,43,49,174)); custom.blit(tint,(0,0))
      painter.custom_background = custom
    app._premium_bg_key = bg_key
  selected = getattr(app, 'home_selected', 'chess')
  hover = getattr(app, '_premium_hover', {})
  dt = min(.1, max(0, getattr(app, 'frame_dt', 1/60)))
  for key, r in home_rects().items():
    target = 1.0 if r.collidepoint(mouse) else 0.0
    value = hover.get(key, 0.0)
    hover[key] = value + (target-value)*min(1,dt*13)
  app._premium_hover = hover
  refresh_achievements()
  _premium_home.render(painter, selected, SAVE['points'],
      sum(x is not None for x in SAVE['slots']), len(SAVE['achievements']),
      _premium_home.eligible_slot(SAVE,selected), mouse, hover,
      pygame.mouse.get_pressed()[0])


def draw_premium_secondary(app, title, sub, opts, hint):
  global FRAME_COLOR, _FRAME_SURFACE
  painter = getattr(app, '_secondary_painter', None)
  if painter is None or painter.surface is not SCREEN:
    painter = app._secondary_painter = _premium_home.PygamePainter(pygame, SCREEN)
  bg_key = SAVE['backgrounds'].get('menu','auto')
  if getattr(app, '_secondary_bg_key', None) != bg_key:
    painter.custom_background = None
    if bg_key != 'auto':
      custom = background_surface('menu',bg_key,(WIDTH,HEIGHT),fit=True).copy()
      tint = pygame.Surface((WIDTH,HEIGHT),pygame.SRCALPHA)
      tint.fill((23,43,49,174)); custom.blit(tint,(0,0))
      painter.custom_background = custom
    app._secondary_bg_key = bg_key
  FRAME_COLOR = _premium_home.SIDE
  _FRAME_SURFACE = None
  _premium_secondary.render(painter, app.state, app.kind, title, sub, opts, hint,
      SAVE['points'], UNLOCK_POINTS, mouse_pos(), pygame.mouse.get_pressed()[0])


def draw_footer_save(rect, enabled):
  draw_button(rect,'',enabled,small=True)
  color=(91,106,109) if enabled else (160,148,128)
  home_tool_icon('saves',(rect.centerx-21,rect.centery),color,27)
  home_label('Desar',(rect.centerx+13,rect.centery),SMALL,color)


def draw_achievement_medal(center, key, done):
  cx, cy = center
  metal = (223, 171, 57) if done else (157, 150, 143)
  ribbon = (187, 82, 70) if done else (128, 124, 120)
  pygame.draw.polygon(SCREEN, ribbon, [(cx-13,cy-28),(cx-2,cy-28),(cx-7,cy-4)])
  pygame.draw.polygon(SCREEN, ribbon, [(cx+13,cy-28),(cx+2,cy-28),(cx+7,cy-4)])
  pygame.draw.circle(SCREEN, metal, (cx,cy+6), 19)
  pygame.draw.circle(SCREEN, (255,235,185) if done else (210,205,200), (cx,cy+6), 13)
  ink = (103,71,25) if done else (88,84,80)
  if key.startswith('win:'):
    pygame.draw.polygon(SCREEN, ink, [(cx,cy-4),(cx+6,cy+8),(cx,cy+5),(cx-6,cy+8)])
  elif key.startswith('streak:'):
    pygame.draw.polygon(SCREEN, ink, [(cx-4,cy-2),(cx+2,cy-2),(cx-1,cy+5),(cx+5,cy+5),(cx-4,cy+15),(cx-1,cy+7),(cx-6,cy+7)])
  elif key.startswith('game:morris'):
    pygame.draw.rect(SCREEN, ink, (cx-8, cy-3, 16, 16), 2)
    pygame.draw.line(SCREEN, ink, (cx-8, cy+5), (cx+8, cy+5), 2)
    pygame.draw.line(SCREEN, ink, (cx, cy-3), (cx, cy+13), 2)
  elif key.startswith('game:c4'):
    pygame.draw.rect(SCREEN, ink, (cx-8, cy-4, 16, 16), 2, border_radius=2)
    for dx in (-4,0,4):
      pygame.draw.circle(SCREEN, ink, (cx+dx, cy+4), 1)
  elif key.startswith('game:chess') or key.startswith('game:shogi'):
    pygame.draw.rect(SCREEN, ink, (cx-5, cy+4, 10, 8), border_radius=2)
    pygame.draw.circle(SCREEN, ink, (cx, cy-2), 4)
  elif key.startswith('game:go'):
    pygame.draw.circle(SCREEN, ink, (cx-4, cy+3), 4, 1)
    pygame.draw.circle(SCREEN, ink, (cx+4, cy+9), 4)
  elif key == 'wins25':
    pygame.draw.polygon(SCREEN, ink, [(cx-9,cy+1),(cx-4,cy-6),(cx,cy-1),(cx+4,cy-6),(cx+9,cy+1),(cx+6,cy+11),(cx-6,cy+11)])
  elif key == 'clean10':
    pygame.draw.circle(SCREEN, ink, (cx-3,cy+3), 2)
    pygame.draw.circle(SCREEN, ink, (cx+3,cy+9), 2)
    pygame.draw.line(SCREEN, ink, (cx-4,cy+11), (cx+7,cy-1), 2)
  else:
    pygame.draw.circle(SCREEN, ink, (cx, cy+6), 2)
    pygame.draw.arc(SCREEN, ink, (cx-7, cy-2, 14, 12), math.pi, 2*math.pi, 2)


# ---------------------------------------------------------------
# DINO RUN: SAVANNA ADVENTURE — arcade, 60 passos físics/segon
# ---------------------------------------------------------------
DINO_GROUND=550
DINO_X=125
DINO_STEP=1/60
DINO_HAZARDS={
 'cactus':(26,57), 'double_cactus':(56,64), 'rock':(43,28),
 'barrel':(34,34), 'bird':(56,25), 'jeep':(96,49),
 'orb':(25,25), 'log':(68,26), 'highbird':(55,25),
}
DINO_LABELS={'cactus':'Cactus','double_cactus':'Grup de cactus','rock':'Roca',
 'barrel':'Bidó rodolant','bird':'Ocell baix','jeep':'Jeep','orb':'Esfera rebotant',
 'log':'Tronc caigut','highbird':'Ocell alt'}
DINO_STAGES=(('Sabana',(247,207,140),(254,238,190),(182,127,80),(132,117,76),(212,166,92),(130,85,53)),
 ('Canyó',(211,133,116),(255,202,149),(157,91,83),(188,113,79),(201,132,77),(120,72,53)),
 ('Nit estrellada',(30,47,76),(91,117,151),(63,78,112),(78,94,119),(128,119,106),(65,65,83)))
_DINO_SKY={}

def dino_rect(h):
  return pygame.Rect(round(h['x']),round(h['y']),h['w'],h['h'])

class DinoRun:
  def __init__(self):
    self.version=3
    self.ground=DINO_GROUND; self.y=float(self.ground); self.vy=0.
    self.gravity=.83; self.jump_force=-15.6; self.jumps=0
    self.hazards=[]; self.pickups=[]; self.coins=0; self.score=0
    self.speed=5.8; self.spawn_cd=65; self.move_count=0; self.seconds=0.
    self.distance=0.; self.accum=0.; self.waves=0; self.warning=0
    self.shield=False; self.magnet=0; self.invuln=0; self.duck=False; self.duck_timer=0
    self.started=False; self.paused=False; self.winner=None; self.draw=False
    self.last_move=None; self.stack=[]; self.hit=''; self.cleared=0; self.rewarded=False
    self.last_kind=''; self.notice=''; self.notice_timer=0
    self.platforms=[]; self.upper_entries=0; self.upper_frames=0; self.high_cleared=0
    self.caves=[]; self.cave_runs=0

  def migrate(self):
    # Les partides de versions anteriors conserven el temps i el rècord.
    if self.version!=3 or 'obstacles' in self.__dict__:
      self.hazards=[]; self.pickups=[]; self.warning=0; self.spawn_cd=70
      self.y=float(DINO_GROUND); self.ground=DINO_GROUND; self.vy=0.; self.jumps=0
      self.__dict__.pop('obstacles',None)
    self.version=3; self.started=self.started or self.move_count>0; self.paused=True; self.accum=0.; self.duck=False; self.duck_timer=0
    self.score=self.move_count//6+self.coins*20
    self.caves=getattr(self,'caves',[]); self.cave_runs=getattr(self,'cave_runs',0)

  def crouching(self):
    return (self.duck or self.duck_timer>0) and self.y>=self.ground-.5

  def player_rect(self):
    h=29 if self.crouching() else 57
    return pygame.Rect(DINO_X,round(self.y)-h,54,h)

  def jump(self):
    if self.winner or self.paused: return
    self.started=True; self.duck=False; self.duck_timer=0
    if self.jumps==0 and self.vy==0:
      p=self.spring_at_player()
      if p is not None and abs(self.y-self.ground)<.5:
        self.launch_spring(p)
      else:
        self.vy=self.jump_force; self.jumps=1

  def spring_at_player(self):
    for p in self.platforms:
      if 'spring_offset' not in p or p.get('spring_used'): continue
      sx=p['x']-p['spring_offset']
      if sx<=DINO_X+27<=sx+p['spring_w']: return p
    return None

  def launch_spring(self,p):
    p['spring_used']=True; self.vy=-24.; self.jumps=1
    self.notice='Trampolí!'; self.notice_timer=65
    self.emit(DINO_X+27,self.ground-4,(244,98,70),15)

  def duck_action(self,touch=False):
    if self.winner or self.paused: return
    self.started=True
    if touch: self.duck_timer=55
    else: self.duck=True
    if self.y<self.ground-1: self.vy=max(self.vy,10.)

  def toggle_pause(self):
    if self.winner: return
    self.paused=not self.paused; self.duck=False; self.duck_timer=0; self.accum=0.

  def reward(self):
    return int(self.seconds//5)+self.coins//3

  def spawn(self):
    choices=['cactus','rock','barrel','log']
    if self.seconds>=8: choices+=['double_cactus','bird','highbird']
    if self.seconds>=16: choices+=['jeep','orb']
    choices=[k for k in choices if k!=self.last_kind] or choices
    kind=random.choice(choices); self.last_kind=kind; self.waves+=1
    w,h=DINO_HAZARDS[kind]; y=self.ground-h
    if kind=='bird': y=self.ground-37
    if kind=='highbird': y=self.ground-150
    if kind=='orb':
      self.warning=55; x=-w-16; vx=7.5
    else:
      x=WIDTH+12; vx=-self.speed*(1.06 if kind in ('bird','jeep','highbird') else 1)
    self.hazards.append({'type':kind,'x':float(x),'y':float(y),'w':w,'h':h,'vx':vx,'warn':self.warning if kind=='orb' else 0})
    # Monedes a l'aire per suggerir el salt; a terra per als ocells alts.
    if kind!='orb':
      yy=self.ground-(17 if kind=='highbird' else 112)
      for i in range(3): self.pickups.append({'kind':'coin','x':float(WIDTH-12+i*32),'y':float(yy-(0 if kind in ('bird','highbird') else (12 if i==1 else 0)))})
    if self.waves%5==0:
      self.pickups.append({'kind':'shield' if self.waves%10==5 else 'magnet','x':float(WIDTH+155),'y':float(self.ground-30)})

  def step(self):
    self.move_count+=1; self.seconds=self.move_count/60.; meters=self.distance/18.; self.speed=5.8+min(8.4,meters*.018+self.seconds*.06)
    self.distance+=self.speed; self.warning=max(0,self.warning-1)
    self.duck_timer=max(0,self.duck_timer-1); self.invuln=max(0,self.invuln-1); self.magnet=max(0,self.magnet-1); self.notice_timer=max(0,self.notice_timer-1)
    # Plataformes unidireccionals: es travessen de baix cap amunt,
    # i només s'hi aterra quan els peus creuen la superfície en caure.
    # No es generen obstacles nous fins a deixar enrere el tram doble o el túnel.
    if not self.platforms and not self.caves and not any(not h.get('passed',False) for h in self.hazards):
      self.spawn_cd-=1
      if self.spawn_cd<=0:
        self.spawn(); self.spawn_cd=max(18,49-int(self.seconds*.35))
    for p in self.platforms:
      p['speed']=self.speed
      p['x']-=self.speed
    for c in self.caves:
      c['x']-=self.speed
    for h in self.hazards:
      if h.get('lane') in ('upper','lower'): h['vx']=-self.speed
    self.platforms=[p for p in self.platforms if p['x']+p['w']>DINO_X-20]
    self.caves=[c for c in self.caves if c['x']+c['w']>-60]
    old_y=self.y
    self.vy+=self.gravity; self.y+=self.vy
    floor=self.ground
    if self.vy>=0:
      for p in self.platforms:
        if p['x']<=DINO_X+27<p['x']+p['w'] and old_y<=p['y']+.1 and self.y>=p['y']:
          floor=min(floor,p['y'])
    if self.y>=floor:
      if floor<self.ground and old_y<floor-.5:
        for p in self.platforms:
          if p['y']==floor and p['x']<=DINO_X+27<p['x']+p['w'] and not p.get('visited'):
            p['visited']=True; self.upper_entries+=1; self.notice='Carril superior!'; self.notice_timer=85
      self.y=float(floor); self.vy=0.; self.jumps=0
      if floor<self.ground: self.upper_frames+=1
      elif old_y<self.ground-.5:
        pad=self.spring_at_player()
        if pad is not None: self.launch_spring(pad)
    # A fall from a bridge is not a new jump opportunity.
    if self.vy!=0 and self.jumps==0: self.jumps=1
    pr=self.player_rect().inflate(-12,-8)
    for h in self.hazards[:]:
      if h['warn']>0: h['warn']-=1; continue
      h['x']+=h['vx']
      if h['type']=='orb': h['y']=self.ground-h['h']-abs(math.sin(self.move_count*.12))*7
      elif h['type']=='barrel': h['y']=self.ground-h['h']-abs(math.sin(self.move_count*.09))*3
      hr=dino_rect(h).inflate(-5,-5)
      if not h.get('passed',False) and pr.colliderect(hr) and not self.invuln:
        if self.shield:
          self.shield=False; self.invuln=75; self.notice='Escut utilitzat!'; self.notice_timer=90
          self.hazards.remove(h); continue
        self.hit=DINO_LABELS[h['type']]; self.winner=True; break
      if not h.get('passed',False) and ((h['vx']<0 and h['x']+h['w']<DINO_X-16) or (h['vx']>0 and h['x']>DINO_X+72)):
        self.cleared+=1; h['passed']=True
        if h['type'] in ('tall_spire','thorn_wall'): self.high_cleared+=1
      if (h['vx']<0 and h['x']+h['w']<-35) or (h['vx']>0 and h['x']>WIDTH+35): self.hazards.remove(h)
    for p in self.pickups[:]:
      p['x']-=self.speed
      if self.magnet and p['kind']=='coin' and abs(p['x']-pr.centerx)<115:
        p['x']+=(pr.centerx-p['x'])*.15; p['y']+=(pr.centery-p['y'])*.18
      if pr.inflate(14,14).colliderect(pygame.Rect(round(p['x'])-11,round(p['y'])-11,22,22)):
        if p['kind']=='coin': self.coins+=1
        elif p['kind']=='shield': self.shield=True; self.notice='Escut activat'; self.notice_timer=90
        else: self.magnet=480; self.notice='Imant · 8 segons'; self.notice_timer=90
        self.pickups.remove(p)
      elif p['x']<-30: self.pickups.remove(p)
    self.score=self.move_count//6+self.coins*20

  def update(self,dt=DINO_STEP):
    if self.winner or not self.started or self.paused: return
    self.accum+=min(.15,max(0.,dt))
    while self.accum+1e-9>=DINO_STEP and not self.winner:
      self.accum-=DINO_STEP; self.step()


def dino_mix(a,b,t): return tuple(round(x+(y-x)*t) for x,y in zip(a,b))

def dino_stage(g):
  n=int(g.seconds//25)%len(DINO_STAGES); a=DINO_STAGES[n]; b=DINO_STAGES[(n+1)%len(DINO_STAGES)]
  t=round(max(0.,min(1.,(g.seconds%25-21)/4))*12)/12
  return (a[0],*(dino_mix(x,y,t) for x,y in zip(a[1:],b[1:])))

def dino_sky(top,bottom):
  key=(top,bottom)
  if key not in _DINO_SKY:
    if len(_DINO_SKY)>14: _DINO_SKY.clear()
    s=pygame.Surface((WIDTH,HEIGHT))
    for y in range(HEIGHT): pygame.draw.line(s,dino_mix(top,bottom,min(1.,y/470)),(0,y),(WIDTH,y))
    _DINO_SKY[key]=s
  return _DINO_SKY[key]

def dino_ridge(g,col,base,amp,rate,seed):
  # Perfil continu: una capa llunyana i una de propera es mouen a velocitats diferents.
  shift=g.distance*rate; pts=[(0,HEIGHT)]
  for x in range(0,WIDTH+20,16):
    q=(x+shift)/130.; y=base+amp*(.55*math.sin(q+seed)+.32*math.sin(q*2.3+seed)+.13*math.cos(q*4.1))
    pts.append((x,round(y)))
  pts.append((WIDTH+20,HEIGHT)); pygame.draw.polygon(SCREEN,col,pts)

def dino_tree(x,y,col,leaf):
  x=int(x); pygame.draw.polygon(SCREEN,col,[(x-4,y),(x+4,y),(x+2,y-40),(x-3,y-40)])
  for dx,dy in ((-25,-39),(0,-54),(22,-41)):
    pygame.draw.line(SCREEN,col,(x,y-23),(x+dx,y+dy),3)
    pygame.draw.ellipse(SCREEN,leaf,(x+dx-23,y+dy-11,46,19))

def dino_landscape(g):
  name,top,bottom,far,near,sand,ink=dino_stage(g)
  if SAVE['backgrounds'].get('dino','auto')=='auto':
    SCREEN.blit(dino_sky(top,bottom),(0,0))
    premium_dino_horizon(g,name)
    night=name=='Nit estrellada'; sun=(231,239,249) if night else (255,235,153)
    pygame.draw.circle(SCREEN,sun,(561,166),37)
    if night:
      for i in range(35):
        x=(i*107+33)%WIDTH; y=100+(i*71)%225
        pygame.draw.circle(SCREEN,(226,229,219),(x,y),1+i%2)
    else:
      for i in range(4):
        x=int((i*227+65-g.distance*.045)%940)-105; y=150+(i*41)%120
        for dx,dy,w,h in ((0,8,98,18),(20,0,51,27),(57,5,42,23)):
          pygame.draw.ellipse(SCREEN,dino_mix(bottom,(255,255,255),.55),(x+dx,y+dy,w,h))
    dino_ridge(g,far,354,74,.10,1.4); dino_ridge(g,near,437,52,.24,3.5)
    for i in range(5):
      x=(i*189-g.distance*.34)%945-65; dino_tree(x,497,ink,dino_mix(near,ink,.4))
    dino_ridge(g,sand,510,20,.55,2.2)
  pygame.draw.rect(SCREEN,sand,(0,g.ground,WIDTH,HEIGHT-g.ground))
  pygame.draw.rect(SCREEN,dino_mix(sand,ink,.19),(0,g.ground+3,WIDTH,30))
  pygame.draw.line(SCREEN,ink,(0,g.ground),(WIDTH,g.ground),3)
  for i in range(24):
    x=int((i*43-g.distance)%1032)-10; y=g.ground+10+(i*29)%63
    pygame.draw.line(SCREEN,dino_mix(sand,ink,.33),(x,y),(x+7+i%8,y),2)
  return name

# Sprites dibuixats amb píxel art i paleta limitada, sense fitxers externs.
_DINO_SPRITES={}
def dino_sprite(pose,phase):
  key=(pose,phase)
  if key in _DINO_SPRITES: return _DINO_SPRITES[key]
  s=pygame.Surface((42,34),pygame.SRCALPHA); outline=(36,53,48); skin=(72,126,92); light=(123,168,104); belly=(214,202,134); dark=(48,86,69)
  if pose=='duck':
    poly=[(2,11),(9,15),(15,13),(24,14),(30,10),(39,10),(41,13),(41,18),(32,18),(28,22),(23,24),(15,24),(11,21),(6,17),(1,16)]
    pygame.draw.polygon(s,outline,poly); pygame.draw.polygon(s,skin,[(4,13),(15,16),(25,16),(31,12),(39,12),(39,16),(30,17),(27,21),(17,22),(12,19)])
    pygame.draw.rect(s,belly,(19,20,9,3)); pygame.draw.rect(s,outline,(33,12,2,2)); pygame.draw.rect(s,(245,240,210),(34,12,1,1))
    for i,x in enumerate((15,25)):
      dx=3 if (phase+i)%2==0 else -2
      pygame.draw.line(s,outline,(x,22),(x+dx,29),4); pygame.draw.rect(s,outline,(x+dx-1,28,6,3))
  else:
    poly=[(1,15),(8,18),(12,19),(16,16),(20,10),(23,3),(27,1),(37,1),(40,4),(40,12),(34,12),(34,15),(28,16),(27,23),(22,27),(14,26),(10,23),(5,21)]
    pygame.draw.polygon(s,outline,poly)
    pygame.draw.polygon(s,skin,[(4,17),(13,21),(18,17),(22,10),(25,4),(29,3),(36,3),(38,5),(38,10),(32,10),(32,14),(26,14),(25,22),(21,25),(15,24),(11,21)])
    pygame.draw.polygon(s,light,[(16,20),(22,13),(25,5),(30,3),(35,3),(30,6),(26,13),(23,19)])
    pygame.draw.polygon(s,belly,[(26,15),(25,22),(21,25),(18,24),(22,19)])
    pygame.draw.rect(s,outline,(32,5,3,3)); pygame.draw.rect(s,(255,250,220),(33,5,1,1))
    pygame.draw.line(s,outline,(34,10),(38,10),1); pygame.draw.line(s,dark,(24,17),(30,20),2); pygame.draw.line(s,outline,(30,20),(32,18),2)
    for i,x in enumerate((16,23)):
      dx=3 if (phase+i)%2==0 else -3
      if pose=='jump': dx=-4 if i==0 else 3
      yy=29 if pose=='jump' else 32
      pygame.draw.line(s,outline,(x,24),(x+dx,yy),4); pygame.draw.rect(s,outline,(x+dx-1,yy-1,6,3)); pygame.draw.line(s,skin,(x,25),(x+dx,yy-2),2)
    for x,y in ((15,21),(19,18),(28,8)): pygame.draw.rect(s,dark,(x,y,2,2))
  _DINO_SPRITES[key]=s; return s

def dino_draw_player(g):
  r=g.player_rect(); x=r.centerx; ground=g.ground
  shade=pygame.Surface((92,18),pygame.SRCALPHA); pygame.draw.ellipse(shade,(44,36,26,75),shade.get_rect()); SCREEN.blit(shade,(x-46,ground-5))
  if g.invuln and g.move_count//5%2: return
  pose='duck' if g.crouching() else 'jump' if g.y<g.ground-1 else 'run'
  phase=(g.move_count//6)%2 if g.started and not g.paused else 0
  img=dino_sprite(pose,phase)
  if pose=='duck': img=img.subsurface((0,9,42,23)); size=(76,36)
  else: size=(76,64)
  img=pygame.transform.scale(img,size); SCREEN.blit(img,img.get_rect(midbottom=(r.centerx,round(g.y)+2)))
  if g.shield:
    pygame.draw.ellipse(SCREEN,(65,203,221),r.inflate(22,18),3)
  if g.started and not g.paused and pose=='run':
    for i in range(3):
      dx=(g.move_count*3+i*15)%40
      pygame.draw.circle(SCREEN,(226,195,143),(r.x-5-dx,ground-3-i*3),max(1,4-dx//13))

_DINO_TRAP_ART={}

def dino_trap_art(kind,w,h):
  key=(kind,w,h)
  if key in _DINO_TRAP_ART: return _DINO_TRAP_ART[key]
  surf=pygame.Surface((w,h),pygame.SRCALPHA)
  def pt(x,y): return (round(x*(w-1)/100),round(y*(h-1)/100))
  def poly(col,points): pygame.draw.polygon(surf,col,[pt(*p) for p in points])
  def line(col,points,width=1): pygame.draw.lines(surf,col,False,[pt(*p) for p in points],width)
  def box(col,x,y,ww,hh,radius=0):
    a,b=pt(x,y); c,d=pt(x+ww,y+hh)
    pygame.draw.rect(surf,col,(a,b,max(1,c-a),max(1,d-b)),border_radius=radius)
  if kind=='iron':
    # Facetes metàl·liques, reflexos d'acer i base reblada.
    poly((32,43,52),[(0,100),(0,19),(10,10),(50,0),(90,10),(100,19),(100,100)])
    poly((111,132,146),[(5,94),(5,21),(50,3),(50,94)])
    poly((210,227,232),[(5,21),(50,3),(30,22),(30,92),(5,94)])
    poly((66,86,101),[(50,3),(95,21),(95,94),(50,94)])
    poly((145,165,177),[(50,3),(72,23),(72,90),(50,94)])
    line((244,249,247),[(10,23),(49,5),(49,89)],max(1,w//19))
    for yy in (34,62,80):
      line((81,105,119),[(8,yy),(29,yy+2),(43,yy-1)],1)
    box((40,50,57),0,90,100,10,2)
    box((130,146,151),4,91,92,3,1)
    for xx in (15,85): pygame.draw.circle(surf,(222,224,214),pt(xx,96),max(1,w//16))
  else:
    # Saguaro: braços curvats, costelles, llum i petites arèoles.
    edge=(24,65,45); dark=(36,91,57); base=(62,137,73); light=(118,185,102); lime=(174,214,137)
    giant=kind=='giant'; thick=max(4,w//3)
    def arm(points):
      ps=[pt(*p) for p in points]
      pygame.draw.lines(surf,edge,False,ps,thick)
      for q in ps: pygame.draw.circle(surf,edge,q,thick//2)
      inner=max(2,thick-4)
      pygame.draw.lines(surf,base,False,ps,inner)
      for q in ps: pygame.draw.circle(surf,base,q,inner//2)
      pygame.draw.lines(surf,light,False,[(x-1,y) for x,y in ps],max(1,w//25))
    arm([(43,58),(19,58),(15,50),(15,30 if giant else 37)])
    arm([(57,74),(80,74),(85,66),(85,45 if giant else 44)])
    if giant: arm([(45,30),(23,30),(17,23),(17,13)])
    box(edge,30,0,40,100,max(2,w//6))
    box(dark,34,2,32,98,max(2,w//8))
    box(base,36,2,24,98,max(2,w//9))
    line(light,[(40,6),(40,97)],max(1,w//12))
    line(lime,[(47,8),(47,95)],1)
    line(dark,[(59,6),(59,98)],1)
    for yy in range(10,96,9 if giant else 15):
      for xx,direction in ((34,-1),(65,1)):
        line((207,219,164),[(xx,yy),(xx+direction*7,yy-3)],1)
        pygame.draw.circle(surf,lime,pt(xx,yy),1)
    if giant:
      for yy in (17,41,65,86): line((33,84,49),[(45,yy),(56,yy+1)],2)
    if not giant and w>=24:
      for xx,yy in ((43,4),(53,2),(61,5)): pygame.draw.circle(surf,(232,137,100),pt(xx,yy),2)
      pygame.draw.circle(surf,(251,211,122),pt(52,5),1)
  _DINO_TRAP_ART[key]=surf
  return surf

def dino_cactus(r):
  SCREEN.blit(dino_trap_art('cactus',r.w,r.h),r.topleft)


def dino_draw_hazard(h,g):
  if h['warn']>0: return
  r=dino_rect(h); k=h['type']; edge=(67,52,47)
  if k=='cactus': dino_cactus(r)
  elif k=='double_cactus':
    dino_cactus(pygame.Rect(r.x,r.y+12,27,r.h-12)); dino_cactus(pygame.Rect(r.x+28,r.y,28,r.h))
  elif k=='rock':
    pts=[(r.x,r.bottom-1),(r.x+6,r.y+9),(r.x+22,r.y),(r.right-6,r.y+6),(r.right,r.bottom-2)]; pygame.draw.polygon(SCREEN,(112,116,110),pts); pygame.draw.polygon(SCREEN,edge,pts,2); pygame.draw.polygon(SCREEN,(165,163,143),[pts[1],pts[2],pts[3],(r.centerx,r.y+14)])
  elif k in ('barrel','orb'):
    pygame.draw.ellipse(SCREEN,edge,r); pygame.draw.ellipse(SCREEN,(182,123,65) if k=='barrel' else (207,146,65),r.inflate(-4,-4))
    a=g.move_count*.20; p=(r.centerx+int(math.cos(a)*r.w*.32),r.centery+int(math.sin(a)*r.h*.32)); q=(2*r.centerx-p[0],2*r.centery-p[1]); pygame.draw.line(SCREEN,(245,202,123),p,q,3)
    if k=='barrel': pygame.draw.ellipse(SCREEN,(102,92,76),r.inflate(-10,-10),2)
  elif k=='log':
    pygame.draw.rect(SCREEN,edge,r,border_radius=10); pygame.draw.rect(SCREEN,(145,96,55),r.inflate(-4,-4),border_radius=8)
    pygame.draw.ellipse(SCREEN,(221,174,109),(r.right-20,r.y+2,18,r.h-4)); pygame.draw.ellipse(SCREEN,(136,90,57),(r.right-16,r.y+6,10,r.h-12),2)
    for yy in (r.y+7,r.y+14): pygame.draw.line(SCREEN,(90,60,43),(r.x+8,yy),(r.right-24,yy),2)
  elif k in ('bird','highbird'):
    x,y=r.center; flap=7 if g.move_count//6%2 else -7
    pygame.draw.polygon(SCREEN,(68,65,64),[(r.x,y),(x-9,y-3),(x+6,y),(r.right,y-2),(x+18,y+7),(x-9,y+7)])
    pygame.draw.polygon(SCREEN,(105,105,99),[(x-4,y),(x+7,y+flap),(r.right-2,y+flap*2),(x+14,y+3)])
    pygame.draw.circle(SCREEN,(68,65,64),(r.x+6,y-4),7); pygame.draw.polygon(SCREEN,(214,158,79),[(r.x+2,y-4),(r.x-6,y),(r.x+3,y+2)]); pygame.draw.circle(SCREEN,(255,232,170),(r.x+5,y-6),1)
  elif k=='jeep':
    pygame.draw.rect(SCREEN,(58,57,48),(r.x+2,r.bottom-19,r.w-4,15),border_radius=5)
    pygame.draw.polygon(SCREEN,(105,122,78),[(r.x,r.y+19),(r.x+25,r.y+19),(r.x+36,r.y+1),(r.x+72,r.y+1),(r.x+85,r.y+19),(r.right-2,r.y+19),(r.right-2,r.bottom-9),(r.x,r.bottom-9)])
    pygame.draw.polygon(SCREEN,(185,212,205),[(r.x+38,r.y+5),(r.x+54,r.y+5),(r.x+54,r.y+19),(r.x+29,r.y+19)]); pygame.draw.rect(SCREEN,(185,212,205),(r.x+59,r.y+5,12,14),border_radius=2)
    pygame.draw.line(SCREEN,(50,71,56),(r.x+26,r.y+22),(r.right-7,r.y+22),2); pygame.draw.rect(SCREEN,(255,230,153),(r.x+3,r.y+24,9,6),border_radius=2)
    for x in (r.x+19,r.right-20): pygame.draw.circle(SCREEN,(42,47,45),(x,r.bottom-10),10); pygame.draw.circle(SCREEN,(139,147,131),(x,r.bottom-10),5)

def dino_draw_pickup(p,g):
  x,y=round(p['x']),round(p['y']); k=p['kind']; y+=round(math.sin(g.move_count*.12+x*.05)*3)
  if k=='coin':
    w=6+round(abs(math.sin(g.move_count*.12))*13); rr=pygame.Rect(x-w//2,y-11,w,22)
    pygame.draw.ellipse(SCREEN,(143,94,28),rr); pygame.draw.ellipse(SCREEN,(255,205,66),rr.inflate(-3,-3)); pygame.draw.ellipse(SCREEN,(255,240,166),rr.inflate(-6,-7),1)
  else:
    pygame.draw.circle(SCREEN,(38,72,87),(x,y),13); pygame.draw.circle(SCREEN,(115,232,221),(x,y),11,2)
    if k=='shield': pygame.draw.polygon(SCREEN,(117,225,239),[(x-6,y-6),(x+6,y-6),(x+6,y+2),(x,y+8),(x-6,y+2)])
    else:
      pygame.draw.arc(SCREEN,(255,175,90),(x-7,y-7,14,14),math.pi,2*math.pi,4); pygame.draw.rect(SCREEN,(255,175,90),(x-7,y-5,4,8)); pygame.draw.rect(SCREEN,(255,175,90),(x+3,y-5,4,8))

def dino_text(txt,center,font=SMALL,col=(236,243,230)):
  t=font.render(txt,True,col); SCREEN.blit(t,t.get_rect(center=center))

def dino_control_rects():
  return [('menu',pygame.Rect(18,685,95,47)),('restart',pygame.Rect(121,685,103,47)),('save',pygame.Rect(232,685,85,47)),('pause',pygame.Rect(325,685,91,47)),('duck',pygame.Rect(424,685,116,47)),('jump',pygame.Rect(548,685,134,47))]

def draw_dino(app):
  g=app.game; draw_background('dino'); stage=dino_landscape(g)
  for p in g.pickups: dino_draw_pickup(p,g)
  for h in g.hazards: dino_draw_hazard(h,g)
  dino_draw_player(g)
  # HUD i controls de contrast alt, independents del fons equipat.
  pygame.draw.rect(SCREEN,(28,45,43),(14,14,672,85),border_radius=16)
  dino_text('DINO RUN',(113,37),TITLE_FONT,(248,221,137)); dino_text(stage,(113,68))
  for x,label,value in ((283,'PUNTS',str(g.score)),(397,'TEMPS',f'{g.seconds:.1f}s'),(500,'MONEDES',str(g.coins)),(612,'RÈCORD',str(max(g.score,SAVE.get('dino_best',0))))):
    dino_text(label,(x,35),SMALL,(171,199,186)); dino_text(value,(x,65),TITLE_FONT)
  pygame.draw.rect(SCREEN,(32,48,43),(18,112,664,39),border_radius=10)
  dino_text(f"Nivell {1+int(g.seconds//15)} · velocitat {g.speed/5.8:.1f}x",(157,131))
  dino_text(('Escut actiu' if g.shield else 'Sense escut')+(' · Imant '+str((g.magnet+59)//60)+'s' if g.magnet else ''),(511,131))
  if g.warning:
    pygame.draw.rect(SCREEN,(101,62,31),(18,171,275,46),border_radius=12); dino_text('! Obstacles per l’esquerra',(155,194),FONT,(255,230,165))
  if g.notice_timer: dino_text(g.notice,(350,175),FONT,(30,74,58) if stage!='Nit estrellada' else (249,240,204))
  pygame.draw.rect(SCREEN,(28,45,43),(0,625,WIDTH,125))
  dino_text('ESPAI / ↑ salt  ·  P pausa',(350,645),SMALL)
  dino_text(f'+{g.reward()} punts de botiga en acabar · esquiva obstacles i recull monedes',(350,667),SMALL,(237,203,117))
  labels={'menu':'Menú','restart':'Reinicia','save':'Desa','pause':'Continua' if g.paused else 'Pausa','duck':'↓ Ajupir','jump':'↑ Saltar'}
  for k,r in dino_control_rects():
    on=r.collidepoint(mouse_pos()); col=(231,196,111) if k in ('jump','duck') else (61,87,76)
    if on: col=dino_mix(col,(255,255,255),.19)
    pygame.draw.rect(SCREEN,col,r,border_radius=10); dino_text(labels[k],r.center,SMALL,(31,47,41) if k in ('jump','duck') else (241,244,230))
  if not g.winner and (g.paused or not g.started):
    pygame.draw.rect(SCREEN,(28,45,43),(87,267,526,133),border_radius=20); pygame.draw.rect(SCREEN,(235,196,111),(87,267,526,133),2,border_radius=20)
    dino_text('PARTIDA EN PAUSA' if g.paused else 'SAVANNA ADVENTURE',(350,305),TITLE_FONT,(248,221,137))
    dino_text('Prem P o toca Continua' if g.paused else 'Prem ESPAI o toca Saltar per començar',(350,348),FONT)
    dino_text('El temps només compta mentre jugues.',(350,378),SMALL,(175,201,185))

def process_dino(app,events):
  g=app.game
  for ev in events:
    if ev.type==getattr(pygame,'WINDOWFOCUSLOST',-999):
      if g.started and not g.winner: g.paused=True; g.accum=0.; g.duck=False; g.duck_timer=0
    elif ev.type==pygame.KEYUP and ev.key in (pygame.K_DOWN,pygame.K_s): g.duck=False
    elif ev.type==pygame.KEYDOWN:
      k=ev.key
      if k in (pygame.K_ESCAPE,pygame.K_m): app.leave(); return
      if k==pygame.K_r: app.restart(); return
      if g.winner: continue
      if k==pygame.K_p: g.toggle_pause()
      elif k in (pygame.K_SPACE,pygame.K_UP,pygame.K_w):
        if g.paused: g.toggle_pause()
        else: g.jump()
      elif k in (pygame.K_DOWN,pygame.K_s): g.duck_action()
    elif ev.type==pygame.MOUSEBUTTONDOWN and ev.button==1:
      if app.result:
        _,again,menu=result_buttons()
        if again.collidepoint(ev.pos): app.restart(); return
        if menu.collidepoint(ev.pos): app.leave(); return
        continue
      action=next((k for k,r in dino_control_rects() if r.collidepoint(ev.pos)),None)
      if action=='menu': app.leave(); return
      if action=='restart': app.restart(); return
      if action=='save' and not g.winner:
        g.paused=True; g.accum=0.; app.press('save'); return
      if action=='pause': g.toggle_pause()
      elif action=='duck': g.duck_action(True)
      elif action=='jump' or (action is None and 155<=ev.pos[1]<625):
        if g.paused: g.toggle_pause()
        else: g.jump()


# Fons independents dels taulers# Fons independents dels taulers i les fitxes. Els patrons es calculen una vegada.
ACTIVE_BACKGROUND = "menu"
FRAME_COLOR = (213,226,233)
_BROWSER_FRAME = None
_FRAME_SURFACE = None
_FRAME_TILE = None
_FRAME_TILE_KEY = None
_BACKGROUND_CACHE = SurfaceCache(48, 48 * 1024 * 1024)
_BG_IMAGE_CACHE = SurfaceCache(12, 24 * 1024 * 1024)

def background_selector_rects():
  return pygame.Rect(222,61,34,32), pygame.Rect(444,61,34,32)

def background_palette(target, key=None):
  key = key if key is not None else SAVE["backgrounds"].get(target,"auto")
  if key == "auto" or key not in BACKGROUND_THEMES:
    return BACKGROUND_DEFAULTS.get(target,BACKGROUND_DEFAULTS["menu"])
  item=BACKGROUND_THEMES[key]
  return (*item["palette"],item["motif"])



def load_background_photo(filename):
  if not filename: return None
  if filename in _BG_IMAGE_CACHE: return _BG_IMAGE_CACHE[filename]
  image=None
  for root in (os.path.dirname(os.path.abspath(__file__)),os.getcwd()):
    try:
      path=os.path.join(root,'assets','backgrounds',filename)
      if os.path.isfile(path): image=pygame.image.load(path).convert(); break
    except Exception: pass
  if image is None:
    try:
      from ratlla_legacy_landscapes import _SHOP_LANDSCAPES
      size,data=_SHOP_LANDSCAPES[filename]
      image=pygame.image.fromstring(zlib.decompress(base64.b64decode(data)),size,'RGB').convert()
    except Exception: pass
  _BG_IMAGE_CACHE[filename]=image
  return image

def background_surface(target, key=None, size=(WIDTH,HEIGHT)):
  key=key if key is not None else SAVE["backgrounds"].get(target,"auto")
  ck=(target,key,size)
  if ck in _BACKGROUND_CACHE: return _BACKGROUND_CACHE[ck]
  top,bottom,accent,motif=background_palette(target,key)
  w,h=size; surf=pygame.Surface(size)
  for y in range(h):
    k=y/max(1,h-1)
    pygame.draw.line(surf,tuple(round(a+(b-a)*k) for a,b in zip(top,bottom)),(0,y),(w,y))
  item = BACKGROUND_THEMES.get(key, {}) if key in BACKGROUND_THEMES else {}
  if item.get("image"):
    photo = load_background_photo(item.get("image"))
    if photo is not None:
      iw, ih = photo.get_size()
      scale = max(w / max(1, iw), h / max(1, ih))
      pw, ph = max(1, round(iw * scale)), max(1, round(ih * scale))
      photo = pygame.transform.smoothscale(photo, (pw, ph))
      surf.blit(photo, ((w - pw) // 2, (h - ph) // 2))
      if target == SHOP_BG_TARGET and size[0] <= 600 and size[1] <= 300:
        _BACKGROUND_CACHE[ck]=surf
        return surf
      tint = pygame.Surface(size, pygame.SRCALPHA)
      tint.fill((*top, 58))
      surf.blit(tint, (0, 0))
      haze = pygame.Surface(size, pygame.SRCALPHA)
      for yy in range(h):
        kk = yy / max(1, h - 1)
        col = tuple(round(a + (b - a) * kk) for a, b in zip(top, bottom))
        pygame.draw.line(haze, (*col, 28), (0, yy), (w, yy))
      surf.blit(haze, (0, 0))
      vign = pygame.Surface(size, pygame.SRCALPHA)
      pygame.draw.rect(vign, (0, 0, 0, 26), (0, 0, w, h), 0, border_radius=1)
      pygame.draw.rect(vign, (255, 255, 255, 16), (10, 10, w - 20, h - 20), 2, border_radius=16)
      surf.blit(vign, (0, 0))
  layer=pygame.Surface(size,pygame.SRCALPHA)
  c=(*accent,38)
  step=max(12,w//14)
  if motif=="ratlla":
    # Retícula inspirada en les línies dels taulers i les fitxes de Ratlla.
    # Motiu vectorial original, sense imatges externes.
    unit = min(w / 700, h / 750)
    tile = max(26, round(168 * unit))
    r = max(8, round(47 * unit))
    lw = max(1, round(1.3 * unit))
    dot = max(1, round(3.4 * unit))
    for j, y in enumerate(range(tile//2, h+tile, tile)):
      for x in range(tile//2-(j%2)*tile//2, w+tile, tile):
        # Tres quadrats concèntrics i connectors, com el joc clàssic.
        sizes = [r, max(5,round(r*.66)), max(3,round(r*.32))]
        for z in sizes:
          pygame.draw.rect(layer, (*accent,39), (x-z,y-z,2*z,2*z), lw)
        z=sizes[-1]
        for a,b in (((x-r,y),(x-z,y)),((x+z,y),(x+r,y)),((x,y-r),(x,y-z)),((x,y+z),(x,y+r))):
          pygame.draw.line(layer,(*accent,39),a,b,lw)
        for px,py in ((x-r,y-r),(x+r,y+r),(x,y-r)):
          pygame.draw.circle(layer,(*accent,60),(px,py),dot)
        pygame.draw.circle(layer,(*accent,37),(x+r,y-r),dot,lw)
    for y in range(tile//3,h,tile):
      for x in range(tile//3,w,tile):
        pygame.draw.circle(layer,(*accent,30),(x,y),max(1,lw))
    # Doble filet decoratiu, continu a totes les pantalles del menú.
    for inset in (max(3,round(8*unit)),max(6,round(13*unit))):
      if w>2*inset and h>2*inset:
        pygame.draw.rect(layer,(*accent,48),(inset,inset,w-2*inset,h-2*inset),lw,border_radius=max(2,round(15*unit)))
  elif motif=="grid":
    for x in range(-h,w,step*2):
      pygame.draw.line(layer,c,(x,0),(x+h,h),1)
      pygame.draw.line(layer,c,(x+w,0),(x+w-h,h),1)
  elif motif=="dots" or motif=="stars":
    for j,y in enumerate(range(step//2,h,step)):
      for x in range(step//2+(j%2)*step//2,w,step):
        pygame.draw.circle(layer,c,(x,y),max(1,step//12))
        if motif=="stars" and (x+y)%3==0: pygame.draw.line(layer,c,(x-3,y),(x+3,y),1)
  elif motif=="waves":
    for j,y in enumerate(range(0,h+step,step)):
      for x in range(-step+(j%2)*step//2,w,step):
        pygame.draw.arc(layer,c,(x,y,step,step),0,math.pi,1)
  elif motif=="leaves":
    for j,y in enumerate(range(step//2,h,step*2)):
      for x in range(step//2+(j%2)*step,w,step*2):
        pygame.draw.ellipse(layer,c,(x,y,max(5,step//2),max(3,step//5)),1)
        pygame.draw.line(layer,c,(x,y+step//5),(x+step//2,y),1)
  elif motif=="photo":
    for y in range(0,h,step*2):
      pygame.draw.line(layer,(*accent,18),(0,y),(w,y),1)
  else:
    for i in range(3):
      yy=int(h*(.67+i*.11)); pts=[(0,h)] + [(x, int(yy+math.sin(x/max(1,w)*7+i)*h*.065)) for x in range(0,w+max(1,w//20),max(1,w//20))] + [(w,h)]
      pygame.draw.polygon(layer,(*accent,20+i*9),pts)
  surf.blit(layer,(0,0)); _BACKGROUND_CACHE[ck]=surf
  return surf

def paint_frame(display, w, h, origin):
  """Continua el patró de la pantalla als marges de l'escriptori."""
  global _FRAME_TILE, _FRAME_TILE_KEY
  key = (id(_FRAME_SURFACE), w, h)
  if key != _FRAME_TILE_KEY:
    _FRAME_TILE = pygame.transform.smoothscale(_FRAME_SURFACE, (w,h))
    _FRAME_TILE_KEY = key
  dw,dh = display.get_size()
  for y in range(origin[1]%h-h,dh,h):
    for x in range(origin[0]%w-w,dw,w):
      display.blit(_FRAME_TILE,(x,y))


def background_png(surf):
  """Codificació PNG RGB amb la biblioteca estàndard (compatible amb pygbag)."""
  import struct
  w,h=surf.get_size()
  raw=pygame.image.tostring(surf,"RGB")
  stride=w*3
  rows=b"".join(b"\x00"+raw[y*stride:(y+1)*stride] for y in range(h))
  def chunk(tag,data):
    return struct.pack(">I",len(data))+tag+data+struct.pack(">I",zlib.crc32(tag+data)&0xffffffff)
  return (b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,8,2,0,0,0))
          +chunk(b"IDAT",zlib.compress(rows,6))+chunk(b"IEND",b""))


def draw_background(target):
  global FRAME_COLOR,_BROWSER_FRAME,_FRAME_SURFACE
  size=SCREEN.get_size()
  surf=background_surface(target,size=size)
  SCREEN.blit(surf,(0,0))
  _FRAME_SURFACE=surf
  FRAME_COLOR=background_palette(target)[1]
  frame_key=(target,SAVE["backgrounds"].get(target,"auto"),size)
  if HAS_JS and frame_key != _BROWSER_FRAME:
    try:
      col='#%02x%02x%02x'%FRAME_COLOR
      try:
        encoded=base64.b64encode(background_png(surf)).decode('ascii')
        css=f'{col} url("data:image/png;base64,{encoded}") center center / contain repeat'
      except Exception:
        css=col
      js.window.eval("document.documentElement.style.setProperty('background',"+json.dumps(css)+",'important');document.body.style.setProperty('background',"+json.dumps(css)+",'important');")
      _BROWSER_FRAME=frame_key
    except Exception: pass

# ---------------------------------------------------------------
# DINO RUN — EXPEDITION: expansió del motor anterior
# ---------------------------------------------------------------
_DinoBase = DinoRun
_DINO_MODES = {'endless':('Infinit',0), 'sprint':('Sprint',60), 'expedition':('Expedició',120)}
_DINO_SKINS = [('Verd clàssic',0,(72,126,92)),('Ambre',200,(192,118,56)),('Glacial',500,(74,147,184)),('Obsidiana',1000,(90,81,117)),('Maragda',1800,(35,164,123)),('Daurat',3000,(205,164,62))]
_DINO_TASKS = [('temps', 'Aguanta 30 segons',30),('coins','Recull 12 monedes',12),('cleared','Esquiva 8 obstacles',8)]
DINO_HAZARDS.update(tumble=(38,38), arch=(82,36), crystal=(35,47), drone=(47,24))
DINO_LABELS.update(tumble='Planta rodolant',arch='Barrera baixa',crystal='Cristall',drone='Robot volador')
DINO_STAGES += (
 ('Selva',(103,173,143),(225,240,188),(81,128,99),(48,102,77),(125,158,92),(56,82,61)),
 ('Glacera',(139,183,216),(242,249,248),(129,165,190),(107,148,175),(214,230,234),(76,112,135)),
 ('Volcà',(96,66,89),(239,154,105),(116,76,87),(85,65,77),(163,97,72),(69,48,55)))

def dino_profile():
  return SAVE['dino_profile']

def dino_unlocked(index):
  return SAVE.get('dino_best',0)>=_DINO_SKINS[index][1]

class DinoRun(_DinoBase):
  def __init__(self):
    super().__init__(); self.version=6; self.mode_id='endless'; self.skin=0
    self.double=0; self.combo=0; self.max_combo=0
    self.bonus=0; self.tasks=[]; self.particles=[]; self.floaters=[]; self.complete=False; self.combo_timer=0
    self.mode_id=dino_profile().get('mode','endless')

    if self.mode_id not in _DINO_MODES: self.mode_id='endless'
    self.skin=dino_profile().get('skin',0)
    if not isinstance(self.skin,int) or not 0<=self.skin<len(_DINO_SKINS) or not dino_unlocked(self.skin): self.skin=0

  def migrate(self):
    version=self.version
    if version in (5,6): self.version=4
    if self.version==4:
      # Base v3 understands the same collision schema; preserve additional state.
      self.version=3
    super().migrate(); self.version=6
    if version not in (4,5,6):
      self.mode_id='endless'; self.bonus=0; self.tasks=[]; self.complete=False
    self.particles=[]; self.floaters=[]; self.score=self.move_count//6+self.coins*20+self.bonus
    self.__dict__.pop('slow',None)
    self.pickups=[p for p in self.pickups if p.get('kind')!='slow']
    if version not in (5,6) and (self.platforms or any(h.get("type") in ("tall_spire","thorn_wall") for h in self.hazards)):
      self.platforms=[]; self.hazards=[]; self.pickups=[]; self.warning=0; self.spawn_cd=70
      self.y=float(self.ground); self.vy=0.; self.jumps=0
    if version not in (4,5,6): self.platforms=[]
    self.platforms=getattr(self,'platforms',[])
    self.caves=getattr(self,'caves',[])
    self.cave_runs=getattr(self,'cave_runs',0)
    self.upper_entries=getattr(self,'upper_entries',0)
    self.upper_frames=getattr(self,'upper_frames',0)
    self.high_cleared=getattr(self,'high_cleared',0)
    if 'lenta' in self.notice.lower(): self.notice=''; self.notice_timer=0
    # Retira les trampes del pont també en reprendre una partida antiga.
    self.hazards=[h for h in self.hazards if h.get('type') not in ('upper_spike','upper_totem','tall_spire','thorn_wall')]
    if self.y<self.ground and self.vy!=0: self.jumps=1
    # Actualitza obstacles de partides antigues per poder jugar només saltant.
    for h in self.hazards:
      if h['type']=='bird': h['y']=self.ground-37
      elif h['type']=='highbird': h['y']=self.ground-150
      elif h['type']=='arch': h['y']=self.ground-h['h']
      elif h['type']=='drone': h['y']=self.ground-40

  def jump(self):
    super().jump()

  def reward(self):
    return super().reward()+len(self.tasks)*3+(10 if self.complete else 0)

  def emit(self,x,y,color,count=10):
    for i in range(count):
      a=i*2.39996; v=1.5+i%4*.65
      self.particles.append({'x':float(x),'y':float(y),'vx':math.cos(a)*v,'vy':math.sin(a)*v-1.2,'life':22+i%9,'color':color})
    self.particles=self.particles[-100:]

  def pop(self,text,x,y,col):
    self.floaters.append({'text':text,'x':x,'y':y,'life':48,'color':col}); self.floaters=self.floaters[-12:]

  def in_cave(self):
    px=DINO_X+27
    return any(c['x']<=px<=c['x']+c['w'] for c in self.caves)

  def spawn_cave(self):
    self.waves+=1; self.last_kind='cave'
    x=float(WIDTH+120); width=2000 if self.seconds>=45 else 1450
    self.caves.append({'x':x,'w':width,'roof':178,'mouth':230})
    self.cave_runs+=1
    # Trampes només a dins de la cova: separades i visibles amb zones de llum.
    cave_pattern=[('rock',420),('barrel',790),('cactus',1170)]
    if width>1600: cave_pattern.append(('log',1540))
    for kind,off in cave_pattern:
      w,h=DINO_HAZARDS[kind]
      self.hazards.append({'type':kind,'x':x+off,'y':float(self.ground-h),'w':w,'h':h,'vx':-self.speed,'warn':0,'cave':True})
    # Monedes a les clapes de llum.
    for off in (250, 640, 1030) + ((1410,) if width>1600 else ()):
      for i in range(3):
        self.pickups.append({'kind':'coin','x':x+off+i*30,'y':float(self.ground-108-(10 if i==1 else 0))})
    self.notice='Entres a la cova'; self.notice_timer=130

  def spawn(self):
    # Trams especials de cova amb zones de llum i trampes pròpies.
    if self.seconds>=18 and (self.waves+2)%9==0:
      self.spawn_cave()
      return
    # Cada cinc onades hi ha una ruta alternativa elevada. El carril
    # inferior continua disponible: no cal pujar per completar una cursa.
    if self.seconds>=8 and (self.waves+1)%5==0:
      self.waves+=1; self.last_kind='platform'
      # El pont neix més lluny perquè el trampolí entri per la dreta.
      x=float(WIDTH+185); y=self.ground-215; speed=self.speed
      long_bridge=self.seconds>=24 and random.random()<.55
      width=2450 if long_bridge else 1550
      self.platforms.append({'x':x,'y':y,'w':width,'speed':speed,'long':long_bridge,
                             'spring_offset':160,'spring_w':110,'spring_used':False})
      # Els dos carrils no coincideixen en altura amb un salt normal.
      lower=[('cactus',380),('rock',1350)] if long_bridge else [('cactus',380)]
      upper=[('cactus',1000),('rock',1880)] if long_bridge else [('cactus',1000)]
      for lane,pattern,floor in (('lower',lower,self.ground),('upper',upper,y)):
        for kind,off in pattern:
          w,h=DINO_HAZARDS[kind]
          self.hazards.append({'type':kind,'x':x+off,'y':float(floor-h),'w':w,'h':h,'vx':-speed,'warn':0,'lane':lane})
      coin_count=16 if long_bridge else 10
      for i in range(coin_count):
        off=85+i*(width-170)/(coin_count-1)
        if any(abs(off-pos)<75 for _,pos in upper): continue
        self.pickups.append({'kind':'coin','x':x+off,'y':float(y-29)})
      self.notice='Salta al trampolí vermell o continua pel terra'; self.notice_timer=150
      return
    if self.seconds<10 or random.random()<.62:
      super().spawn()
    else:
      choices=['tumble','crystal']+(['arch','drone'] if self.seconds>=20 else [])
      kind=random.choice([k for k in choices if k!=self.last_kind] or choices)
      self.last_kind=kind; self.waves+=1
      w,h=DINO_HAZARDS[kind]; y=self.ground-h
      if kind=='arch': y=self.ground-h
      if kind=='drone': y=self.ground-40
      self.hazards.append({'type':kind,'x':float(WIDTH+12),'y':float(y),'w':w,'h':h,'vx':-self.speed,'warn':0})
      for i in range(3): self.pickups.append({'kind':'coin','x':float(WIDTH-12+i*32),'y':float(self.ground-112)})
    # Bonus objects never overlap a forced jump/duck window.
    if self.waves%6==0:
      self.pickups.append({'kind':'double','x':float(WIDTH+180),'y':float(self.ground-30)})

  def step(self):
    prev_coins=self.coins; prev_cleared=self.cleared; had_shield=self.shield
    prev_upper=self.upper_entries; prev_high=self.high_cleared
    self.combo_timer=max(0,self.combo_timer-1)
    if not self.combo_timer: self.combo=0
    # New pickups handled separately (base treats every other item as magnet).
    extras=[p for p in self.pickups if p['kind']=='double']
    self.pickups=[p for p in self.pickups if p['kind'] not in ('slow','double')]
    self.double=max(0,self.double-1)
    double_active=bool(self.double)
    super().step()
    for p in extras:
      p['x']-=self.speed
      if not self.winner and self.player_rect().inflate(14,14).colliderect(pygame.Rect(round(p['x'])-11,round(p['y'])-11,22,22)):
        self.double=480; self.notice='Monedes x2 · 8 s'
        self.notice_timer=100; self.emit(p['x'],p['y'],(130,220,241)); continue
      if p['x']>-30: self.pickups.append(p)
    if self.coins>prev_coins:
      delta=self.coins-prev_coins; self.combo+=delta; self.combo_timer=420; self.max_combo=max(self.max_combo,self.combo)
      gain=delta*20 if double_active else 0; self.bonus+=gain
      if self.combo//5>(self.combo-delta)//5: self.bonus+=50; self.pop('COMBO +50',DINO_X+50,self.y-75,(255,221,101))
      self.emit(DINO_X+35,self.y-35,(255,203,65),9)
    if had_shield and not self.shield:
      self.combo=0; self.emit(DINO_X+30,self.y-35,(108,223,240),20)
    if self.cleared>prev_cleared: self.emit(DINO_X+70,self.ground-5,(224,192,135),5)
    if self.upper_entries>prev_upper:
      self.bonus+=50; self.pop('+50',DINO_X+35,self.y-72,(255,221,101))
    if self.high_cleared>prev_high:
      self.bonus+=50; self.pop('+50',DINO_X+35,self.y-72,(255,221,101))
    for p in self.particles:
      p['x']+=p['vx']; p['y']+=p['vy']; p['vy']+=.10; p['life']-=1
    self.particles=[p for p in self.particles if p['life']>0]
    for p in self.floaters: p['y']-=.65; p['life']-=1
    self.floaters=[p for p in self.floaters if p['life']>0]
    if not self.winner:
      for key,label,target in _DINO_TASKS:
        value=self.seconds if key=='temps' else getattr(self,key)
        if key not in self.tasks and value>=target:
          self.tasks.append(key); self.bonus+=100; self.notice='Repte completat! +100'; self.notice_timer=110
          self.emit(DINO_X+30,self.y-40,(255,224,130),18)
      limit=_DINO_MODES[self.mode_id][1]
      if limit and self.seconds>=limit:
        self.complete=True; self.winner=True; self.hit='Objectiu completat'; self.bonus+=250
    self.score=self.move_count//6+self.coins*20+self.bonus

# Paletes del dinosaure: es canvia el color del sprite sense perdre les vores.
_DINO_COLORED={}
_old_dino_sprite=dino_sprite

def dino_skin_sprite(pose,phase,skin):
  key=(pose,phase,skin)
  if key not in _DINO_COLORED:
    s=_old_dino_sprite(pose,phase).copy()
    if skin:
      color=_DINO_SKINS[skin][2]
      for y in range(s.get_height()):
        for x in range(s.get_width()):
          c=s.get_at((x,y)); rgb=tuple(c[:3])
          if rgb in ((72,126,92),(123,168,104),(48,86,69)):
            f=1 if rgb==(72,126,92) else 1.32 if rgb==(123,168,104) else .68
            s.set_at((x,y),tuple(min(255,int(a*f)) for a in color)+(c.a,))
    _DINO_COLORED[key]=s
  return _DINO_COLORED[key]

_old_dino_draw_hazard=dino_draw_hazard

def dino_draw_hazard(h,g):
  k=h['type']; r=dino_rect(h)
  if k=='tumble':
    pygame.draw.circle(SCREEN,(105,78,48),r.center,r.w//2,2)
    for i in range(12):
      a=i*math.pi/6+g.move_count*.11
      x=r.centerx+math.cos(a)*r.w*.42; y=r.centery+math.sin(a)*r.h*.42
      pygame.draw.line(SCREEN,(153,119,70),r.center,(x,y),2)
      pygame.draw.line(SCREEN,(94,75,48),(x,y),(x+math.sin(a)*9,y-math.cos(a)*9),2)
  elif k=='crystal':
    x,y=r.center; pts=[(r.x,r.bottom),(r.x+3,r.y+17),(x,r.y),(r.right-3,r.y+10),(r.right,r.bottom)]
    pygame.draw.polygon(SCREEN,(75,130,157),pts); pygame.draw.polygon(SCREEN,(35,79,105),pts,2)
    pygame.draw.polygon(SCREEN,(171,225,231),[(x,r.y+3),(r.x+5,r.y+18),(x,r.bottom-2)])
  elif k=='arch':
    pygame.draw.rect(SCREEN,(117,84,57),r,border_radius=8); pygame.draw.rect(SCREEN,(182,133,76),r.inflate(-5,-5),border_radius=6)
    for x in range(r.x+6,r.right-4,15): pygame.draw.line(SCREEN,(91,65,43),(x,r.y+4),(x+6,r.bottom-4),2)
    pygame.draw.rect(SCREEN,(233,188,102),(r.x+9,r.y+7,r.w-18,5),border_radius=2)
  elif k=='drone':
    pygame.draw.ellipse(SCREEN,(45,62,73),r); pygame.draw.ellipse(SCREEN,(116,158,175),r.inflate(-5,-5)); pygame.draw.circle(SCREEN,(255,180,75),r.center,5)
    for x in (r.x+5,r.right-5): pygame.draw.line(SCREEN,(48,66,72),(x-12,r.y-2),(x+12,r.y-2),3)
  else: _old_dino_draw_hazard(h,g)

_old_dino_draw_pickup=dino_draw_pickup

def dino_draw_pickup(p,g):
  if p['kind']=='slow': return
  if p['kind']!='double': return _old_dino_draw_pickup(p,g)
  x,y=round(p['x']),round(p['y']); col=(250,207,99)
  pygame.draw.circle(SCREEN,(37,63,74),(x,y),15); pygame.draw.circle(SCREEN,col,(x,y),13,2)
  dino_text('×2',(x,y),SMALL,col)

_old_dino_landscape=dino_landscape

def dino_landscape(g):
  name=_old_dino_landscape(g)
  if SAVE['backgrounds'].get('dino','auto')=='auto':
    if name=='Selva':
      for i in range(8):
        x=int((i*113-g.distance*.47)%904)-80; y=510-i%3*13
        pygame.draw.line(SCREEN,(43,89,66),(x,y),(x+7,y-79),7)
        for j in range(5): pygame.draw.ellipse(SCREEN,(65+i%2*15,116,75),(x-40+j*17,y-90-(j%2)*13,45,30))
    elif name=='Glacera':
      for i in range(42):
        x=int((i*79+g.move_count*.45)%WIDTH); y=int(157+(i*43+g.move_count*.65)%385)
        pygame.draw.circle(SCREEN,(248,253,255),(x,y),1+i%3)
    elif name=='Volcà':
      for i in range(20):
        x=int((i*109-g.distance*.12)%WIDTH); y=int(170+(i*39-g.move_count*.7)%365)
        pygame.draw.circle(SCREEN,(242,178,92),(x,y),1+i%2)
    elif name=='Sabana':
      for i in range(7):
        x=int((i*131-g.distance*.66)%917)-20
        for j in range(3): pygame.draw.line(SCREEN,(141,121,62),(x,548),(x+(j-1)*6,535-j*2),2)
  return name

_old_dino_draw_player=dino_draw_player

def dino_draw_player(g):
  # Reuse existing animation and shield effects, swap only the sprite source.
  global dino_sprite
  old=dino_sprite
  dino_sprite=lambda pose,phase:dino_skin_sprite(pose,phase,g.skin)
  try: _old_dino_draw_player(g)
  finally: dino_sprite=old
  for p in g.particles:
    pygame.draw.circle(SCREEN,p['color'],(round(p['x']),round(p['y'])),max(1,min(4,p['life']//7)))
  for p in g.floaters: dino_text(p['text'],(round(p['x']),round(p['y'])),SMALL,p['color'])

# Interfície neta: el menú de selecció no mostra el HUD de la partida.
def dino_lobby_rects():
  return {'mode':pygame.Rect(85,285,250,52),'skin':pygame.Rect(365,285,250,52),'start':pygame.Rect(85,461,530,64),'menu':pygame.Rect(20,20,108,42)}

def dino_lobby_action(g,key):
  if key=='mode':
    modes=list(_DINO_MODES); g.mode_id=modes[(modes.index(g.mode_id)+1)%len(modes)]; dino_profile()['mode']=g.mode_id; write_save()
  elif key=='skin':
    unlocked=[i for i in range(len(_DINO_SKINS)) if dino_unlocked(i)]; g.skin=unlocked[(unlocked.index(g.skin)+1)%len(unlocked)]; dino_profile()['skin']=g.skin; write_save()
  elif key=='start': g.started=True; g.accum=0.; g.paused=False

def dino_control_rects():
  return [('menu',pygame.Rect(18,685,100,47)),('restart',pygame.Rect(130,685,108,47)),('save',pygame.Rect(250,685,90,47)),('pause',pygame.Rect(352,685,100,47)),('jump',pygame.Rect(464,685,218,47))]

def dino_ui_button(rect,label,accent=False):
  col=(238,200,112) if accent else (61,87,76)
  if rect.collidepoint(mouse_pos()): col=dino_mix(col,(255,255,255),.14)
  pygame.draw.rect(SCREEN,col,rect,border_radius=12)
  dino_text(label,rect.center,FONT if accent else SMALL,(31,47,41) if accent else (241,244,230))


def dino_center_alert(title,subtitle,timer):
  pulse=(math.sin(pygame.time.get_ticks()*.012)+1)*.5
  box=pygame.Rect(170,214,360,106)
  panel=pygame.Surface((box.w,box.h),pygame.SRCALPHA)
  pygame.draw.rect(panel,(22,32,35,224),panel.get_rect(),border_radius=18)
  pygame.draw.rect(panel,(235,188,98),panel.get_rect(),3,border_radius=18)
  glow=pygame.Surface((box.w+40,box.h+40),pygame.SRCALPHA)
  pygame.draw.ellipse(glow,(243,173,78,35+round(35*pulse)),glow.get_rect())
  SCREEN.blit(glow,glow.get_rect(center=box.center))
  SCREEN.blit(panel,box)
  dino_text(title,(box.centerx,box.y+34),TITLE_FONT,(255,224,145))
  dino_text(subtitle,(box.centerx,box.y+73),FONT,(240,241,225))
  w=max(0,min(300,int(300*timer/55)))
  pygame.draw.rect(SCREEN,(62,80,72),(box.x+30,box.bottom-20,300,8),border_radius=4)
  pygame.draw.rect(SCREEN,(235,188,98),(box.x+30,box.bottom-20,w,8),border_radius=4)

def draw_dino(app):
  g=app.game; draw_background('dino'); stage=dino_landscape(g)
  if not g.started and not g.paused and not g.winner:
    r=pygame.Rect(48,135,604,435)
    pygame.draw.rect(SCREEN,(24,40,38),r,border_radius=24)
    pygame.draw.rect(SCREEN,(207,171,92),r,2,border_radius=24)
    dino_text('DINO RUN',(350,179),BIG_FONT,(248,221,137))
    dino_text('Expedition',(350,222),FONT,(175,201,185))
    rects=dino_lobby_rects()
    dino_text('MODE',(210,265),SMALL); dino_text('ASPECTE',(490,265),SMALL)
    dino_ui_button(rects['mode'],_DINO_MODES[g.mode_id][0]+'  >')
    dino_ui_button(rects['skin'],_DINO_SKINS[g.skin][0]+'  >')
    dino_text({'endless':'Sense límit','sprint':'60 segons','expedition':'120 segons'}[g.mode_id],(210,362),SMALL)
    preview=dino_animated_image('idle',pygame.time.get_ticks()//95,g.skin,(105,85)); SCREEN.blit(preview,preview.get_rect(center=(490,385)))
    dino_text('Rècord: '+str(SAVE.get('dino_best',0)),(210,400),FONT,(237,203,117))
    dino_ui_button(rects['start'],'JUGAR',True)
    dino_ui_button(rects['menu'],'< Menú')
    dino_text('Toca la pantalla o prem ESPAI per saltar',(350,610),FONT,(31,47,41))
    return
  dino_draw_platforms(g)
  for p in g.pickups: dino_draw_pickup(p,g)
  for h in g.hazards: dino_draw_hazard(h,g)
  dino_draw_player(g)
  pygame.draw.rect(SCREEN,(28,45,43),(14,14,672,72),border_radius=16)
  dino_text('DINO RUN',(112,36),TITLE_FONT,(248,221,137)); dino_text(stage,(112,63))
  limit=_DINO_MODES[g.mode_id][1]
  timer=f'{max(0,math.ceil(limit-g.seconds))} s' if limit else f'{g.seconds:.1f} s'
  metres=int(g.distance/18)
  for x,label,value in ((315,'PUNTS',str(g.score)),(464,'METRES',str(metres)),(605,'RÈCORD',str(max(g.score,SAVE.get('dino_best',0))))):
    dino_text(label,(x,34),SMALL,(171,199,186)); dino_text(value,(x,61),TITLE_FONT)
  premium_panel(pygame.Rect(338,87,342,20),(28,45,43),(76,105,106))
  dino_text(('Temps '+timer) if limit else ('Temps '+timer+' · vel. '+format(g.speed/5.8,'.1f')+'x'),(455,95),SMALL,(171,199,186))
  active=[]
  if g.shield: active.append('Escut')
  if g.magnet: active.append(f'Imant {(g.magnet+59)//60}s')
  if g.double: active.append(f'x2 {(g.double+59)//60}s')
  if active:
    pygame.draw.rect(SCREEN,(28,45,43),(155,99,390,31),border_radius=9)
    dino_text(' · '.join(active),(350,114))
  if g.warning:
    dino_center_alert("PROJECTIL!", "Prepara't per saltar", g.warning)
  elif g.notice_timer:
    pygame.draw.rect(SCREEN,(28,45,43),(145,138,410,32),border_radius=9)
    dino_text(g.notice,(350,154),SMALL,(248,221,137))
  pygame.draw.rect(SCREEN,(28,45,43),(0,650,WIDTH,100))
  dino_text('Toca per saltar · Trampolí vermell: puja al pont · Dins la cova hi ha trampes',(350,668),SMALL)
  labels={'menu':'Menú','restart':'Reinicia','save':'Desa','pause':'Continua' if g.paused else 'Pausa','jump':'SALTAR'}
  for k,r in dino_control_rects(): dino_ui_button(r,labels[k],k=='jump')
  if g.paused and not g.winner:
    pygame.draw.rect(SCREEN,(28,45,43),(115,275,470,125),border_radius=18)
    dino_text('PAUSA',(350,312),TITLE_FONT,(248,221,137)); dino_text('Toca la pantalla per continuar',(350,362),FONT)

def process_dino(app,events):
  g=app.game
  for ev in events:
    if ev.type==getattr(pygame,'WINDOWFOCUSLOST',-999):
      if g.started and not g.winner: g.paused=True; g.accum=0.; g.duck=False; g.duck_timer=0
    elif ev.type==pygame.KEYDOWN:
      if ev.key in (pygame.K_ESCAPE,pygame.K_m): app.leave(); return
      if ev.key==pygame.K_r: app.restart(); return
      if g.winner: continue
      if ev.key==pygame.K_p and g.started: g.toggle_pause()
      elif ev.key in (pygame.K_SPACE,pygame.K_UP,pygame.K_w):
        if g.paused: g.toggle_pause()
        elif not g.started: dino_lobby_action(g,'start')
        else: g.jump()
    elif ev.type==pygame.MOUSEBUTTONDOWN and ev.button==1:
      if app.result:
        _,again,menu=result_buttons()
        if again.collidepoint(ev.pos): app.restart(); return
        if menu.collidepoint(ev.pos): app.leave(); return
        continue
      if g.winner: continue
      if not g.started and not g.paused:
        key=next((k for k,r in dino_lobby_rects().items() if r.collidepoint(ev.pos)),None)
        if key=='menu': app.leave(); return
        if key: dino_lobby_action(g,key)
        continue
      action=next((k for k,r in dino_control_rects() if r.collidepoint(ev.pos)),None)
      if action=='menu': app.leave(); return
      if action=='restart': app.restart(); return
      if action=='save':
        g.paused=True; g.accum=0.; app.press('save'); return
      if action=='pause': g.toggle_pause()
      elif action=='jump' or action is None:
        if g.paused: g.toggle_pause()
        else: g.jump()


ACH += [
 ('dino:first','Primeres petjades','Acaba una cursa de Dino Run.',False,lambda:dino_profile()['runs']>=1),
 ('dino:time','Explorador','Aguanta 45 segons en una cursa.',False,lambda:dino_profile()['time']>=45),
 ('dino:sprint','Contra el rellotge','Completa un Sprint.',False,lambda:dino_profile()['sprint']>=1),
 ('dino:expedition','Gran expedició','Completa el mode Expedició.',False,lambda:dino_profile()['expedition']>=1),
 ('dino:coins','Col·leccionista','Recull 100 monedes entre totes les curses.',False,lambda:dino_profile()['coins']>=100),
 ('dino:gold','Llegenda prehistòrica','Aconsegueix 3000 punts en una cursa.',False,lambda:SAVE['dino_best']>=3000),
]

_old_achievement_medal=draw_achievement_medal

def draw_achievement_medal(center,key,done):
  _old_achievement_medal(center,key,done)
  if not key.startswith('dino:'): return
  x,y=center; col=(109,77,34) if done else (91,88,84)
  pygame.draw.circle(SCREEN,(255,235,185) if done else (210,205,200),(x,y+6),12)
  kind=key.split(':')[1]
  if kind in ('first','gold'):
    icon=pygame.transform.scale(dino_skin_sprite('run',0,5 if kind=='gold' and done else 0),(24,20)); SCREEN.blit(icon,icon.get_rect(center=(x,y+6)))
  elif kind=='coins':
    pygame.draw.circle(SCREEN,col,(x,y+6),8,2); pygame.draw.line(SCREEN,col,(x,y),(x,y+12),2)
  elif kind in ('time','sprint'):
    pygame.draw.circle(SCREEN,col,(x,y+6),8,2); pygame.draw.line(SCREEN,col,(x,y+6),(x,y+1),2); pygame.draw.line(SCREEN,col,(x,y+6),(x+4,y+9),2)
  else:
    pygame.draw.polygon(SCREEN,col,[(x-10,y+13),(x-3,y-2),(x+3,y+6),(x+6,y+1),(x+11,y+13)],2)

# Tutorials visuals: una sola lliçó per pantalla, amb exemple i resposta.
GUIDES = {
 'morris': [
  ('Col·loca una fitxa','Alterna torns i posa una fitxa en qualsevol punt buit. El nombre inicial es pot canviar a Configuració.','Col·loca la fitxa blanca al punt indicat.','place'),
  ('Mou les fitxes','Quan no et quedin fitxes a la mà, selecciona una de les teves i mou-la a un punt buit. Amb moviment adjacent, només pots seguir una línia.','Mou la fitxa blanca al punt adjacent.','move'),
  ('Forma una línia','Guanyes quan tres fitxes del teu color formen una línia vàlida. Les diagonals de cantonada només compten si estan activades.','Completa la línia superior.','win')],
 'c4': [
  ('Deixa caure una fitxa','Tria una de les set columnes. La fitxa cau fins a la primera casella lliure; no es pot triar la fila.','Clica la columna marcada.','drop'),
  ('Bloqueja el rival','Si el rival té tres fitxes consecutives i la quarta casella és accessible, ocupa-la abans que ell.','Impedeix la victòria dels grocs.','block'),
  ('Quatre en línia','Guanyes amb quatre fitxes del mateix color, en horitzontal, vertical o diagonal.','Completa les quatre vermelles.','win')],
 'chess': [
  ('Peó','Avança una casella, o dues des de la posició inicial si estan lliures. Captura una casella en diagonal.','Avança el peó una casella.','pawn'),
  ('Torre','Es mou en horitzontal i vertical sense saltar altres peces.','Mou la torre en línia recta.','rook'),
  ('Alfil','Es mou per les diagonals, sense saltar.','Mou l’alfil en diagonal.','bishop'),
  ('Cavall','Fa una L: dues caselles en una direcció i una de costat. Pot saltar peces.','Completa el salt en L.','knight'),
  ('Dama','La dama combina els moviments de la torre i l’alfil.','Mou la dama en diagonal.','queen'),
  ('Rei','El rei avança una casella en qualsevol direcció, però no pot entrar en escac.','Mou el rei una casella.','king'),
  ('Enroc','El rei avança dues caselles cap a la torre i aquesta passa a l’altre costat. Cal que cap dels dos s’hagi mogut, que el camí sigui lliure i que el rei no passi per escac.','Fes un enroc curt.','castle'),
  ('Coronació','Quan el peó arriba al final del tauler, tria dama, torre, alfil o cavall.','Corona el peó; en aquest exemple triem la dama.','promotion'),
  ('Escac i mat','Si el rei està atacat i no hi ha cap jugada legal que el salvi, la partida acaba. Si no està atacat però no pot jugar, és ofegat i són taules.','La dama, protegida pel rei blanc, completa el mat.','mate'),
  ('Captura al pas','Si un peó rival acaba d’avançar dues caselles i queda al costat del teu, el pots capturar com si només n’hagués avançat una. Només al torn següent.','Captura el peó al pas.','passant')],
 'go': [
  ('Llibertats','Les pedres es posen a les interseccions. Els punts lliures adjacents en creu són llibertats.','Observa les quatre llibertats de la pedra.','liberty'),
  ('Captura','Quan una pedra o grup queda sense llibertats, es retira del tauler.','Posa una pedra negra a l’última llibertat.','capture'),
  ('Territori','Envolta interseccions lliures. Quan els dos jugadors passen, es compten les pedres i el territori; les blanques reben 7,5 punts de compensació.','Observa un punt de territori negre.','territory'),
  ('Jugades prohibides','No pots posar una pedra sense llibertats si no captures. Tampoc pots repetir una posició anterior del tauler.','Observa per què el punt central no és legal.','illegal')],
 'shogi': [
  ('Peó','El peó avança i captura un pas recte endavant, a diferència dels escacs.','Mou el peó endavant.','pawn'),
  ('Llança','La llança avança recte tantes caselles com vulgui, però no pot saltar peces ni retrocedir.','Mou la llança endavant.','lance'),
  ('Cavall','Salta dues files endavant i una columna a dreta o esquerra. No pot saltar cap enrere.','Prova el salt del cavall.','knight'),
  ('General de plata','La plata avança recte o per les quatre diagonals.','Mou la plata en diagonal endavant.','silver'),
  ('General d’or','L’or avança en tres direccions, es mou als costats o un pas recte enrere.','Mou el general d’or cap al costat.','gold'),
  ('Torre','La torre es mou en línies rectes i no salta altres peces.','Prova un moviment de torre.','rook'),
  ('Alfil','L’alfil es mou per les diagonals i no salta altres peces.','Prova un moviment d’alfil.','bishop'),
  ('Rei','El rei es mou un pas en qualsevol direcció sense entrar en escac. Guanyes quan el rei rival rep escac i mat.','Mou el rei a una casella segura.','king'),
  ('Promoció','En entrar, sortir o moure dins les tres files rivals, pots promocionar. Peó, llança, cavall i plata passen a moure’s com l’or. Torre i alfil guanyen passos de rei.','Promociona el peó; la peça passa a tenir el símbol vermell.','promotion'),
  ('Reutilitza captures','Les peces capturades van a la mà i es poden tornar a posar en una casella buida. No pots posar dos peons no promocionats teus a la mateixa columna ni deixar una peça sense moviments futurs.','Col·loca la peça de la mà al tauler.','drop')],
 'dino': [
  ('Un toc per saltar','Toca qualsevol zona del joc, o prem Espai, W o fletxa amunt. No cal ajupir-se.','Toca el dibuix per veure un salt sobre el cactus.','jump'),
  ('Trampolí vermell','Quan siguis sobre el trampolí vermell, toca per saltar més amunt. També pots saltar-hi a sobre. Si continues corrent, et quedes a baix.','Mira com el trampolí et porta al pont.','lanes'),
  ('Trampes al pont','A dalt hi ha cactus i roques, però tens un tram lliure per aterrar. Salta quan t’hi acostis. No es pot saltar de nou a l’aire.','Prova un salt sobre un cactus del pont.','upper'),
  ('Monedes i potenciadors','Guanya 10 punts de cursa per segon i 20 per moneda. Els combos i reptes donen bonificacions. L’escut protegeix d’una col·lisió; l’imant atrau monedes.','Observa com es recullen les monedes.','coins'),
  ('Tria el repte','Infinit no té límit. Sprint dura 60 segons i Expedició 120. Pots posar la cursa en pausa i desar-la. Els punts de botiga s’afegeixen en acabar.','Consulta l’objectiu i comença a jugar.','modes')]
}
_GUIDE_PANEL = (55,170,590,307)

def guide_rects():
  return {'back':back_button_rect(),'prev':pygame.Rect(45,665,165,46),'reveal':pygame.Rect(225,665,250,46),'next':pygame.Rect(490,665,165,46),'diagram':pygame.Rect(*_GUIDE_PANEL)}

def guide_fit(txt,center,font=FONT,color=None,maxw=600):
  t=font.render(txt,True,color or TEXT_COLOR)
  if t.get_width()>maxw:
    f=maxw/t.get_width(); t=pygame.transform.smoothscale(t,(maxw,max(1,int(t.get_height()*f))))
  SCREEN.blit(t,t.get_rect(center=center))

def guide_arrow(a,b,col=(27,125,94)):
  pygame.draw.line(SCREEN,col,a,b,4)
  dx,dy=b[0]-a[0],b[1]-a[1]; length=max(1,math.hypot(dx,dy)); ux,uy=dx/length,dy/length
  pygame.draw.polygon(SCREEN,col,[b,(b[0]-ux*13-uy*7,b[1]-uy*13+ux*7),(b[0]-ux*13+uy*7,b[1]-uy*13-ux*7)])

def guide_disc(pos,white,r=15):
  pygame.draw.circle(SCREEN,(245,242,222) if white else (50,56,62),pos,r)
  pygame.draw.circle(SCREEN,(86,82,74),pos,r,2)

def guide_target(pos,r=19):
  pygame.draw.circle(SCREEN,(40,151,107),pos,r,3)

def guide_grid(n,cell,y=181,shogi=False):
  x=350-n*cell//2
  for r in range(n):
    for c in range(n):
      rr=pygame.Rect(x+c*cell,y+r*cell,cell,cell)
      col=(229,184,115) if shogi else ((238,221,187) if (r+c)%2==0 else (151,116,82))
      pygame.draw.rect(SCREEN,col,rr)
      if shogi: pygame.draw.rect(SCREEN,(110,81,48),rr,1)
  return lambda r,c:(x+c*cell+cell//2,y+r*cell+cell//2)

def guide_visual(kind,tag,reveal,area):
  # Retorna el punt que es pot clicar per completar l'exemple.
  if kind=='morris':
    x,y=350,320
    for h in (111,74,37): pygame.draw.rect(SCREEN,(101,79,48),(x-h,y-h,2*h,2*h),3)
    for a,b in (((x,y-111),(x,y-37)),((x,y+37),(x,y+111)),((x-111,y),(x-37,y)),((x+37,y),(x+111,y))): pygame.draw.line(SCREEN,(101,79,48),a,b,3)
    dest=(461,209) if tag=='win' else (350,209)
    whites=[(239,209),(350,209)] if tag=='win' else [(239,209)]
    if tag=='move': whites=[] if reveal else [(239,209)]
    if reveal: whites.append(dest)
    for p in whites: guide_disc(p,True)
    for p in [(276,394),(424,320)]: guide_disc(p,False)
    if not reveal:
      guide_target(dest)
      if tag=='move': guide_arrow((255,209),(328,209))
    elif tag=='win': pygame.draw.line(SCREEN,(35,153,105),(239,209),(461,209),5)
    return dest
  if kind=='c4':
    c=41; x=350-7*c//2; y=189
    pygame.draw.rect(SCREEN,(36,80,153),(x-5,y-5,7*c+10,6*c+10),border_radius=11)
    row=[1,1,1,0,2,2,0] if tag=='win' else [2,2,2,0,1,1,0] if tag=='block' else [1,2,0,0,0,1,2]
    destcol=3 if tag!='drop' else 2
    if reveal: row[destcol]=1
    for r in range(6):
      for j in range(7):
        v=row[j] if r==5 else 0; p=(x+j*c+c//2,y+r*c+c//2)
        pygame.draw.circle(SCREEN,{0:(24,48,99),1:(222,66,50),2:(247,205,59)}[v],p,17)
    dest=(x+destcol*c+c//2,y+5*c+c//2)
    if not reveal: guide_arrow((dest[0],y+9),(dest[0],dest[1]-19)); guide_target(dest)
    if reveal and tag=='win': pygame.draw.line(SCREEN,(255,248,185),(x+c//2,dest[1]),dest,4)
    return dest
  if kind=='go':
    d=53; x=244; y=214
    for i in range(5):
      pygame.draw.line(SCREEN,(101,79,48),(x,y+i*d),(x+4*d,y+i*d),2); pygame.draw.line(SCREEN,(101,79,48),(x+i*d,y),(x+i*d,y+4*d),2)
    at=lambda r,c:(x+c*d,y+r*d)
    center=at(2,2); dest=at(3,2)
    if tag=='liberty':
      guide_disc(center,False)
      if reveal:
        for r,c in [(2,1),(1,2),(2,3),(3,2)]: guide_target(at(r,c),10)
      return center
    if tag=='capture':
      for r,c in [(2,1),(1,2),(2,3)]: guide_disc(at(r,c),False)
      if reveal: guide_disc(dest,False); guide_target(center,11)
      else: guide_disc(center,True); guide_target(dest)
      return dest
    if tag in ('territory','illegal'):
      for r,c in [(2,1),(1,2),(2,3),(3,2)]: guide_disc(at(r,c),False)
      if reveal: guide_fit('+1' if tag=='territory' else 'X',center,FONT,(26,130,88) if tag=='territory' else (174,53,48))
      else: guide_target(center)
      return center
  if kind=='chess':
    cell=33; at=guide_grid(8,cell,190)
    white=(247,244,227); black=(45,49,53); line=(75,66,53)
    def piece(p,r,c):
      draw_chess_piece(abs(p),*at(r,c),15,white if p>0 else black,line if p>0 else (20,25,29))
    moves={'pawn':(1,(6,3),(5,3),[(5,3),(4,3)]),'rook':(4,(4,3),(4,6),[(4,j) for j in range(8) if j!=3]+[(j,3) for j in range(8) if j!=4]),'bishop':(3,(4,3),(2,5),[(r,c) for r in range(8) for c in range(8) if abs(r-4)==abs(c-3) and r!=4]),'knight':(2,(4,3),(2,4),[(r,c) for r in range(8) for c in range(8) if sorted((abs(r-4),abs(c-3)))==[1,2]]),'queen':(5,(4,3),(2,5),[(r,c) for r in range(8) for c in range(8) if (r,c)!=(4,3) and (r==4 or c==3 or abs(r-4)==abs(c-3))]),'king':(6,(4,3),(3,4),[(r,c) for r in (3,4,5) for c in (2,3,4) if (r,c)!=(4,3)]),'promotion':(1,(1,3),(0,3),[(0,3)]),'castle':(6,(7,4),(7,6),[(7,6)]),'mate':(5,(2,1),(1,1),[(1,1)]),'passant':(1,(3,3),(2,4),[(2,4)])}
    p,a,b,targets=moves[tag]
    if tag=='castle': piece(4,7,5 if reveal else 7)
    elif tag=='mate': piece(-6,0,0); piece(6,2,2)
    elif tag=='passant' and not reveal: piece(-1,3,4)
    if not reveal:
      for rc in targets: pygame.draw.circle(SCREEN,(58,146,102),at(*rc),4)
      piece(p,*a); guide_target(at(*b),13)
    else:
      piece(5 if tag=='promotion' else p,*b); guide_target(at(*b),15)
      if tag=='mate': guide_target(at(0,0),15)
    return at(*b)
  if kind=='shogi':
    at=guide_grid(5,49,190,True)
    guide_fit('Fragment del tauler',(350,454),SMALL,maxw=300)
    moves={'pawn':(1,(3,2),(2,2),[(2,2)]),'lance':(2,(4,2),(1,2),[(r,2) for r in range(4)]),'knight':(3,(4,2),(2,3),[(2,1),(2,3)]),'silver':(4,(3,2),(2,1),[(2,1),(2,2),(2,3),(4,1),(4,3)]),'gold':(5,(3,2),(3,3),[(2,1),(2,2),(2,3),(3,1),(3,3),(4,2)]),'bishop':(6,(3,2),(1,4),[(r,c) for r in range(5) for c in range(5) if abs(r-3)==abs(c-2) and r!=3]),'rook':(7,(3,2),(3,4),[(3,j) for j in (0,1,3,4)]+[(j,2) for j in (0,1,2,4)]),'king':(8,(3,2),(2,3),[(r,c) for r in (2,3,4) for c in (1,2,3) if (r,c)!=(3,2)]),'promotion':(1,(1,2),(0,2),[(0,2)]),'drop':(6,(4,2),(2,2),[(2,2)])}
    p,a,b,targets=moves[tag]
    def piece(p,pos):
      xy=at(*pos); shogi_piece(p,pygame.Rect(xy[0]-22,xy[1]-22,44,44))
    if tag=='promotion': pygame.draw.rect(SCREEN,(130,91,54),(228,190,245,49),2)
    if not reveal:
      for rc in targets: pygame.draw.circle(SCREEN,(37,145,98),at(*rc),5)
      if tag=='drop':
        shogi_piece(p,pygame.Rect(100,300,48,48)); guide_fit('Mà',(124,365),SMALL,maxw=85)
      else: piece(p,a)
      guide_target(at(*b),19)
    else: piece(9 if tag=='promotion' else p,b); guide_target(at(*b),22)
    return at(*b)
  if kind=='dino':
    pygame.draw.rect(SCREEN,(244,216,161),(75,195,550,246),border_radius=14)
    pygame.draw.circle(SCREEN,(255,242,175),(545,238),25)
    pygame.draw.polygon(SCREEN,(187,145,103),[(75,355),(170,267),(260,342),(390,255),(625,350),(625,441),(75,441)])
    pygame.draw.rect(SCREEN,(205,159,95),(75,388,550,53)); pygame.draw.line(SCREEN,(121,88,54),(75,388),(625,388),3)
    dest=(350,320)
    if tag=='jump': dino_cactus(pygame.Rect(330,333,25,55))
    elif tag=='double': dino_draw_hazard({'type':'jeep','x':310,'y':339,'w':96,'h':49,'warn':0},type('Example',(),{'move_count':0})())
    elif tag in ('lanes','upper'):
      pygame.draw.rect(SCREEN,(119,78,47),(285,270,305,20),border_radius=4)
      pygame.draw.rect(SCREEN,(209,158,84),(285,270,305,7),border_radius=3)
      dino_draw_spring(220,388,54,False)
      for i in range(3): pygame.draw.circle(SCREEN,(239,183,45),(330+i*48,251),9)
      dino_cactus(pygame.Rect(510,222,24,48))
    elif tag=='coins':
      for i in range(3):
        if not reveal:
          pygame.draw.circle(SCREEN,(236,183,52),(310+i*36,320),12); pygame.draw.circle(SCREEN,(128,94,26),(310+i*36,320),12,2)
      if reveal: guide_fit('+60 punts',(405,300),TITLE_FONT,(53,105,61))
    if tag=='modes':
      guide_fit('Infinit   ·   60 s   ·   120 s',(350,280),TITLE_FONT,(56,65,49)); guide_fit('Sense límit     Sprint     Expedició',(350,314),SMALL,(56,65,49))
      if reveal: guide_fit('Prepara’t per jugar!',(350,354),FONT,(40,105,67))
    else:
      # El dibuix del salt canvia amb el toc, sense alterar cap partida real.
      px=(390 if tag=='lanes' else 520 if tag=='upper' else 365) if reveal else (425 if tag=='upper' else 160); py=(270 if tag=='lanes' else 194 if tag=='upper' else 304) if reveal else (270 if tag=='upper' else 388)
      im=pygame.transform.scale(dino_skin_sprite('jump' if reveal else 'run',0,0),(85,68)); SCREEN.blit(im,im.get_rect(midbottom=(px,py)))
      if not reveal: guide_arrow((206,345),(295,275)); guide_target((350,300),18)
    return dest
  return None

_original_draw_extra=App.draw_extra
_original_process_extra=App.process_extra

def draw_guide_screen(app):
  draw_background('menu'); draw_button(back_button_rect(),'< Enrere')
  lessons=GUIDES[app.kind]; i=max(0,min(len(lessons)-1,app.demo)); title,desc,prompt,tag=lessons[i]
  reveal=getattr(app,'guide_reveal',False) if app.demo>=0 else False
  guide_fit('Com es juga · '+GAME_TITLES[app.kind],(350,81),TITLE_FONT)
  guide_fit(f'{i+1} / {len(lessons)}  ·  {title}',(350,117),FONT)
  bar=pygame.Rect(100,140,500,8); pygame.draw.rect(SCREEN,(204,213,200),bar,border_radius=4); pygame.draw.rect(SCREEN,(67,145,113),(bar.x,bar.y,round(bar.w*(i+1)/len(lessons)),bar.h),border_radius=4)
  pygame.draw.rect(SCREEN,(249,241,218),pygame.Rect(*_GUIDE_PANEL),border_radius=16)
  pygame.draw.rect(SCREEN,(173,157,121),pygame.Rect(*_GUIDE_PANEL),1,border_radius=16)
  app.guide_target=guide_visual(app.kind,tag,reveal,pygame.Rect(*_GUIDE_PANEL))
  for j,line in enumerate(wrap_text(desc,FONT,580)): guide_fit(line,(350,500+j*25),FONT,maxw=580)
  message='Exemple resolt. Pots passar a la següent lliçó.' if reveal else prompt
  guide_fit(message,(350,624),SMALL,(35,109,80),590)
  rects=guide_rects(); draw_button(rects['prev'],'Anterior',i>0); draw_button(rects['reveal'],'Repetir exemple' if reveal else 'Veure exemple'); draw_button(rects['next'],'Següent' if i+1<len(lessons) else 'Acabar')

def guide_process(app,events):
  if app.demo<0: app.demo=0; app.guide_reveal=False
  rects=guide_rects(); n=len(GUIDES[app.kind])
  for e in events:
    action=None
    if e.type==pygame.KEYDOWN:
      if e.key in (pygame.K_ESCAPE,pygame.K_m): action='back'
      elif e.key==pygame.K_LEFT: action='prev'
      elif e.key==pygame.K_RIGHT: action='next'
      elif e.key in (pygame.K_SPACE,pygame.K_RETURN): action='reveal'
    elif e.type==pygame.MOUSEBUTTONDOWN and e.button==1:
      action=next((k for k,r in rects.items() if r.collidepoint(e.pos)),None)
      if action=='diagram':
        # Els exemples de joc de taula responen al punt marcat; el botó
        # Veure exemple sempre permet avançar sense haver de fer punteria.
        target=getattr(app,'guide_target',None)
        if app.kind=='dino' or target is None or (app.kind=='c4' and abs(e.pos[0]-target[0])<=20) or math.hypot(e.pos[0]-target[0],e.pos[1]-target[1])<=32:
          app.guide_reveal=True
        continue
    if action=='back': extra_back(app); return
    if action=='reveal': app.guide_reveal=not getattr(app,'guide_reveal',False)
    elif action=='prev': app.demo=max(0,app.demo-1); app.guide_reveal=False
    elif action=='next':
      if app.demo+1>=n: extra_back(app); return
      app.demo+=1; app.guide_reveal=False

def draw_extra_clean(app):
  if app.state=='guide': draw_guide_screen(app)
  else: _original_draw_extra(app)

def process_extra_clean(app,events):
  if app.state=='guide': guide_process(app,events)
  else: _original_process_extra(app,events)

App.draw_extra=draw_extra_clean
App.process_extra=process_extra_clean


# ---------------------------------------------------------------
# DINO RUN — animacions visuals independents de la física
# ---------------------------------------------------------------
_DINO_ANIM_CACHE = {}
_DINO_ANIM_SCALE = SurfaceCache(300, 24 * 1024 * 1024)

def dino_skin_sprite(pose, phase, skin):
  """12 fotogrames de carrera i postures diferenciades a l'aire."""
  phase = int(phase) % 12
  key = (pose, phase, skin)
  if key in _DINO_ANIM_CACHE: return _DINO_ANIM_CACHE[key]
  s = pygame.Surface((80,64), pygame.SRCALPHA)
  base = _DINO_SKINS[skin][2]
  edge = dino_mix(base,(19,30,29),.77)
  shade = dino_mix(base,(19,30,29),.40)
  light = dino_mix(base,(232,229,174),.34)
  belly = dino_mix((220,207,150),base,.13)
  a = phase*math.tau/12
  run = pose=='run'
  bob = round(1.6*math.cos(2*a)) if run else round(math.sin(a)*1.1) if pose=='idle' else 0
  tuck = 0 if pose in ('run','idle') else 4 if pose in ('jump','rise') else 2
  if pose=='land': bob=4
  if pose=='hit': bob=2
  tail=round(4*math.sin(a-.7)) if run or pose=='idle' else -3 if pose in ('rise','jump') else 3
  def poly(points,c): pygame.draw.polygon(s,c,[(round(x),round(y)) for x,y in points])
  def line(points,c,w=1): pygame.draw.lines(s,c,False,[(round(x),round(y)) for x,y in points],w)
  # Cames articulades, desfasades mig cicle. La més llunyana queda darrere.
  def leg(far):
    p=a+(math.pi if far else 0); hip=(37 if far else 44,43+bob)
    if run:
      knee=(hip[0]+8*math.sin(p),50+bob-3*max(0,math.cos(p)))
      foot=(hip[0]+13*math.sin(p-.55),59-9*max(0,math.cos(p)))
    elif pose in ('rise','jump','fall'):
      knee=(hip[0]+(6 if far else -3),48-tuck)
      foot=(hip[0]+(-5 if far else 7),55-tuck-(3 if far else 0))
    else:
      knee=(hip[0]-3,51+bob//2); foot=(hip[0]+(0 if far else 4),59)
    line([hip,knee,foot],edge,8); line([hip,knee,foot],shade if far else base,5)
    x,y=map(round,foot); pygame.draw.rect(s,edge,(x-3,y-2,11,5)); pygame.draw.rect(s,shade if far else light,(x-2,y-2,8,2))
    pygame.draw.line(s,belly,(x+6,y),(x+7,y),1)
  leg(True)
  # Cua llarga amb oscil·lació i un cos de T. rex amb cap gran.
  poly([(2,24+tail),(12,30+tail//2),(23,34+bob),(31,28+bob),(37,20+bob),(42,8+bob),(48,3+bob),(70,3+bob),(77,8+bob),(77,21+bob),(63,21+bob),(63,27+bob),(55,29+bob),(53,41+bob),(47,49+bob),(34,49+bob),(25,43+bob),(13,37),(4,31+tail)],edge)
  poly([(5,27+tail),(15,33+tail//2),(24,37+bob),(33,31+bob),(40,20+bob),(45,10+bob),(50,6+bob),(69,6+bob),(74,10+bob),(74,18+bob),(60,18+bob),(60,25+bob),(53,27+bob),(50,40+bob),(45,46+bob),(35,46+bob),(27,40+bob),(15,35)],base)
  poly([(26,36+bob),(34,28+bob),(42,17+bob),(46,10+bob),(51,7+bob),(66,7+bob),(61,10+bob),(50,12+bob),(46,24+bob),(39,34+bob),(34,39+bob)],light)
  poly([(55,27+bob),(51,39+bob),(45,46+bob),(36,46+bob),(34,43+bob),(41,40+bob),(47,29+bob),(51,24+bob)],belly)
  for x,y,w in [(29,37,4),(34,32,4),(40,25,3),(44,19,3),(52,10,4),(57,9,3)]:
    pygame.draw.rect(s,shade,(x,y+bob,w,2))
  leg(False)
  arm=round(2*math.sin(a)) if run else 0
  line([(50,29+bob),(54,35+bob+arm),(61,33+bob+arm)],edge,5)
  line([(50,29+bob),(54,34+bob+arm),(60,32+bob+arm)],base,2)
  # Ull expressiu, nariu i mandíbula.
  blink=pose=='idle' and phase==11
  pygame.draw.rect(s,edge,(62,10+bob,7,5 if not blink else 2),border_radius=1)
  if not blink: pygame.draw.rect(s,(255,240,188),(63,10+bob,2,2))
  pygame.draw.rect(s,shade,(72,13+bob,2,2)); line([(62,19+bob),(75,19+bob)],edge,1)
  if pose=='hit': line([(62,9+bob),(68,15+bob)],edge,2); line([(68,9+bob),(62,15+bob)],edge,2)
  _DINO_ANIM_CACHE[key]=s
  return s


def dino_animated_image(pose,phase,skin,size):
  key=(pose,int(phase)%12,skin,size)
  if key not in _DINO_ANIM_SCALE:
    if len(_DINO_ANIM_SCALE)>450: _DINO_ANIM_SCALE.clear()
    _DINO_ANIM_SCALE[key]=pygame.transform.scale(dino_skin_sprite(pose,phase,skin),size)
  return _DINO_ANIM_SCALE[key]


def dino_draw_player(g):
  r=g.player_rect(); floor=dino_visual_floor(g); height=max(0.,floor-g.y)
  phase=int(g.distance/6)%12
  if g.winner and not g.complete: pose='hit'
  elif height>1: pose='rise' if g.vy<-2 else 'jump' if g.vy<3 else 'fall'
  elif getattr(g,'landing_anim',0)>0: pose='land'
  else: pose='run'
  w=max(30,76-round(height*.22)); h=max(6,13-round(height*.035))
  shadow=pygame.Surface((w,h),pygame.SRCALPHA)
  pygame.draw.ellipse(shadow,(27,32,29,max(18,83-round(height*.33))),shadow.get_rect())
  SCREEN.blit(shadow,shadow.get_rect(center=(r.centerx, floor+3)))
  if not (g.invuln and g.move_count//4%2):
    stretch=2 if pose=='rise' else -5 if pose=='land' else 0
    size=(88-stretch,70+stretch)
    img=dino_animated_image(pose,phase,g.skin,size)
    # Resplendor subtil per separar millor el dino del fons.
    glow=pygame.Surface((size[0]+10,size[1]+10),pygame.SRCALPHA)
    pygame.draw.ellipse(glow,(255,236,170,0),glow.get_rect())
    SCREEN.blit(glow,glow.get_rect(midbottom=(r.centerx,round(g.y)+6)))
    SCREEN.blit(img,img.get_rect(midbottom=(r.centerx,round(g.y)+2)))
  if g.shield:
    glow=pygame.Surface((100,100),pygame.SRCALPHA)
    pulse=round(15*math.sin(g.move_count*.14)); pygame.draw.circle(glow,(73,214,231,24),(50,50),42)
    pygame.draw.circle(glow,(104,235,245,170+pulse),(50,50),42,2)
    ang=g.move_count*.05
    for i in range(3):
      t=ang+i*math.tau/3; pygame.draw.circle(glow,(208,255,247,230),(round(50+42*math.cos(t)),round(50+42*math.sin(t))),3)
    SCREEN.blit(glow,glow.get_rect(center=r.center))
  for p in g.particles:
    pygame.draw.circle(SCREEN,p['color'],(round(p['x']),round(p['y'])),max(1,min(4,p['life']//7)))
  for p in g.floaters: dino_text(p['text'],(round(p['x']),round(p['y'])),SMALL,p['color'])

_dino_anim_old_step = DinoRun.step

def _dino_anim_step(self):
  was_air=abs(self.y-dino_visual_floor(self))>1 or self.vy!=0
  self.landing_anim=max(0,getattr(self,'landing_anim',0)-1)
  _dino_anim_old_step(self)
  floor=dino_visual_floor(self)
  on_floor=abs(self.y-floor)<.5 and self.vy==0
  if was_air and on_floor:
    self.landing_anim=5
    self.emit(DINO_X+27,floor-3,(211,181,125),12)
  elif on_floor and self.move_count%5==0 and not self.winner:
    self.emit(DINO_X+8,floor-4,(211,181,125),2)
DinoRun.step=_dino_anim_step

_dino_anim_old_hazard=dino_draw_hazard

def dino_draw_hazard(h,g):
  if h.get('warn',0)>0: return
  r=dino_rect(h); k=h['type']; t=g.move_count
  # Ombres lleus per integrar millor les trampes al terreny.
  if k not in ('bird','highbird','drone','orb'):
    sw=max(18,int(r.w*.9)); sh=max(5,int(r.h*.14))
    shad=pygame.Surface((sw,sh),pygame.SRCALPHA)
    pygame.draw.ellipse(shad,(30,28,23,72),shad.get_rect())
    SCREEN.blit(shad,shad.get_rect(center=(r.centerx,r.bottom+3)))
  if k in ('tall_spire','thorn_wall'):
    dino_draw_tall(h,g)
  elif k in ('bird','highbird'):
    x,y=r.center; flap=math.sin(t*.24)*13
    pygame.draw.polygon(SCREEN,(48,63,66),[(r.x+2,y),(x-12,y-5),(x+6,y-4),(r.right+5,y-8),(r.right-3,y+5),(x-9,y+9)])
    pygame.draw.polygon(SCREEN,(90,111,110),[(x-10,y),(x+5,y+flap),(x+21,y+flap*1.5),(x+12,y+3),(x+2,y+6)])
    pygame.draw.line(SCREEN,(150,167,153),(x+5,y+round(flap)),(x+19,y+round(flap*1.4)),2)
    pygame.draw.circle(SCREEN,(48,63,66),(r.x+7,y-5),7)
    pygame.draw.polygon(SCREEN,(221,174,78),[(r.x+2,y-7),(r.x-6,y-2),(r.x+2,y+1)])
    pygame.draw.circle(SCREEN,(255,236,185),(r.x+5,y-7),2)
  elif k=='jeep':
    _dino_anim_old_hazard(h,g)
    a=t*.42
    for x in (r.x+19,r.right-20):
      y=r.bottom-10
      for i in range(3):
        q=a+i*math.tau/3; pygame.draw.line(SCREEN,(218,218,185),(x,y),(round(x+6*math.cos(q)),round(y+6*math.sin(q))),2)
      pygame.draw.circle(SCREEN,(52,61,56),(x,y),2)
    for i in range(5):
      d=(t*3+i*9)%40
      pygame.draw.circle(SCREEN,(183,151,103),(r.right+d,r.bottom-3-i%3*3),max(1,5-d//9))
  elif k=='drone':
    _dino_anim_old_hazard(h,g)
    w=7+round(7*abs(math.sin(t*.55)))
    for x in (r.x+5,r.right-5): pygame.draw.line(SCREEN,(175,210,215),(x-w,r.y-3),(x+w,r.y-3),2)
    if t%24<12: pygame.draw.circle(SCREEN,(255,230,135),r.center,4)
  elif k in ('cactus','double_cactus'):
    if k=='cactus': dino_cactus(r)
    else:
      dino_cactus(pygame.Rect(r.x,r.y+12,r.w//2,r.h-12))
      dino_cactus(pygame.Rect(r.x+r.w//2,r.y,r.w-r.w//2,r.h))
  elif k=='rock':
    pts=[(r.x+2,r.bottom-3),(r.x+8,r.y+8),(r.centerx,r.y+1),(r.right-7,r.y+9),(r.right-1,r.bottom-4)]
    pygame.draw.polygon(SCREEN,(112,104,99),pts)
    pygame.draw.polygon(SCREEN,(71,67,64),pts,2)
    pygame.draw.polygon(SCREEN,(163,154,148),[(r.x+10,r.y+10),(r.centerx,r.y+5),(r.centerx-2,r.bottom-6)])
    pygame.draw.line(SCREEN,(89,80,74),(r.centerx-3,r.y+11),(r.centerx+5,r.bottom-8),2)
  elif k=='log':
    pygame.draw.rect(SCREEN,(118,82,48),r,border_radius=8)
    pygame.draw.rect(SCREEN,(84,58,35),r,2,border_radius=8)
    pygame.draw.circle(SCREEN,(156,120,79),(r.x+8,r.centery),6,2)
    pygame.draw.circle(SCREEN,(156,120,79),(r.right-8,r.centery),6,2)
    for xx in range(r.x+10,r.right-10,11):
      pygame.draw.line(SCREEN,(145,107,67),(xx,r.y+4),(xx+5,r.bottom-4),2)
  elif k=='orb':
    aura=pygame.Surface((r.w+34,r.h+34),pygame.SRCALPHA)
    pygame.draw.circle(aura,(248,169,64,26),(aura.get_width()//2,aura.get_height()//2),r.w//2+14)
    pygame.draw.circle(aura,(255,220,120,20),(aura.get_width()//2,aura.get_height()//2),r.w//2+8)
    SCREEN.blit(aura,aura.get_rect(center=r.center))
    for i in range(4):
      trailx=r.centerx-14-i*10; rad=max(2,6-i)
      pygame.draw.circle(SCREEN,(244,166,73,max(40,120-i*22)),(trailx,r.centery),rad)
    pygame.draw.circle(SCREEN,(92,48,27),r.center,r.w//2+1)
    pygame.draw.circle(SCREEN,(255,170,60),r.center,r.w//2-2)
    pygame.draw.circle(SCREEN,(255,216,122),r.center,r.w//2-7)
    pygame.draw.circle(SCREEN,(255,247,214),(r.centerx-3,r.centery-3),4)
    pygame.draw.arc(SCREEN,(255,236,170),(r.x+4,r.y+4,r.w-8,r.h-8),math.pi*.15,math.pi*.9,2)
  else:
    _dino_anim_old_hazard(h,g)
    if k in ('barrel','tumble'):
      a=t*.23
      pygame.draw.circle(SCREEN,(233,194,131),(r.centerx+round(math.cos(a)*r.w*.30),r.centery+round(math.sin(a)*r.h*.30)),2)
    elif k=='crystal':
      x=r.centerx; y=r.y+8+round(14*(1+math.sin(t*.09)))
      pygame.draw.line(SCREEN,(220,249,248),(x-3,y),(x+3,y),1)
      pygame.draw.line(SCREEN,(220,249,248),(x,y-3),(x,y+3),1)

_dino_anim_old_pickup=dino_draw_pickup

def dino_draw_pickup(p,g):
  _dino_anim_old_pickup(p,g)
  if p['kind']=='coin':
    t=g.move_count*.12+p['x']*.04
    if math.sin(t)>.82:
      x,y=round(p['x'])+5,round(p['y'])-8
      pygame.draw.line(SCREEN,(255,247,191),(x-3,y),(x+3,y),1)
      pygame.draw.line(SCREEN,(255,247,191),(x,y-3),(x,y+3),1)
  else:
    x,y=round(p['x']),round(p['y']); rad=15+round(2*math.sin(g.move_count*.12))
    pygame.draw.circle(SCREEN,(200,233,221),(x,y),rad,1)

_dino_anim_old_landscape=dino_landscape

def dino_landscape(g):
  name=_dino_anim_old_landscape(g)
  if SAVE['backgrounds'].get('dino','auto')!='auto': return name
  _,top,bottom,far,near,sand,ink=dino_stage(g)
  # Resplendor del sol/lluna i una boirina lleu per donar profunditat.
  if name!='Nit estrellada':
    glow=pygame.Surface((220,220),pygame.SRCALPHA)
    pygame.draw.circle(glow,(255,232,154,34),(110,110),92)
    pygame.draw.circle(glow,(255,244,201,18),(110,110),58)
    SCREEN.blit(glow,(456,64))
  else:
    moon=pygame.Surface((150,150),pygame.SRCALPHA)
    pygame.draw.circle(moon,(226,233,243,30),(75,75),52)
    pygame.draw.circle(moon,(239,244,252,18),(75,75),34)
    SCREEN.blit(moon,(500,78))
  haze=pygame.Surface((WIDTH,190),pygame.SRCALPHA)
  for y in range(0,190,6):
    alpha=max(0,28-y//8)
    pygame.draw.line(haze,(*dino_mix(bottom,(255,255,255),.55),alpha),(0,y),(WIDTH,y))
  SCREEN.blit(haze,(0,250))
  for i in range(14):
    x=round((i*73-g.distance*1.07)%1022)-30; y=g.ground+48+i%4*13
    c=dino_mix(sand,ink,.38)
    if i%3==0: pygame.draw.ellipse(SCREEN,c,(x,y,9+i%4,4))
    else:
      lean=round(3*math.sin(g.move_count*.07+i))
      pygame.draw.lines(SCREEN,c,False,[(x-4,y-7),(x,y),(x+lean,y-12)],2)
  if name=='Sabana':
    for i in range(8):
      x=int((i*121-g.distance*.52)%940)-40; y=528-(i%2)*7
      pygame.draw.line(SCREEN,(138,116,59),(x,y),(x+4,y-16),2)
      pygame.draw.line(SCREEN,(138,116,59),(x+4,y-16),(x+12,y-10),2)
      pygame.draw.line(SCREEN,(138,116,59),(x+4,y-16),(x-5,y-9),2)
  elif name=='Selva':
    for i in range(6):
      x=int((i*157-g.distance*.38)%980)-50; y=470+i%2*20
      pygame.draw.line(SCREEN,(48,86,61),(x,y),(x+8,y-70),5)
      pygame.draw.ellipse(SCREEN,(74,131,88),(x-24,y-82,48,22))
      pygame.draw.ellipse(SCREEN,(94,156,103),(x-8,y-98,44,20))
  elif name=='Glacera':
    for i in range(20):
      x=int((i*61+g.move_count*.35)%WIDTH); y=int(165+(i*33+g.move_count*.58)%330)
      pygame.draw.circle(SCREEN,(245,249,255),(x,y),1+i%2)
  elif name=='Volcà':
    for i in range(22):
      x=int((i*83-g.distance*.25)%WIDTH); y=int(185+(i*29-g.move_count*.95)%310)
      pygame.draw.circle(SCREEN,(255,181,94),(x,y),1+i%2)
  if name=='Nit estrellada':
    for i in range(18):
      x=(i*109+17)%WIDTH; y=150+(i*47)%155
      if math.sin(g.move_count*.04+i)>.75: pygame.draw.circle(SCREEN,(249,246,214),(x,y),2)
  # Trams de cova / túnel amb llum parcial.
  for c in getattr(g,'caves',[]):
    x=round(c['x']); w=round(c['w']); roof=c.get('roof',178)
    mouth=c.get('mouth',230)
    # Boca i sostre de la cova.
    pygame.draw.rect(SCREEN,(46,34,29),(x,0,w,roof))
    pts=[(x,roof),(x+70,roof+26),(x+160,roof+8),(x+250,roof+33),(x+360,roof+10),(x+w-240,roof+26),(x+w-120,roof+7),(x+w,roof+24),(x+w,0),(x,0)]
    pygame.draw.polygon(SCREEN,(61,45,37),pts)
    # Paret del fons i bases rocoses inferiors.
    pygame.draw.rect(SCREEN,(37,28,24),(x,roof+32,w,g.ground-(roof+32)))
    pygame.draw.rect(SCREEN,(57,42,35),(x,g.ground-18,w,18))
    # Estalactites.
    for xx in range(x+45,x+w-40,95):
      hh=24+((xx//23)%22)
      pygame.draw.polygon(SCREEN,(72,54,46),[(xx,roof+6),(xx+10,roof+hh),(xx+20,roof+6)])
    # Pilars/entrades visuals a la boca.
    pygame.draw.polygon(SCREEN,(72,54,46),[(x,roof),(x+32,roof+40),(x+22,g.ground-6),(x,g.ground-12)])
    pygame.draw.polygon(SCREEN,(72,54,46),[(x+w,roof+4),(x+w-34,roof+44),(x+w-24,g.ground-6),(x+w,g.ground-12)])
    # Zones de llum que entren des del sostre.
    light_offsets=(250,640,1030) + ((1410,) if w>1600 else ())
    for off in light_offsets:
      cx=x+off
      beam=pygame.Surface((150,310),pygame.SRCALPHA)
      pygame.draw.polygon(beam,(255,226,152,26),[(75,0),(35,44),(20,210),(130,210),(115,44)])
      pygame.draw.ellipse(beam,(255,219,132,34),(18,182,114,80))
      SCREEN.blit(beam,(cx-75,roof-4))
      pygame.draw.ellipse(SCREEN,(255,214,120),(cx-34,g.ground-6,68,8),1)
  return 'Cova' if getattr(g,'in_cave',lambda:False)() else name


def dino_visual_floor(g):
  return min([g.ground]+[p['y'] for p in g.platforms
    if p['x']<=DINO_X+27<p['x']+p['w'] and g.y<=p['y']+.5])


def dino_draw_spring(x,y,w,used=False):
  x,y,w=round(x),round(y),round(w)
  dark=(105,31,31); red=(210,49,46) if not used else (145,64,54)
  pygame.draw.rect(SCREEN,dark,(x,y-8,w,13),border_radius=4)
  for xx in range(x+10,x+w-8,20):
    pygame.draw.lines(SCREEN,(168,177,172),False,[(xx,y-4),(xx+5,y-12),(xx+10,y-4)],3)
  pygame.draw.rect(SCREEN,dark,(x,y-17,w,9),border_radius=4)
  pygame.draw.rect(SCREEN,red,(x+2,y-16,w-4,6),border_radius=3)
  pygame.draw.line(SCREEN,(255,155,120),(x+6,y-16),(x+w-6,y-16),2)
  if not used:
    cx=x+w//2
    for yy in (y-38,y-27):
      pygame.draw.lines(SCREEN,(105,31,31),False,[(cx-9,yy+5),(cx,yy-4),(cx+9,yy+5)],5)
      pygame.draw.lines(SCREEN,(255,105,83),False,[(cx-9,yy+5),(cx,yy-4),(cx+9,yy+5)],3)


def dino_draw_platforms(g):
  for p in g.platforms:
    if 'spring_offset' in p:
      sx=p['x']-p['spring_offset']
      if -p['spring_w']<sx<WIDTH: dino_draw_spring(sx,g.ground,p['spring_w'],p.get('spring_used',False))
    x,y,w=round(p['x']),round(p['y']),p['w']
    # Pilars visuals perquè el pont no sembli penjat del no-res.
    for px in range(x+24,x+w,170):
      if -40<px<WIDTH+40:
        pillar_top=y+23
        pillar_h=max(35,g.ground-pillar_top)
        pygame.draw.rect(SCREEN,(96,73,57),(px,pillar_top,14,pillar_h),border_radius=4)
        pygame.draw.rect(SCREEN,(132,101,74),(px+3,pillar_top,5,pillar_h),border_radius=3)
        pygame.draw.rect(SCREEN,(82,61,48),(px-8,g.ground,30,8),border_radius=4)
        for yy in range(pillar_top+18,g.ground-8,56):
          pygame.draw.line(SCREEN,(118,88,66),(px,yy),(px+14,yy),2)
    pygame.draw.rect(SCREEN,(73,49,35),(x,y+8,w,20),border_radius=4)
    pygame.draw.rect(SCREEN,(163,111,61),(x,y+2,w,18),border_radius=4)
    pygame.draw.line(SCREEN,(247,210,137),(x,y+1),(x+w,y+1),4)
    pygame.draw.line(SCREEN,(105,68,42),(x,y+20),(x+w,y+20),2)
    for xx in range(x+9,x+w-6,28):
      pygame.draw.line(SCREEN,(105,68,42),(xx,y+3),(xx,y+19),2)
      pygame.draw.circle(SCREEN,(223,191,128),(xx+6,y+10),2)
    for xx in range(x+16,x+w-10,88):
      pygame.draw.polygon(SCREEN,(93,63,43),[(xx,y+26),(xx+24,y+26),(xx+12,y+39)])
    if -25<x<WIDTH-36:
      pygame.draw.rect(SCREEN,(37,65,55),(x,y-48,37,36),border_radius=7)
      yy=y-30
      pygame.draw.lines(SCREEN,(255,224,134),False,[(x+10,yy+5),(x+18,yy-3),(x+27,yy+5)],3)


def dino_draw_tall(h,g):
  r=dino_rect(h)
  kind='iron' if h['type']=='tall_spire' else 'giant'
  SCREEN.blit(dino_trap_art(kind,r.w,r.h),r.topleft)
  for yy in (r.y-28,r.y-15):
    pts=[(r.centerx-8,yy+5),(r.centerx,yy-3),(r.centerx+8,yy+5)]
    pygame.draw.lines(SCREEN,(45,61,53),False,pts,5)
    pygame.draw.lines(SCREEN,(255,232,157),False,pts,3)


# BUSCAMINES: RESCAT — joc individual, sense recursos externs.
MINE_LEVELS={'mine_easy':('Fàcil',8,10,20),'mine_normal':('Normal',10,18,45),'mine_hard':('Difícil',12,28,85),'mine_classic':('Clàssic',10,18,55),'mine_quick':('Ràpid',6,6,10),'mine_treasure':('Tresors',10,16,60)}

class MinesRun:
  def __init__(self,level='mine_normal'):
    self.level=level if level in MINE_LEVELS else 'mine_normal'
    _,self.n,self.total,self.reward=MINE_LEVELS[self.level]
    self.mines=set(); self.opened=set(); self.flags=set(); self.robots=set(); self.rescued=set()
    self.treasures=set(); self.collected=set(); self.radar_origin=None
    self.counts=[]; self.started=False; self.seconds=0.; self.move_count=0; self.last_move=None
    self.winner=None; self.draw=False; self.rewarded=False; self.shield=False; self.shield_used=False
    self.flag_mode=False; self.hit=None; self.notice='Tria qualsevol casella per començar'; self.notice_timer=0.

  def neighbors(self,i):
    r,c=divmod(i,self.n)
    return [rr*self.n+cc for rr in range(max(0,r-1),min(self.n,r+2)) for cc in range(max(0,c-1),min(self.n,c+2)) if (rr,cc)!=(r,c)]

  def generate(self,i):
    safe={i,*self.neighbors(i)}
    self.mines=set(random.sample([j for j in range(self.n*self.n) if j not in safe],self.total))
    self.counts=[sum(j in self.mines for j in self.neighbors(k)) for k in range(self.n*self.n)]
    self.robots=set() if self.level in ('mine_classic','mine_treasure') else set(random.sample([j for j in range(self.n*self.n) if j not in self.mines and j!=i],3))
    if self.level=='mine_treasure':
      self.treasures=set(random.sample([j for j in range(self.n*self.n) if j not in self.mines and j not in safe],5))
    self.started=True

  def radar_distance(self):
    if self.radar_origin is None or not (self.treasures-self.collected): return None
    r,c=divmod(self.radar_origin,self.n)
    return min(abs(r-j//self.n)+abs(c-j%self.n) for j in self.treasures-self.collected)

  def say(self,text):
    self.notice=text; self.notice_timer=3.

  def flag(self,i):
    if self.winner or not 0<=i<self.n*self.n or i in self.opened: return
    if i in self.flags: self.flags.remove(i)
    elif len(self.flags)<self.total: self.flags.add(i)
    else: self.say('Ja has col·locat totes les banderes'); return
    self.move_count+=1

  def reveal(self,i):
    if self.winner or not 0<=i<self.n*self.n or i in self.flags: return
    if not self.started: self.generate(i)
    if i in self.opened:
      if self.level=='mine_treasure':
        self.radar_origin=i; return
      # Obrir els veïns d'un número quan té les banderes necessàries.
      ns=self.neighbors(i)
      if self.counts[i] and sum(j in self.flags for j in ns)==self.counts[i]:
        for j in ns:
          if j not in self.flags and j not in self.opened: self.reveal(j)
          if self.winner: break
      return
    self.move_count+=1; self.last_move=i
    if i in self.mines:
      if self.shield:
        self.shield=False; self.shield_used=True
        # Allibera una bandera incorrecta si ja s'han gastat totes.
        if len(self.flags)>=self.total:
          self.flags.remove(min(self.flags-self.mines))
        self.flags.add(i); self.say('Escut utilitzat! Mina marcada.'); return
      self.hit=i; self.winner='loss'; return
    if self.level=='mine_treasure': self.radar_origin=i
    todo=[i]
    while todo:
      j=todo.pop()
      if j in self.opened or j in self.flags or j in self.mines: continue
      self.opened.add(j)
      if j in self.treasures:
        self.collected.add(j); self.say(f'Gemma trobada! {len(self.collected)}/5')
      if j in self.robots:
        self.rescued.add(j); self.say(f'Robot rescatat! {len(self.rescued)}/3')
        if len(self.rescued)==3 and not self.shield_used:
          self.shield=True; self.say('Tres robots rescatats! Escut activat.')
      if self.counts[j]==0: todo.extend(k for k in self.neighbors(j) if k not in self.opened and k not in self.flags)
    if self.level=='mine_treasure':
      if len(self.collected)==5: self.winner='win'
    elif len(self.opened)==self.n*self.n-self.total:
      self.winner='win'; self.flags=set(self.mines)

  def update(self,dt):
    if self.started and not self.winner: self.seconds+=max(0,min(.2,dt))
    self.notice_timer=max(0,self.notice_timer-dt)

_MINE_RGBA_DATA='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'
_MINE_RGBA_SIZE=(160, 160)
_MINE_PHOTO=None
_MINE_PHOTO_CACHE = SurfaceCache(24, 24 * 1024 * 1024)
def mine_photo(size,kind='mine',phase=0,opacity=255):
  # RGBA incrustat: no depèn de SDL_image, del directori ni del fitxer PNG.
  global _MINE_PHOTO
  size=max(1,int(size)); key=(size,kind,opacity)
  if key in _MINE_PHOTO_CACHE: return _MINE_PHOTO_CACHE[key]
  try:
    if _MINE_PHOTO is None:
      raw=zlib.decompress(base64.b64decode(_MINE_RGBA_DATA))
      _MINE_PHOTO=pygame.image.fromstring(raw,_MINE_RGBA_SIZE,'RGBA').convert_alpha()
    im=pygame.transform.smoothscale(_MINE_PHOTO,(size,size))
    tint={'rescue':(123,255,207,255),'amber':(255,205,142,255),'treasure':(198,172,255,255)}.get(kind)
    if tint: im.fill(tint,special_flags=pygame.BLEND_RGBA_MULT)
  except Exception as exc:
    # El joc continua encara que falli el carregador o l'escalat d'imatges.
    print('Ratlla: recurs mina, dibuix alternatiu:',repr(exc))
    im=mine_robot(size,'rescue' if kind=='rescue' else 'mine',phase).copy()
  if opacity!=255: im.set_alpha(opacity)
  if len(_MINE_PHOTO_CACHE)>160: _MINE_PHOTO_CACHE.clear()
  _MINE_PHOTO_CACHE[key]=im
  return im


def mine_backdrop(g):
  # Mascotes decoratives al marge: no afecten ni oculten les caselles.
  b,_=mine_board(g)
  palette='treasure' if g.level=='mine_treasure' else 'amber' if g.level=='mine_classic' else 'rescue' if g.level=='mine_quick' else 'mine'
  for center,sz,op in (((63,270),128,118),((635,521),128,118),((65,505),94,65),((635,270),94,65)):
    im=mine_photo(sz,palette,0,op); SCREEN.blit(im,im.get_rect(center=center))

_MINE_ART={}
def mine_robot(size,kind='mine',phase=0):
  # Personatge original, inspirat en una joguina de corda arrodonida.
  key=(size,kind,phase%8)
  if key in _MINE_ART: return _MINE_ART[key]
  s=pygame.Surface((100,100),pygame.SRCALPHA); bob=round(math.sin(phase*math.tau/8)*2)
  body=(37,53,76) if kind=='mine' else (31,105,110)
  edge=(19,29,43); gold=(209,148,49); pale=(255,219,119)
  pygame.draw.ellipse(s,(0,0,0,65),(15,83,72,12))
  pygame.draw.line(s,gold,(26,52+bob),(10,52+bob),6)
  for yy in (42,59):
    pygame.draw.ellipse(s,gold,(3,yy+bob,17,14),5); pygame.draw.arc(s,pale,(3,yy+bob,17,14),0,math.pi,2)
  for x in (31,66):
    pygame.draw.ellipse(s,(121,78,27),(x-9,75+bob,27,16)); pygame.draw.ellipse(s,gold,(x-8,73+bob,25,14)); pygame.draw.ellipse(s,pale,(x-5,74+bob,15,5))
  pygame.draw.circle(s,edge,(51,51+bob),35)
  for r in range(33,0,-1):
    f=(33-r)/33; col=tuple(round(v+(min(255,v+76)-v)*f) for v in body)
    pygame.draw.circle(s,col,(51-round(f*8),51+bob-round(f*9)),r)
  pygame.draw.ellipse(s,(139,170,190),(33,25+bob,14,7))
  pygame.draw.rect(s,(96,124,148),(42,14+bob,20,8),border_radius=3)
  pygame.draw.line(s,(153,185,195),(52,14+bob),(52,7+bob),4)
  pygame.draw.circle(s,(255,197,81) if kind=='mine' else (126,255,203),(52,6+bob),5)
  for x in (54,69):
    pygame.draw.ellipse(s,(242,248,239),(x,38+bob,9,18)); pygame.draw.ellipse(s,(27,42,56),(x+4,42+bob,4,10))
  if kind=='rescue': pygame.draw.arc(s,(188,248,210),(49,56+bob,25,13),math.pi,math.tau,3)
  img=pygame.transform.smoothscale(s,(size,size)); _MINE_ART[key]=img; return img

def mine_icon(center,size,kind='mine',phase=0):
  im=mine_photo(size,kind,0); bob=round(math.sin(phase*math.tau/8)*max(1,size//38)); SCREEN.blit(im,im.get_rect(center=(center[0],center[1]+bob)))

def mine_flag(rect):
  x,y=rect.center; k=max(4,rect.w//5)
  pygame.draw.line(SCREEN,(242,220,162),(x-k,y-k*2),(x-k,y+k*2),max(2,k//3))
  pygame.draw.polygon(SCREEN,(240,115,91),[(x-k,y-k*2),(x+k*2,y-k),(x-k,y)])
  pygame.draw.line(SCREEN,(242,220,162),(x-k*2,y+k*2),(x+k,y+k*2),max(2,k//3))

def mine_board(g):
  cell=min(56,432//g.n); w=cell*g.n
  return pygame.Rect((WIDTH-w)//2,190+(432-w)//2,w,w),cell

def mine_controls():
  return {'menu':pygame.Rect(18,685,100,46),'restart':pygame.Rect(128,685,110,46),'save':pygame.Rect(248,685,90,46),'mode':pygame.Rect(348,685,334,46)}

_MINE_FONTS={}
def mine_number(n,cell):
  if cell not in _MINE_FONTS: _MINE_FONTS[cell]=pygame.font.SysFont('arial',max(16,cell//2),bold=True)
  return _MINE_FONTS[cell].render(str(n),True,((32,74,111),(36,112,81),(180,64,55),(114,66,150),(153,92,37),(30,118,126),(45,52,62),(99,88,70))[n-1])

def mine_tile(rect,opened=False,number=0,flag=False,robot=False,mine=False,hit=False,hover=False,phase=0):
  r=rect.inflate(-4,-4)
  if opened:
    pygame.draw.rect(SCREEN,(223,238,219) if robot else (234,224,196),r,border_radius=6)
    premium_mine_face(r,True,robot)
    if number:
      t=mine_number(number,rect.w); SCREEN.blit(t,t.get_rect(center=r.center))
    if robot: mine_icon((r.right-max(8,r.w//5),r.top+max(8,r.h//5)),max(13,r.w//3),'rescue',phase)
  else:
    pygame.draw.rect(SCREEN,(32,52,57),r.move(0,2),border_radius=6)
    pygame.draw.rect(SCREEN,(83,128,126) if hover else (60,98,98),r,border_radius=6)
    premium_mine_face(r,False,hover)
    pygame.draw.line(SCREEN,(125,166,153),(r.x+5,r.y+3),(r.right-5,r.y+3),2)
    if hit: pygame.draw.rect(SCREEN,(181,89,75),r,border_radius=6)
    if mine: mine_icon(r.center,r.w,'mine',phase)
    elif flag: mine_flag(r)

def mine_gem(center,size,phase=0):
  x,y=center; a=max(5,size//2); b=max(3,a//2)
  pts=[(x-a,y-b),(x-b,y-a),(x+b,y-a),(x+a,y-b),(x,y+a)]
  pygame.draw.polygon(SCREEN,(52,40,95),pts)
  pygame.draw.polygon(SCREEN,(152,103,228),pts,0)
  pygame.draw.polygon(SCREEN,(230,210,255),[(x-a+2,y-b),(x-b,y-a+2),(x,y-b)])
  pygame.draw.polygon(SCREEN,(103,65,178),[(x,y-b),(x+a,y-b),(x,y+a)])
  pygame.draw.polygon(SCREEN,(52,40,95),pts,1)
  if phase%8<3: pygame.draw.circle(SCREEN,(255,249,218),(x-b,y-b-1),2)

def draw_mines(app):
  g=app.game; draw_background('mines'); mine_backdrop(g)
  pygame.draw.rect(SCREEN,(25,44,48),(14,14,672,108),border_radius=18)
  treasure=g.level=='mine_treasure'
  dino_text('BUSCAMINES',(150,40),TITLE_FONT,(249,216,140)); dino_text(('CAÇA DEL TRESOR' if treasure else 'CLÀSSIC' if g.level=='mine_classic' else 'RESCAT · '+MINE_LEVELS[g.level][0]),(150,78),SMALL)
  for x,label,value in ((350,'MINES',str(g.total-len(g.flags))),(480,'TEMPS',f'{int(g.seconds)} s'),(605,'GEMMES' if treasure else 'OBERTES' if g.level=='mine_classic' else 'ROBOTS',f'{len(g.collected)}/5' if treasure else str(len(g.opened)) if g.level=='mine_classic' else f'{len(g.rescued)}/3')):
    dino_text(label,(x,40),SMALL,(178,209,197)); dino_text(value,(x,77),TITLE_FONT)
  pygame.draw.rect(SCREEN,(28,49,50),(25,133,650,43),border_radius=12)
  msg=g.notice if not g.started or g.notice_timer else ('Escut preparat' if g.shield else 'Obre totes les caselles segures' if g.level=='mine_classic' else 'Localitza les mines i rescata els robots')
  if treasure:
    dist=g.radar_distance()
    msg='Troba 5 gemmes · Primer clic segur' if not g.started else 'Totes les gemmes trobades!' if g.winner=='win' else f'Radar: tresor a {dist} passos' if dist is not None else 'Busca les gemmes amagades'
    if g.notice_timer and not g.winner: msg=g.notice+' · '+msg
  guide_fit(msg,(350,154),FONT,(245,222,157),620)
  b,c=mine_board(g); pygame.draw.rect(SCREEN,(24,43,48),b.inflate(20,20),border_radius=12)
  phase=pygame.time.get_ticks()//120%8; mp=mouse_pos()
  for i in range(g.n*g.n):
    y,x=divmod(i,g.n); r=pygame.Rect(b.x+x*c,b.y+y*c,c,c)
    opened=i in g.opened
    mine_tile(r,opened,g.counts[i] if opened else 0,i in g.flags,i in g.rescued,g.winner=='loss' and i in g.mines,g.hit==i,r.collidepoint(mp),phase)
    if treasure and opened:
      if i in g.collected: mine_gem((r.right-10,r.top+10),13,phase)
      if i==g.radar_origin and not g.winner: pygame.draw.rect(SCREEN,(181,126,248),r.inflate(-4,-4),2,border_radius=6)
    if g.winner=='loss' and i in g.flags and i not in g.mines:
      pygame.draw.line(SCREEN,(243,125,100),r.topleft,r.bottomright,3)
  pygame.draw.rect(SCREEN,(26,45,48),(0,640,WIDTH,110))
  guide_fit('Clic: obrir o moure radar · Clic dret: bandera' if treasure else 'Clic: obrir · Clic dret o F: banderes',(350,663),SMALL,(207,228,213),650)
  for k,r in mine_controls().items():
    dino_ui_button(r,{'menu':'Menú','restart':'Reinicia','save':'Desa','mode':'MODE: BANDERES' if g.flag_mode else 'MODE: OBRIR'}[k],k=='mode')

def process_mines(app,events):
  g=app.game
  for e in events:
    if e.type==pygame.KEYDOWN:
      if e.key in (pygame.K_ESCAPE,pygame.K_m): app.leave(); return
      if e.key==pygame.K_r: app.restart(); return
      if e.key==pygame.K_f and not g.winner: g.flag_mode=not g.flag_mode
    elif e.type==pygame.MOUSEBUTTONDOWN and e.button in (1,3):
      if app.result:
        _,a,m=result_buttons()
        if e.button==1 and a.collidepoint(e.pos): app.restart(); return
        if e.button==1 and m.collidepoint(e.pos): app.leave(); return
        continue
      if g.winner: continue
      if e.button==1:
        k=next((k for k,r in mine_controls().items() if r.collidepoint(e.pos)),None)
        if k=='menu': app.leave(); return
        if k=='restart': app.restart(); return
        if k=='save': app.press('save'); return
        if k=='mode': g.flag_mode=not g.flag_mode; continue
      b,c=mine_board(g)
      if b.collidepoint(e.pos):
        i=(e.pos[1]-b.y)//c*g.n+(e.pos[0]-b.x)//c
        if e.button==3 or g.flag_mode: g.flag(i)
        else: g.reveal(i)

GUIDES['mines']=[
 ('Obre caselles','El primer clic i les caselles veïnes són segurs. Els espais buits obren automàticament la zona.','Clica la casella marcada.','open'),
 ('Interpreta números','Cada número indica quantes mines hi ha a les vuit caselles del voltant.','El número 1 indica una mina veïna.','number'),
 ('Marca mines','Clic dret o activa el mode Banderes per marcar una casella sospitosa. Torna a clicar per retirar la bandera.','Marca la casella sospitosa.','flag'),
 ('Rescata robots','Hi ha tres robots amagats en caselles segures. Si els trobes tots, guanyes un escut que et salva d’una mina.','Rescata el tercer robot.','rescue'),
 ('Guanya la partida','Obre totes les caselles segures. No cal marcar totes les mines. Guanya punts de botiga si completes el tauler.','Obre l’última casella segura.','win')]
_mine_old_guide=guide_visual
def guide_visual(kind,tag,reveal,area):
  if kind!='mines': return _mine_old_guide(kind,tag,reveal,area)
  cell=48; x=230; y=200
  mines={0,4,20,24} if tag=='open' else {13}
  target_i=13 if tag=='flag' else 12
  target=(x+(target_i%5)*cell+24,y+(target_i//5)*cell+24)
  opened=set(); flags=set(); robots=set(); shown=set()
  if tag=='open' and reveal: opened=set(range(25))-mines
  elif tag=='number':
    opened={12}; shown={13} if reveal else set()
  elif tag=='flag':
    opened={7,8,9,12,14,17,18,19}; flags={13} if reveal else set()
  elif tag=='rescue':
    opened={6,7,8,11,16,17}; robots={6,17}
    if reveal: opened.add(12); robots.add(12)
  elif tag=='treasure':
    mines={13}; opened={6,7,8,11,12,16,17,18}; flags={13}; target_i=12
    target=(x+2*cell+24,y+2*cell+24)
  elif tag=='win':
    opened=set(range(25))-mines-{12}; flags={13}
    if reveal: opened.add(12)
  for i in range(25):
    rr,cc=divmod(i,5); r=pygame.Rect(x+cc*cell,y+rr*cell,cell,cell)
    number=sum(max(abs(rr-m//5),abs(cc-m%5))==1 for m in mines)
    mine_tile(r,i in opened,number,i in flags,i in robots,i in shown)
    if tag=='treasure' and i==6: mine_gem((r.right-11,r.top+11),15)
    if tag=='treasure' and reveal and i==12: pygame.draw.rect(SCREEN,(181,126,248),r.inflate(-4,-4),3,border_radius=6)
  if tag=='treasure' and reveal: guide_fit('Radar: tresor a 3 passos',(350,465),SMALL,(84,46,138),500)
  if not reveal: guide_target(target,19)
  return target

_mine_previous_menu_icon=draw_menu_icon
def draw_menu_icon(key,a):
  if key in MINE_LEVELS:
    color='treasure' if key=='mine_treasure' else 'amber' if key=='mine_classic' else 'rescue' if key=='mine_quick' else 'mine'
    im=mine_photo(max(12,min(a.w,a.h)-12),color); SCREEN.blit(im,im.get_rect(center=a.center))
    if key=='mine_treasure': mine_gem((a.right-23,a.bottom-20),30)
    return
  return _mine_previous_menu_icon(key,a)

GUIDES['mines'].append(('Caça del tresor','Troba cinc gemmes sense obrir totes les caselles. Clica una casella oberta per moure el radar: els passos es compten en horitzontal i vertical. No hi ha escut.','Activa el radar a la casella marcada.','treasure'))
GUIDES['mines'].append(('Altres missions','El mode Clàssic no té robots ni escut. El mode Ràpid conserva el rescat en un tauler de 6 × 6.','Prova una partida curta.','open'))
ACH += [('mines:first','Primer rescat','Completa una partida de Buscamines.',False,lambda:sum(SAVE['mine_profile']['wins'].values())>=1),('mines:hard','Ment precisa','Completa Buscamines difícil.',False,lambda:SAVE['mine_profile']['wins'].get('mine_hard',0)>=1)]

ACH.append(('mines:treasure','Caçador de tresors','Troba les cinc gemmes en una partida.',False,lambda:SAVE['mine_profile']['wins'].get('mine_treasure',0)>=1))

# BOTIGA — col·lecció de materials, interfície grafit i bronze.
_S_INK=(229,223,211); _S_MUTED=(160,183,179); _S_GOLD=(207,174,119); _S_LINE=(75,110,112)
_S_BG=(21,41,47); _S_PANEL=(33,59,64); _S_ACTIVE=(52,79,85)
_S_CACHE={}

def shop_label(text,pos,font=None,color=_S_INK,maxw=600,center=False):
  font=font or SMALL; s=font.render(str(text),True,color)
  if s.get_width()>maxw:
    s=pygame.transform.smoothscale(s,(maxw,max(1,round(s.get_height()*maxw/s.get_width()))))
  SCREEN.blit(s,s.get_rect(center=pos) if center else pos)

def shop_box(r,fill=_S_PANEL,border=_S_LINE):
  pygame.draw.rect(SCREEN,fill,r); pygame.draw.rect(SCREEN,border,r,1)

def shop_btn(r,label,enabled=True,active=False):
  hover=enabled and r.collidepoint(mouse_pos())
  shop_box(r,_S_ACTIVE if hover or active else _S_PANEL,_S_GOLD if active or hover else _S_LINE)
  shop_label(label,r.center,SMALL,_S_GOLD if active else _S_INK if enabled else _S_MUTED,r.w-12,True)

def shop_back_rect(): return pygame.Rect(22,22,92,36)
def shop_tab_rects():
  return [(pygame.Rect(22+i*132,82,128,36),k,label) for i,(k,label) in enumerate(SHOP_TABS)]
def background_selector_rects(): return pygame.Rect(422,130,34,32),pygame.Rect(644,130,34,32)
def shop_cards(tab,page=0):
  return [(pygame.Rect(22+(i%3)*224,176+(i//3)*215,208,201),key) for i,key in enumerate(list(shop_table(tab))[page*6:page*6+6])]
def shop_page_rects(): return pygame.Rect(235,614,58,32),pygame.Rect(407,614,58,32)
def shop_modal_rects(): return pygame.Rect(32,48,636,654),pygame.Rect(56,643,300,40),pygame.Rect(474,643,170,40)

def material_surface(key,color,size):
  w,h=map(int,size); ck=(key,tuple(color),w,h)
  if ck in _S_CACHE: return _S_CACHE[ck]
  s=pygame.Surface((w,h)); s.fill(color)
  kind=BOARD_THEMES[key].get('material','wood' if key in ('classic','forest','sand') else 'stone' if key=='slate' else 'glass' if key in ('ice','ocean','mint') else 'satin')
  rng=random.Random(734+sum(map(ord,key)))
  def shade(v): return tuple(max(0,min(255,c+v)) for c in color)
  if kind=='wood':
    for y in range(1,h,2):
      pts=[(x,round(y+2*math.sin(x*.07+y*.13)+math.sin(x*.21+y))) for x in range(0,w+5,4)]
      pygame.draw.lines(s,shade(rng.randint(-13,10)),False,pts,1)
  elif kind in ('stone','marble','obsidian'):
    for i in range(max(20,w*h//30)):
      x=rng.randrange(w); y=rng.randrange(h); s.set_at((x,y),shade(rng.randint(-16,15)))
    for i in range(max(2,h//17)):
      y=rng.randrange(h); pts=[(x,round(y+x*.37+math.sin(x*.12+i)*7+math.sin(x*.37)*2)) for x in range(0,w+5,4)]
      pygame.draw.lines(s,shade(-24 if kind=='marble' else 17),False,pts,1)
  elif kind in ('glass','cyber'):
    for y in range(h): pygame.draw.line(s,shade(round(12-24*y/max(1,h-1))),(0,y),(w,y))
    pygame.draw.line(s,shade(36),(1,1),(w-2,1),2)
    if kind=='cyber':
      pygame.draw.rect(s,shade(30),(2,2,w-4,h-4),1)
    else: pygame.draw.line(s,shade(18),(0,h//2),(w//2,0),1)
  else:
    for y in range(h): pygame.draw.line(s,shade(round(7-14*y/max(1,h-1))),(0,y),(w,y))
  if len(_S_CACHE)>150: _S_CACHE.clear()
  _S_CACHE[ck]=s; return s

def shop_scene(area,bk,pk,mk):
  bt=BOARD_THEMES[bk]; st=PIECE_STYLES[pk]; SCREEN.fill((14,20,27),area)
  premium_shop_material(area,bk)
  cell=max(8,min((area.w-46)//8,(area.h-24)//5)); x=area.centerx-cell*4; y=area.centery-cell*5//2
  frame=pygame.Rect(x-5,y-5,cell*8+10,cell*5+12)
  pygame.draw.rect(SCREEN,bt['line'],frame); pygame.draw.rect(SCREEN,_mix(bt['line'],(255,255,255),.25),frame,2)
  for r in range(5):
    for c in range(8):
      col=_mix(bt['bg'],(255,255,255),.5) if (r+c)%2==0 else _mix(bt['bg'],bt['line'],.5)
      SCREEN.blit(material_surface(bk,col,(cell,cell)),(x+c*cell,y+r*cell))
  for c,r in ((2,2),(2,1)):
    mark=MARK_STYLES[mk]['color']; rr=pygame.Rect(x+c*cell,y+r*cell,cell,cell)
    pygame.draw.rect(SCREEN,mark,rr,2)
    if MARK_STYLES[mk].get('symbol')=='rune': pygame.draw.polygon(SCREEN,mark,[(rr.centerx,rr.y+3),(rr.right-3,rr.centery),(rr.centerx,rr.bottom-3),(rr.x+3,rr.centery)],1)
  for c,r,side,k in ((1,1,'b',4),(5,1,'b',2),(6,3,'w',6),(3,3,'w',3),(2,1,'w',1),(4,2,'b',5)):
    fill,border=st[side]; cx=x+c*cell+cell//2; cy=y+r*cell+cell//2
    draw_shadow(cx,cy+cell//3,max(3,cell//3),max(2,cell//10))
    draw_chess_piece(k,cx,cy,cell*.43,fill,border)

def draw_item_visual(tab,key,area,big=False):
  item=shop_table(tab)[key]; eq=SAVE['equipped']; prev=SCREEN.get_clip(); SCREEN.set_clip(area)
  try:
    if tab=='backgrounds':
      SCREEN.blit(background_surface(SHOP_BG_TARGET,key,area.size),area.topleft)
    elif tab in ('boards','pieces','marks','packs'):
      bk,pk,mk=pack_keys(item) if tab=='packs' else (key if tab=='boards' else eq['boards'],key if tab=='pieces' else eq['pieces'],key if tab=='marks' else eq['marks'])
      if tab=='pieces':
        SCREEN.fill((18,26,35),area); st=PIECE_STYLES[pk]; radius=max(8,min(area.h//3,area.w//9)); cy=area.centery
        for i,(side,k) in enumerate((('w',6),('b',2),('w',4))):
          cx=area.x+(i+1)*area.w//4; fill,br=st[side]; draw_shadow(cx,cy+radius,max(5,radius),max(2,radius//4))
          if i==1: draw_disc((cx,cy),fill,br,st["deco"],radius)
          else: draw_chess_piece(k,cx,cy,radius,fill,br)
      else: shop_scene(area,bk,pk,mk)
    elif tab=='fx':
      SCREEN.fill((14,20,30),area)
      if key=='none': shop_label('Sense efecte',area.center,SMALL,(193,211,221),area.w-12,True)
      else: fx_preview(key,area)
    else:
      SCREEN.fill((20,29,39),area); cx,cy=area.center; rr=max(12,min(area.h//4,27))
      field=item['field']; col=_S_GOLD
      if field=='hints':
        pygame.draw.circle(SCREEN,col,(cx,cy-13),rr,3); pygame.draw.line(SCREEN,col,(cx-rr//2,cy+7),(cx+rr//2,cy+7),3)
        pygame.draw.line(SCREEN,col,(cx-rr//3,cy+13),(cx+rr//3,cy+13),3)
      elif field=='undos':
        pygame.draw.arc(SCREEN,col,(cx-rr,cy-rr-12,rr*2,rr*2),-.5,math.pi*1.5,3)
        pygame.draw.polygon(SCREEN,col,[(cx-rr-5,cy-12),(cx-rr+9,cy-23),(cx-rr+9,cy-1)])
      else: shop_label('×2',(cx,cy-13),TITLE_FONT,col,area.w-12,True)
      shop_label(item['big']+' '+item['small'],(cx,area.bottom-17),SMALL,(230,235,240),area.w-8,True)
  finally: SCREEN.set_clip(prev)

def draw_shop_card(rect,tab,key,hover):
  item=shop_table(tab)[key]; price,orig=price_of(tab,key); owned=is_owned(tab,key)
  eq=(SAVE['backgrounds'][SHOP_BG_TARGET]==key if tab=='backgrounds' else all(SAVE['equipped'].get(t)==k for t,k in item['items']) if tab=='packs' and owned else tab in COSMETIC_TABS and SAVE['equipped'][tab]==key)
  locked=not owned and (not pack_req(item)[0] if tab=='packs' else tab!='extras' and not req_check(item.get('req'))[0])
  shop_box(rect,_S_ACTIVE if hover else _S_PANEL,_S_GOLD if eq or hover else _S_LINE)
  preview=pygame.Rect(rect.x+1,rect.y+1,rect.w-2,124); draw_item_visual(tab,key,preview)
  pygame.draw.line(SCREEN,_S_LINE,(rect.x+1,preview.bottom),(rect.right-2,preview.bottom))
  shop_label(item['name'],(rect.x+10,rect.y+132),FONT,_S_INK,rect.w-20)
  status='Equipat' if eq else 'En propietat' if owned else f'{price} pts · Bloq.' if locked else f'{price} punts'
  if orig and not owned and not locked: status+=f' · abans {orig}'
  shop_label(status,(rect.x+10,rect.y+162),SMALL,_S_GOLD if not locked else _S_MUTED,rect.w-20)
  rar,col=rarity(base_price(tab,key)); shop_label(rar,(rect.x+10,rect.y+180),SMALL,_S_MUTED,rect.w-30)
  pygame.draw.line(SCREEN,col,(rect.right-25,rect.bottom-9),(rect.right-10,rect.bottom-9),2)

def draw_shop_detail(app):
  tab,key=app.shop_sel; item=shop_table(tab)[key]; panel,primary,close=shop_modal_rects()
  veil=pygame.Surface((WIDTH,HEIGHT),pygame.SRCALPHA); veil.fill((5,9,13,210)); SCREEN.blit(veil,(0,0)); shop_box(panel,_S_BG,_S_GOLD)
  shop_label(item['name'],(56,68),TITLE_FONT,_S_INK,540); rar,_=rarity(base_price(tab,key)); shop_label(rar,(56,105),SMALL,_S_GOLD)
  area=pygame.Rect(56,134,588,270); draw_item_visual(tab,key,area,True); pygame.draw.rect(SCREEN,_S_LINE,area,1)
  y=420
  for line in wrap_text(item['desc'],SMALL,588)[:4]: shop_label(line,(56,y),SMALL,_S_INK,588); y+=21
  price,orig=price_of(tab,key); owned=is_owned(tab,key)
  if tab=='packs': msg='Inclou: '+', '.join(shop_table(t)[k]['name'] for t,k in item['items']); ok,why=pack_req(item)
  elif tab=='extras': msg=f"En tens: {SAVE['items'][item['field']]}"; ok,why=True,''
  else: msg='Article en propietat' if owned else f'Preu: {price} punts'; ok,why=req_check(item.get('req'))
  for line in wrap_text(msg,SMALL,588)[:2]: shop_label(line,(56,y),SMALL,_S_MUTED,588); y+=21
  if not owned: shop_label(f'Preu actual: {price} punts'+(f' · abans {orig}' if orig else ''),(56,540),SMALL,_S_GOLD,588)
  if not ok and not owned: shop_label(why,(56,562),SMALL,_S_GOLD,588)
  elif not owned and SAVE['points']<price: shop_label(f"Et falten {price-SAVE['points']} punts",(56,562),SMALL,_S_GOLD,588)
  if app.shop_msg and time.time()-app.shop_msg[2]<2.5: shop_label(app.shop_msg[0],(56,606),SMALL,_S_GOLD,588)
  label,enabled=shop_primary(tab,key); shop_btn(primary,label,enabled,enabled); shop_btn(close,'Tanca')

def draw_shop(app):
  # Capes planes, no hi ha botons ni textos dibuixats sobre altres controls.
  global FRAME_COLOR,_FRAME_SURFACE
  draw_background("menu")
  shop_btn(shop_back_rect(),'‹ Enrere'); shop_label('BOTIGA',(130,22),BIG_FONT,_S_INK,360)
  shop_label(f"{SAVE['points']} punts",(587,40),FONT,_S_GOLD,170,True)
  pygame.draw.line(SCREEN,_S_LINE,(22,70),(678,70))
  for r,k,label in shop_tab_rects():
    active=k==app.shop_tab; shop_label(label,r.center,SMALL,_S_GOLD if active else _S_INK,r.w-6,True)
    if active: pygame.draw.line(SCREEN,_S_GOLD,(r.x+8,r.bottom-2),(r.right-8,r.bottom-2),3)
  titles={'backgrounds':'Paisatges','boards':'Materials de tauler','pieces':'Col·lecció de fitxes','marks':'Marques de jugada','fx':'Efectes de victòria'}
  shop_label(titles[app.shop_tab],(22,132),TITLE_FONT,_S_INK,380)
  if app.shop_tab=='backgrounds':
    left,right=background_selector_rects(); shop_btn(left,'‹'); shop_btn(right,'›'); shop_label(BG_TARGETS[SHOP_BG_TARGET],(550,146),SMALL,_S_MUTED,178,True)
  for r,k in shop_cards(app.shop_tab,app.shop_page): draw_shop_card(r,app.shop_tab,k,not app.shop_sel and r.collidepoint(mouse_pos()))
  pages=shop_pages(app.shop_tab); l,r=shop_page_rects(); shop_btn(l,'‹',app.shop_page>0); shop_btn(r,'›',app.shop_page<pages-1); shop_label(f'{app.shop_page+1:02d} / {pages:02d}',(350,630),SMALL,_S_MUTED,110,True)
  pygame.draw.line(SCREEN,_S_LINE,(22,658),(678,658))
  shop_label('Personalitza el teu joc.',(22,672),FONT,_S_INK,656)
  shop_label('Selecciona un article per veure’n la previsualització.',(22,702),SMALL,_S_MUTED,656)
  if app.shop_sel: draw_shop_detail(app)



# FASES 4–5: acabats premium. No canvia les coordenades ni la lògica.
_P_ASSETS=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets')
_P_IMAGE_CACHE = SurfaceCache(120, 48 * 1024 * 1024)
_P_MATERIAL_CACHE = SurfaceCache(160, 32 * 1024 * 1024)
_P_GOLD=(184,149,96)
_P_IVORY=(229,223,211)
_P_MUTED=(160,183,179)
_P_DARK=(21,41,47)
_P_PANEL=(35,59,64)
_P_ACTIVE=(52,79,85)

def premium_image(relative,size):
  size=tuple(map(int,size)); key=(relative,size)
  if key not in _P_IMAGE_CACHE:

    try:
      image=pygame.image.load(os.path.join(_P_ASSETS,relative)).convert()
      _P_IMAGE_CACHE[key]=pygame.transform.smoothscale(image,size)
    except (OSError,pygame.error): return None
  return _P_IMAGE_CACHE[key]

def premium_panel(rect,fill=_P_PANEL,border=_P_GOLD):
  pygame.draw.rect(SCREEN,fill,rect)
  pygame.draw.rect(SCREEN,border,rect,1)
  pygame.draw.line(SCREEN,_mix(border,(255,255,255),.18),(rect.x+1,rect.y+1),(rect.right-2,rect.y+1))

def premium_button(rect,label,enabled=True,accent=False):
  hover=enabled and rect.collidepoint(mouse_pos())
  fill=(_P_GOLD if accent else _P_ACTIVE if hover else _P_PANEL) if enabled else (36,49,51)
  premium_panel(rect,fill,_P_GOLD if enabled and (hover or accent) else (76,105,106))
  col=_P_DARK if accent and enabled else _P_IVORY if enabled else (137,153,152)
  t=SMALL.render(label,True,col)
  if t.get_width()>rect.w-10: t=pygame.transform.smoothscale(t,(max(1,rect.w-10),t.get_height()))
  SCREEN.blit(t,t.get_rect(center=rect.center))

_p_old_background=draw_background

def draw_background(target):
  global FRAME_COLOR,_FRAME_SURFACE
  # Els fons adquirits continuen tenint prioritat. Només el fons automàtic canvia.
  active=globals().get('ACTIVE_BACKGROUND')
  if (SAVE['backgrounds'].get(target,'auto')=='auto' and target in ('morris','c4','chess','go','shogi','mines')) or (target=='menu' and globals().get('_P_SHOP_DRAWING',False)):
    im=premium_image('textures/premium_stage.jpg',SCREEN.get_size())
    if im is not None:
      SCREEN.blit(im,(0,0)); _FRAME_SURFACE=im; FRAME_COLOR=_P_DARK; return
    SCREEN.fill(_P_DARK); _FRAME_SURFACE=None; FRAME_COLOR=_P_DARK; return
  _p_old_background(target)

_p_old_material=material_surface

def material_surface(key,color,size):
  # Respecta la tonalitat de l'article equipat. Les textures són il·luminació relativa.
  kind=BOARD_THEMES[key].get('material','wood' if key in ('classic','forest','sand') else 'stone' if key=='slate' else 'glass' if key in ('ice','ocean','mint') else 'satin')
  material={'wood':'walnut','marble':'marble','obsidian':'obsidian','stone':'natural_stone','glass':'crystal','cyber':'brushed_steel','satin':'brushed_steel'}.get(kind)
  if not material: return _p_old_material(key,color,size)
  ck=(key,tuple(color),tuple(size))
  if ck not in _P_MATERIAL_CACHE:
    tex=premium_image('textures/materials/'+material+'_relief.jpg',size)
    if tex is None: return _p_old_material(key,color,size)
    surf=pygame.Surface(size); surf.fill(color)
    grain=tex.copy(); grain.set_alpha(106 if kind=='wood' else 88)
    surf.blit(grain,(0,0))

    _P_MATERIAL_CACHE[ck]=surf
  return _P_MATERIAL_CACHE[ck]

def premium_board_frame(rect,key,color):
  outer=rect.inflate(22,22); pygame.draw.rect(SCREEN,(10,22,25),outer.move(0,5)); premium_panel(outer,(56,39,29),_P_GOLD)
  SCREEN.blit(material_surface(key,color,rect.size),rect.topleft)
  pygame.draw.rect(SCREEN,_mix(LINE_COLOR,_P_GOLD,.5),rect,2)

_p_old_disc=draw_disc

def draw_disc(pos,fill,border,deco,r):
  x,y=map(int,pos); r=max(2,int(r))
  # Gradient concentric cached per size and colors, retains decoration and original radius.
  key=('disc',tuple(fill),tuple(border),deco,r)
  if key not in _P_IMAGE_CACHE:

    surf=pygame.Surface((2*r+4,2*r+4),pygame.SRCALPHA); c=(r+2,r+2)
    pygame.draw.circle(surf,(*border,255),c,r)
    for k in range(r-1,0,-1):
      t=1-k/r; shade=_mix(_mix(fill,border,.30*(1-t)),(255,255,255),.04+.14*t) if sum(fill)>120 else _mix(fill,(155,166,168),.05+.30*t)
      pygame.draw.circle(surf,shade,c,k)
    pygame.draw.arc(surf,_mix(fill,(255,255,255),.45),(3,3,2*r-2,2*r-2),.55,2.65,1)
    if deco==1 or deco==4: pygame.draw.circle(surf,border,c,max(2,int(r*.63)),1)
    if deco==2: pygame.draw.circle(surf,_lighter(fill),c,max(2,int(r*.38)))
    if deco==3:
      pts=[(round(c[0]+r*.65*math.cos(i*math.tau/6)),round(c[1]+r*.65*math.sin(i*math.tau/6))) for i in range(6)]
      pygame.draw.polygon(surf,_lighter(fill),pts); pygame.draw.polygon(surf,border,pts,1)
    if deco==4:
      for i in range(8): pygame.draw.circle(surf,border,(round(c[0]+r*.75*math.cos(i*math.tau/8)),round(c[1]+r*.75*math.sin(i*math.tau/8))),max(1,r//12))
    _P_IMAGE_CACHE[key]=surf
  SCREEN.blit(_P_IMAGE_CACHE[key],(x-r-2,y-r-2))

def draw_c4_piece(owner,pos,r=32):
  st=current_style(); fill,border=st['c%d'%owner]; draw_disc(pos,fill,border,st['deco'] or 1,r)

_p_old_chess_piece=draw_chess_piece

def draw_chess_piece(kind,cx,cy,size,fill,border):
  _p_old_chess_piece(kind,cx,cy+2,size,_mix(fill,border,.65),border)
  _p_old_chess_piece(kind,cx,cy,size,fill,_mix(border,(190,169,135),.18))

_p_legacy_button=draw_button
def draw_button(rect,label,enabled=True,mouse=None,small=False):
  if globals().get('ACTIVE_BACKGROUND') in ('morris','c4','chess','go','shogi','dino','mines'): premium_button(rect,label,enabled)
  else: _p_legacy_button(rect,label,enabled,mouse,small)

def draw_footer_save(rect,enabled):
  premium_button(rect,'Desar',enabled)

def dino_ui_button(rect,label,accent=False):
  premium_button(rect,label,True,accent)

# Manté el parallax i els sprites originals; afegeix textura només a terra lliure.
_p_old_dino_landscape=dino_landscape

def dino_landscape(g):
  name=_p_old_dino_landscape(g)
  if SAVE['backgrounds'].get('dino','auto')=='auto' and name!='Cova':
    h=max(1,min(650,HEIGHT)-int(g.ground)); tex=premium_image('textures/materials/natural_stone_relief.jpg',(WIDTH,h))
    if tex is not None:
      grain=tex.copy(); grain.set_alpha(43); SCREEN.blit(grain,(0,int(g.ground)))
  return name

_p_old_mine_tile=mine_tile

def mine_tile(rect,opened=False,number=0,flag=False,robot=False,mine=False,hit=False,hover=False,phase=0):
  _p_old_mine_tile(rect,opened,number,flag,robot,mine,hit,hover,phase)
  r=rect.inflate(-4,-4)
  pygame.draw.rect(SCREEN,(116,142,142) if opened else _P_GOLD if hover else (78,119,121),r,1,border_radius=6)

# Aïlla els colors del HUD al joc actiu; no afecta pantalles antigues ni fons comprats.
def _premium_board_renderer(old):
  def render(app):
    global TEXT_COLOR,SOFT_TEXT
    original=(TEXT_COLOR,SOFT_TEXT)
    TEXT_COLOR,SOFT_TEXT=_P_IVORY,_P_MUTED
    try: old(app)
    finally: TEXT_COLOR,SOFT_TEXT=original
  return render

draw_morris=_premium_board_renderer(draw_morris)
draw_c4=_premium_board_renderer(draw_c4)
draw_chess=_premium_board_renderer(draw_chess)
draw_go=_premium_board_renderer(draw_go)
draw_shogi=_premium_board_renderer(draw_shogi)

# Fase 5: nous conjunts amb articles existents. Cap canvi de preu ni descompte originals.
# Els nous packs sense descompte es calculen amb els preus base del catàleg.
_PREMIUM_COLLECTIONS={
 'imperial':('Imperial','marble_stone','gold','gold','coins'),
 'obsidiana':('Obsidiana','obsidian','shadow','rune','stars'),
 'kyoto':('Kyoto','walnut','wood','teal','petals'),
 'industrial':('Industrial','cyber','faceted','cyan','sparks'),
 'arctic':('Arctic','crystal_ice','faceted','blue','snow'),
 'roma':('Antiga Roma','medieval','bronze','rune','stars'),
}
for _ck,(_cn,_cb,_cp,_cm,_cf) in _PREMIUM_COLLECTIONS.items():
  if _ck not in PACKS:
    PACKS[_ck]=dict(name=_cn,disc=0,items=(('boards',_cb),('pieces',_cp),('marks',_cm),('fx',_cf)),desc='Col·lecció '+_cn+' · conjunt d’articles existents, sense descompte addicional.')

def pack_price(pack):
  total=sum(shop_table(t)[k]['price'] for t,k in pack_unowned(pack))
  return total if not pack['disc'] else int(round(total*(1-pack['disc'])/5.0))*5

# Les previsualitzacions són taulers renderitzats amb els materials reals de l'article.
_p_old_shop_box=shop_box

def shop_box(r,fill=_S_PANEL,border=_S_LINE):
  premium_panel(r,fill,border)

def shop_btn(r,label,enabled=True,active=False):
  premium_button(r,label,enabled,active)


def premium_chess_tile(key,color,size,light):
  if key!='classic': return material_surface(key,color,size)
  ck=('chess_classic',bool(light),tuple(size))
  if ck not in _P_MATERIAL_CACHE:
    mat='marble' if light else 'obsidian'
    im=premium_image('textures/materials/'+mat+'.jpg',size)
    if im is None: return material_surface(key,color,size)
    # The original white/black pieces must remain distinct against both squares.
    surf=pygame.Surface(size); surf.fill((200,192,176) if light else (103,103,99)); im=im.copy(); im.set_alpha(112 if light else 91); surf.blit(im,(0,0)); _P_MATERIAL_CACHE[ck]=surf
  return _P_MATERIAL_CACHE[ck]

def premium_dino_horizon(g,name):
  if name not in ('Sabana','Selva','Desert','Vall'): return
  im=premium_image('textures/dino_horizon.jpg',(1400,450))
  if im is None: return
  x=int(g.distance*.045)%1400
  SCREEN.blit(im,(-x,0)); SCREEN.blit(im,(1400-x,0))

def premium_mine_face(rect,opened,alternate):
  if rect.w<10: return
  base=(214,220,208) if opened and alternate else (229,222,203) if opened else (80,120,121) if alternate else (48,78,83)
  ck=('mine',opened,alternate,rect.size)
  if ck not in _P_MATERIAL_CACHE:
    im=premium_image('textures/materials/brushed_steel_relief.jpg',(rect.w-4,rect.h-4))
    if im is None: return
    tile=pygame.Surface((rect.w-4,rect.h-4)); tile.fill(base); grain=im.copy(); grain.set_alpha(56); tile.blit(grain,(0,0)); _P_MATERIAL_CACHE[ck]=tile
  SCREEN.blit(_P_MATERIAL_CACHE[ck],(rect.x+2,rect.y+2))

def premium_shop_material(area,key):
  kind=BOARD_THEMES[key].get('material','wood' if key in ('classic','forest','sand') else 'stone' if key=='slate' else 'glass' if key in ('ice','ocean','mint') else 'satin')
  material={'wood':'walnut','marble':'marble','obsidian':'obsidian','stone':'natural_stone','glass':'crystal','cyber':'brushed_steel','satin':'brushed_steel','jade':'teal_mineral','steel':'brushed_steel','bronze':'engraved_bronze'}.get(kind,'walnut')
  im=premium_image('textures/materials/'+material+'.jpg',area.size)
  if im is not None: SCREEN.blit(im,area.topleft)

_p_old_shop_draw=draw_shop
_P_SHOP_DRAWING=False
def draw_shop(app):
  global _P_SHOP_DRAWING
  if app.shop_tab not in dict(SHOP_TABS):
    app.shop_tab,app.shop_page,app.shop_sel="backgrounds",0,None
  if app.shop_sel and app.shop_sel[0] not in dict(SHOP_TABS): app.shop_sel=None
  _P_SHOP_DRAWING=True
  try:
    # Botiga amb fons propi i llegibilitat independent del fons general equipat.
    _p_old_shop_draw(app)
  finally: _P_SHOP_DRAWING=False


# Fase 6 — perfils, dades històriques i miniatures de partides.
import ratlla_profile as _profile_ui
_profile_previous_draw=App.draw_extra
_profile_previous_process=App.process_extra

def profile_draw(app):
  if app.state not in ('stats','achievements','saves'): return _profile_previous_draw(app)
  p=getattr(app,'_profile_painter',None)
  if p is None or p.surface is not SCREEN: p=app._profile_painter=_profile_ui.PygamePainter(pygame,SCREEN)
  mouse=mouse_pos()
  if app.state=='stats': _profile_ui.statistics(p,SAVE,GAMES,LEVELS,GAME_TITLES,LEVEL_INFO,MINE_LEVELS,getattr(app,'stats_tab',0),mouse)
  elif app.state=='achievements':
    refresh_achievements(); _profile_ui.achievement_screen(p,SAVE,ACH,GAMES,LEVELS,app.page,mouse,draw_achievement_medal)
  else: _profile_ui.slots_screen(p,SAVE,GAME_TITLES,LEVEL_INFO,app.page,mouse,app.save_mode,app.slot,getattr(app,'delete_pending',None),decode_state,is_locked)

def profile_process(app,events):
  if app.state not in ('stats','achievements','saves'): return _profile_previous_process(app,events)
  hit=lambda r,pos: pygame.Rect(r).collidepoint(pos)
  for e in events:
    if (e.type==pygame.KEYDOWN and e.key in (pygame.K_ESCAPE,pygame.K_m)) or (e.type==pygame.MOUSEBUTTONDOWN and e.button==1 and hit(_profile_ui.BACK,e.pos)):
      app.delete_pending=None; extra_back(app); return
    if e.type!=pygame.MOUSEBUTTONDOWN or e.button!=1: continue
    if app.state=='stats':
      for i,r in enumerate(_profile_ui.TABS):
        if hit(r,e.pos): app.stats_tab=i; return
    else:
      pages=(len(ACH)+6)//7 if app.state=='achievements' else 2
      if hit(_profile_ui.PREV,e.pos): app.page=max(0,app.page-1); app.delete_pending=None; return
      if hit(_profile_ui.NEXT,e.pos): app.page=min(pages-1,app.page+1); app.delete_pending=None; return
      if app.state=='saves':
        for j,i in enumerate(range(app.page*5,app.page*5+5)):
          y=125+j*108; slot=SAVE['slots'][i]
          if slot and hit((486,y+55,178,32),e.pos):
            if getattr(app,'delete_pending',None)==i:
              SAVE['slots'][i]=None
              if app.slot==i: app.slot=None
              app.delete_pending=None; write_save()
            else: app.delete_pending=i
            return
          if hit((486,y+12,178,32),e.pos):
            app.delete_pending=None
            if app.save_mode and (slot is None or app.slot==i): save_slot(app,i)
            elif not app.save_mode and slot: load_slot(app,i)
            return
        app.delete_pending=None

App.draw_extra=profile_draw
App.process_extra=profile_process


# Retocs aprovats 4/5, mantenint les pantalles de perfil de fase 6.
from collections import OrderedDict
_F45_ALPHA=OrderedDict()
def f45_alpha(path,size):
  key=(path,tuple(size))
  if key not in _F45_ALPHA:
    try: _F45_ALPHA[key]=pygame.transform.smoothscale(pygame.image.load(os.path.join(_P_ASSETS,path)).convert_alpha(),size)
    except (OSError,pygame.error): return None
  _F45_ALPHA.move_to_end(key)
  if len(_F45_ALPHA)>180: _F45_ALPHA.popitem(last=False)
  return _F45_ALPHA[key]

def c4_premium_colors(owner):
  if SAVE['equipped']['pieces']=='classic':
    return ((185,135,67),(103,67,32)) if owner==1 else ((36,115,124),(16,56,64))
  return current_style()['c%d'%owner]

def draw_c4_piece(owner,pos,r=32):
  if SAVE['equipped']['pieces']=='classic':
    im=f45_alpha('gameplay/c4_disc%d.png'%owner,(2*r+2,2*r+2))
    if im is not None:
      SCREEN.blit(im,im.get_rect(center=(round(pos[0]),round(pos[1])))); return
  fill,border=c4_premium_colors(owner); draw_disc(pos,fill,border,current_style()['deco'] or 1,r)

_f45_prev_c4_surface=c4_board_surface
def c4_board_surface():
  if SAVE['equipped']['boards']=='classic':
    im=f45_alpha('gameplay/c4_board.png',(C4_COLS*C4_CELL,C4_ROWS*C4_CELL))
    if im is not None:return im
  return _f45_prev_c4_surface()

def c4_premium_frame():
  r=pygame.Rect(C4_X0-12,C4_Y0-10,C4_COLS*C4_CELL+24,C4_ROWS*C4_CELL+20)
  pygame.draw.rect(SCREEN,(11,20,22),r.move(0,5),border_radius=10)
  for i,col in enumerate(((85,49,27),(178,124,65),(230,180,106),(125,82,43),(60,38,25))):
    pygame.draw.rect(SCREEN,col,r.inflate(-i*2,-i*2),2,border_radius=10)
  for c in range(C4_COLS):
    for row in range(C4_ROWS):
      cx,cy=c4_cell_center(c,row)
      pygame.draw.circle(SCREEN,(21,22,20),(cx,cy),33)
      pygame.draw.circle(SCREEN,(31,27,23),(cx,cy),30)
      pygame.draw.arc(SCREEN,(73,49,32),(cx-30,cy-30,60,60),.12,math.pi-.12,2)

# Una sola ambientació per a Dino. Les muntanyes animades ja no es dibuixen amb el fons fotogràfic.
_f45_old_dino_landscape=dino_landscape
def premium_dino_horizon(g,name):
  return None

def dino_landscape(g):
  name,top,bottom,far,near,sand,ink=dino_stage(g)
  if SAVE['backgrounds'].get('dino','auto')!='auto':
    return _f45_old_dino_landscape(g)
  image=premium_image('gameplay/dino_'+name+'.jpg',(2000,int(g.ground)))
  if image is None:
    return _f45_old_dino_landscape(g)
  offset=int(g.distance*.09)%2000
  SCREEN.blit(image,(-offset,0));SCREEN.blit(image,(2000-offset,0))
  ground=premium_image('gameplay/dino_ground.jpg',(1400,max(1,HEIGHT-int(g.ground))))
  if ground is not None:
    x=int(g.distance)%1400;SCREEN.blit(ground,(-x,int(g.ground)));SCREEN.blit(ground,(1400-x,int(g.ground)))
  else: pygame.draw.rect(SCREEN,sand,(0,int(g.ground),WIDTH,HEIGHT-int(g.ground)))
  # Caves remain actual game segments, no collision geometry changes.
  for c in getattr(g,'caves',[]):
    x,w=round(c['x']),round(c['w']);roof=c.get('roof',178)
    if x>=WIDTH or x+w<=0:continue
    left=max(0,x);right=min(WIDTH,x+w);cw=max(1,right-left)
    stone=premium_image('textures/materials/natural_stone.jpg',(WIDTH,max(1,int(g.ground))))
    if stone is not None:SCREEN.blit(stone,(left,0),(0,0,cw,int(g.ground)))
    else:pygame.draw.rect(SCREEN,(37,28,24),(left,0,cw,int(g.ground)))
    pygame.draw.rect(SCREEN,(35,28,24),(left,roof+32,cw,max(1,int(g.ground)-roof-32)))
    pygame.draw.line(SCREEN,(100,76,54),(left,roof+32),(right,roof+32),3)
  return 'Cova' if getattr(g,'in_cave',lambda:False)() else name

# Texture on the existing articulated sprites, so skins and twelve-frame animations survive.
_f45_dino_sprite=dino_skin_sprite
_F45_DINO_GRAIN={}
def dino_skin_sprite(pose,phase,skin):
  key=(pose,int(phase)%12,skin)
  if key in _F45_DINO_GRAIN:return _F45_DINO_GRAIN[key]
  orig=_f45_dino_sprite(pose,phase,skin)
  grain=premium_image('gameplay/dino_skin_grain.png',orig.get_size())
  if grain is None:return orig
  surf=orig.copy()
  # Pixel modulation retains the original alpha, silhouettes, colours and motion.
  for y in range(surf.get_height()):
    for x in range(surf.get_width()):
      c=orig.get_at((x,y))
      if c[3]:
        v=(grain.get_at((x,y))[0]-128)*.28
        surf.set_at((x,y),tuple(max(0,min(255,round(c[i]+v))) for i in range(3))+(c[3],))
  _F45_DINO_GRAIN[key]=surf
  return surf

_f45_animated_original=dino_animated_image
def dino_animated_image(pose,phase,skin,size):
  # Sprite cutout preserves the position of the feet; motion remains driven by the original engine.
  frame=int(phase)%12 if pose=='run' else 2 if pose in ('rise','jump') else 8 if pose in ('fall','land','hit') else 0
  target=(int(size[0]),max(1,int(size[1]*.77)))
  im=f45_alpha('gameplay/runner_%d_%d.png'%(skin,frame),target)
  if im is None:return _f45_animated_original(pose,phase,skin,size)
  return im

_f45_side_label=side_label
def side_label(kind,p):
  if kind=='c4':
    if SAVE['equipped']['pieces']=='classic':return 'Bronze' if p==1 else 'Petroli'
    return 'Fitxes 1' if p==1 else 'Fitxes 2'
  return _f45_side_label(kind,p)

_f45_old_item_visual=draw_item_visual
_F45_COLLECTION_ART={'imperial','obsidiana','kyoto','industrial','atelier','arctic','roma'}
def draw_item_visual(tab,key,area,big=False):
  if tab=='packs' and key in _F45_COLLECTION_ART:
    if not big:
      im=premium_image('shop/'+key+'.jpg',area.size)
      if im is not None: SCREEN.blit(im,area.topleft); return
    else:
      # Swatches plus real render of the equipped board/pieces, not a painted UI.
      top=pygame.Rect(area.x,area.y,area.w,62)
      im=premium_image('shop/'+key+'.jpg',top.size)
      if im is not None: SCREEN.blit(im,top.topleft)
      _f45_old_item_visual(tab,key,pygame.Rect(area.x,area.y+64,area.w,area.h-64),True)
      return
  _f45_old_item_visual(tab,key,area,big)

# Stable rarity reflects the full pack's base value, not remaining items owned.
_f45_base_price=base_price
def base_price(tab,key):
  if tab=='packs':
    pack=PACKS[key];return sum(shop_table(t)[k]['price'] for t,k in pack['items'])
  return _f45_base_price(tab,key)

_f45_original_hazard=dino_draw_hazard
def dino_draw_hazard(h,g):
  if h.get('warn',0)>0:return
  if h['type'] in ('rock','log'):
    r=dino_rect(h)
    im=f45_alpha('gameplay/'+h['type']+'.png',r.size)
    if im is not None:
      SCREEN.blit(im,r.topleft);return
  _f45_original_hazard(h,g)

# Re-equip a fully owned pack for free, without altering its acquisition rules.
_f45_prev_shop_action=App.shop_action
_f45_prev_shop_primary=shop_primary
def shop_primary(tab,key):
  if tab not in dict(SHOP_TABS): return ('No disponible',False)
  if tab=='packs' and is_owned(tab,key):
    active=all(SAVE['equipped'].get(t)==k for t,k in PACKS[key]['items'])
    return ('Equipat' if active else 'Equipar col·lecció',not active)
  return _f45_prev_shop_primary(tab,key)
def _f45_pack_equip(app,tab,key):
  if tab not in dict(SHOP_TABS): return app.shop_say('Categoria no disponible',False)
  if tab=='packs' and is_owned(tab,key):
    for t,k in PACKS[key]['items']:SAVE['equipped'][t]=k
    apply_theme();write_save();return app.shop_say('Col·lecció equipada!')
  return _f45_prev_shop_action(app,tab,key)
App.shop_action=_f45_pack_equip

# FASE 7 — preferències compatibles, so opcional i transicions no bloquejants.
from ratlla_audio import Audio
_audio7=Audio(pygame)
def prefs7(): return SAVE['preferences_v7']
def motion7(): return prefs7()['motion']
_menu7=App.menu_def
def _menu_prefs7(self):
  title,sub,opts,hint=_menu7(self)
  if self.state=='settings':
    p=prefs7(); opts=opts[:-1]+[
      ('sound_v7','SO: '+('ACTIU' if p['sound'] else 'SILENCI'),'Efectes sonors del joc',True),
      ('volume_v7',f"VOLUM: {p['volume']}%",'Prem per variar el volum',True),
      ('motion_v7','ANIMACIONS: '+('ACTIVES' if p['motion'] else 'REDUÏDES'),'Transicions i efectes visuals',True),opts[-1]]
    sub='Regles de Morris, so i animacions'
  return title,sub,opts,hint
App.menu_def=_menu_prefs7

_sync7=App.sync_anim
def _sync_anim7(self):
  _sync7(self)
  if not motion7(): self.anim=None
App.sync_anim=_sync_anim7
_fx7=fx_draw
def fx_draw(fx,animate=True):
  if motion7(): _fx7(fx,animate)

# Render actual interactive diagrams, not a screenshot of an unrelated game.
_guide_visual7=guide_visual
_guide_progress7=1.0
def guide_visual(kind,tag,reveal,area):
  if kind=='c4':
    c=41; x=350-7*c//2; y=189
    panel=pygame.Rect(x-7,y-7,7*c+14,6*c+14)
    premium_panel(panel,(83,50,31),_P_GOLD)
    tex=premium_image('textures/materials/walnut.jpg',(panel.w-4,panel.h-4))
    if tex: SCREEN.blit(tex,(panel.x+2,panel.y+2))
    row=[1,1,1,0,2,2,0] if tag=='win' else [2,2,2,0,1,1,0] if tag=='block' else [1,2,0,0,0,1,2]
    col=2 if tag=='drop' else 3
    if reveal and _guide_progress7>=1: row[col]=1
    for r in range(6):
      for j in range(7):
        pos=(x+j*c+c//2,y+r*c+c//2); v=row[j] if r==5 else 0
        pygame.draw.circle(SCREEN,(29,29,24),pos,18)
        pygame.draw.circle(SCREEN,(184,149,96),pos,18,1)
        if v: draw_disc(pos,(210,160,91) if v==1 else (42,108,117),(104,68,36) if v==1 else (23,52,57),1,15)
    target=(x+col*c+c//2,y+5*c+c//2)
    if reveal and _guide_progress7<1:
      falling=(target[0],round(y+20+(target[1]-y-20)*_guide_progress7**2))
      draw_disc(falling,(210,160,91),(104,68,36),1,15)
    if not reveal: guide_arrow((target[0],y+9),(target[0],target[1]-19)); guide_target(target)
    elif tag=='win' and _guide_progress7>=1: pygame.draw.line(SCREEN,(255,238,178),(x+c//2,target[1]),target,3)
    return target
  if kind=='dino':
    r=pygame.Rect(75,195,550,246); im=premium_image('gameplay/dino_Vall.jpg',(550,193)); ground=premium_image('gameplay/dino_ground.jpg',(550,53))
    if im: SCREEN.blit(im,r.topleft)
    if ground: SCREEN.blit(ground,(75,388))
    else: pygame.draw.rect(SCREEN,(103,77,49),(75,388,550,53))
    if tag=='modes':
      premium_panel(pygame.Rect(120,263,460,100)); guide_fit('Infinit · Sprint · Expedició',(350,298),FONT,_P_IVORY); guide_fit('Sense límit · 60 s · 120 s',(350,332),SMALL,_P_MUTED); return (350,320)
    if tag in ('lanes','upper'):
      pygame.draw.rect(SCREEN,(93,62,38),(285,270,305,20)); dino_draw_spring(220,388,54,False)
    if tag=='coins':
      for i in range(3):
        if not reveal: pygame.draw.circle(SCREEN,(218,174,82),(310+i*36,320),10)
    elif tag not in ('lanes','upper'):
      dino_draw_hazard({'type':'jeep' if tag=='double' else 'rock','x':310 if tag=='double' else 330,'y':339 if tag=='double' else 360,'w':96 if tag=='double' else 45,'h':49 if tag=='double' else 28,'warn':0},type('Example',(),{'move_count':0})())
    if tag=='upper': dino_draw_hazard({'type':'rock','x':510,'y':242,'w':34,'h':28},type('Example',(),{'move_count':0})())
    px,py=((390,270) if tag in ('lanes','upper') else (365,304)) if reveal else (160,388)
    if reveal and _guide_progress7<1:
      q=_guide_progress7; px=round(160+(px-160)*q); py=round(388+(py-388)*q-58*math.sin(math.pi*q))
    spr=dino_animated_image('jump' if reveal else 'run',0,0,(95,78)); SCREEN.blit(spr,spr.get_rect(midbottom=(px,py)))
    if not reveal: guide_arrow((205,350),(290,285)); guide_target((350,320))
    return (350,320)
  return _guide_visual7(kind,tag,reveal,area)

def guide_target(pos,r=19):
  pulse=round(3*(1+math.sin(time.monotonic()*5))) if motion7() else 0
  pygame.draw.circle(SCREEN,(40,151,107),pos,r,3)
  if pulse: pygame.draw.circle(SCREEN,(184,149,96),pos,r+pulse+3,1)

_guide_process7=guide_process
def guide_process(app,events):
  before=(app.demo,getattr(app,'guide_reveal',False))
  _guide_process7(app,events)
  after=(app.demo,getattr(app,'guide_reveal',False))
  if before!=after:
    app._guide_anim_start=time.monotonic()
    _audio7.play('move' if after[1] else 'select',prefs7())

def draw_guide_screen(app):
  global _guide_progress7, FRAME_COLOR, _FRAME_SURFACE
  FRAME_COLOR=_P_DARK; _FRAME_SURFACE=None
  SCREEN.fill(_P_DARK); bg=premium_image('home/background.jpg',(WIDTH,HEIGHT))
  if bg is not None: SCREEN.blit(bg,(0,0))
  draw_button(back_button_rect(),'< Enrere')
  lessons=GUIDES[app.kind]; i=max(0,min(len(lessons)-1,app.demo)); title,desc,prompt,tag=lessons[i]
  reveal=bool(app.demo>=0 and getattr(app,'guide_reveal',False))
  guide_fit('TUTORIAL · '+GAME_TITLES[app.kind],(350,81),TITLE_FONT,_P_IVORY)
  guide_fit(f'{i+1} / {len(lessons)}  ·  {title}',(350,117),FONT,_P_GOLD)
  bar=pygame.Rect(100,140,500,8); pygame.draw.rect(SCREEN,_P_PANEL,bar); pygame.draw.rect(SCREEN,_P_GOLD,(bar.x,bar.y,round(bar.w*(i+1)/len(lessons)),bar.h))
  panel=pygame.Rect(*_GUIDE_PANEL); pygame.draw.rect(SCREEN,(237,224,196),panel); pygame.draw.rect(SCREEN,_P_GOLD,panel,2)
  t=min(1,max(0,(time.monotonic()-getattr(app,'_guide_anim_start',-100))/0.42)) if motion7() else 1
  _guide_progress7=t
  try: app.guide_target=guide_visual(app.kind,tag,reveal,panel)
  finally: _guide_progress7=1.0
  if reveal and t<1 and app.kind not in ('c4','dino'):
    # Crossfade from the actual previous diagram; hitboxes remain unchanged.
    final=SCREEN.subsurface(panel).copy()
    pygame.draw.rect(SCREEN,(237,224,196),panel); guide_visual(app.kind,tag,False,panel)
    final.set_alpha(round(255*t)); SCREEN.blit(final,panel.topleft)
  for j,line in enumerate(wrap_text(desc,FONT,580)): guide_fit(line,(350,500+j*25),FONT,_P_IVORY,580)
  guide_fit('Exemple resolt. Continua quan vulguis.' if reveal else prompt,(350,624),SMALL,_P_MUTED,590)
  rects=guide_rects(); draw_button(rects['prev'],'Anterior',i>0); draw_button(rects['reveal'],'Repetir exemple' if reveal else 'Veure exemple'); draw_button(rects['next'],'Següent' if i+1<len(lessons) else 'Acabar')

# Passive event observer: no changes to scores, input handling or turns.
_process7=App.process
_update7=App.update
_bot7=App.bot_step
_draw7=App.draw
def _snapshot7(app):
  g=app.game
  return (app.state,app.kind,id(g),getattr(g,'move_count',0),getattr(g,'turn',None),bool(app.result),SAVE['points'],tuple(SAVE['achievements']),tuple(sorted(SAVE['equipped'].items())),getattr(app,'home_selected',None),len(getattr(g,'opened',[])),len(getattr(g,'flags',[])))
def _feedback7(app,before):
  after=_snapshot7(app); p=prefs7()
  if before[0]!=after[0]:
    app._transition7=time.monotonic(); _audio7.play('select',p)
  elif before[9]!=after[9]: _audio7.play('select',p)
  if not before[5] and after[5] and app.result:
    _audio7.play('win' if app.result.get('color')==COLOR_WIN else 'result',p)
  elif after[0]=='play' and app.kind!='dino' and before[2]==after[2] and (after[3]>before[3] or after[10:]!=before[10:]):
    _audio7.play('metal' if app.kind in ('c4','mines') else 'stone' if app.kind=='go' else 'move',p)
  if after[0]=='shop' and (after[6]<before[6] or after[8]!=before[8]): _audio7.play('purchase',p)
  new=[k for k in after[7] if k not in before[7]]
  if new:
    names={k:n for k,n,*_ in ACH}; app._achievement7=(time.monotonic(),names.get(new[-1],new[-1])); _audio7.play('achievement',p)
def _process_feedback7(self,events):
  if any(e.type in (pygame.KEYDOWN,pygame.MOUSEBUTTONDOWN) for e in events): _audio7.unlock()
  b=_snapshot7(self); _process7(self,events); _feedback7(self,b)
def _update_feedback7(self):
  b=_snapshot7(self); _update7(self); _feedback7(self,b)
def _bot_feedback7(self):
  b=_snapshot7(self); _bot7(self); _feedback7(self,b)
App.process=_process_feedback7; App.update=_update_feedback7; App.bot_step=_bot_feedback7
_veil7={}
def _draw_feedback7(self):
  _draw7(self)
  now=time.monotonic(); size=SCREEN.get_size()
  age=now-getattr(self,'_transition7',-100)
  if motion7() and 0<=age<.16:
    if size not in _veil7:
      _veil7[size]=pygame.Surface(size); _veil7[size].fill(_P_DARK)
    veil=_veil7[size]; veil.set_alpha(round(105*(1-age/.16))); SCREEN.blit(veil,(0,0))
  toast=getattr(self,'_achievement7',None)
  if toast and 0<=now-toast[0]<3.2:
    w=min(390,size[0]-24); r=pygame.Rect(size[0]-w-12,66,w,65)
    premium_panel(r,_P_DARK,_P_GOLD); guide_fit('ASSOLIMENT DESBLOQUEJAT',(r.centerx,r.y+16),SMALL,_P_GOLD,w-12); guide_fit(toast[1],(r.centerx,r.y+43),FONT,_P_IVORY,w-12)
App.draw=_draw_feedback7



# Revisió 2 — fons i cosmètics funcionals, i millores de Dino.
_v2_old_background_surface=background_surface
def background_surface(target,key=None,size=(WIDTH,HEIGHT),fit=False):
  key=key if key is not None else SAVE['backgrounds'].get(target,'auto')
  ck=('v2',target,key,tuple(size),fit)
  if ck in _BACKGROUND_CACHE: return _BACKGROUND_CACHE[ck]
  filename=BACKGROUND_THEMES.get(key,{}).get('image') if key!='auto' else None
  if key=='auto': path='textures/premium_stage.jpg' if target!='menu' else 'home/background.jpg'
  elif filename: path='backgrounds/'+filename
  else: return _v2_old_background_surface(target,key,size)
  try:
    photo=pygame.image.load(os.path.join(_P_ASSETS,path)).convert()
    iw,ih=photo.get_size();w,h=size
    # Purchased photos keep their entire composition, with neutral margins.
    scale=min(w/iw,h/ih) if fit and key!='auto' else max(w/iw,h/ih)
    pw,ph=max(1,round(iw*scale)),max(1,round(ih*scale))
    photo=pygame.transform.smoothscale(photo,(pw,ph)); surf=pygame.Surface(size);surf.fill(_P_DARK);surf.blit(photo,((w-pw)//2,(h-ph)//2))
    if w>600 or h>300:
      tint=pygame.Surface(size,pygame.SRCALPHA);tint.fill((12,27,31,125));surf.blit(tint,(0,0))
    if len(_BACKGROUND_CACHE)>40: _BACKGROUND_CACHE.clear()
    _BACKGROUND_CACHE[ck]=surf;return surf
  except (OSError,pygame.error):return _v2_old_background_surface(target,key,size)

_FRAME_VIEW_KEY = None
_FRAME_VIEW = None

def draw_background(target):
  global FRAME_COLOR,_FRAME_SURFACE,_FRAME_VIEW_KEY,_FRAME_VIEW
  FRAME_COLOR=_P_DARK; _FRAME_SURFACE=None
  if target=='dino':
    SCREEN.fill(_P_DARK); return
  if target=='menu':
    if globals().get('_P_SHOP_DRAWING',False):
      im=premium_image('textures/premium_stage.jpg',SCREEN.get_size())
      SCREEN.fill(_P_DARK)
      if im is not None: SCREEN.blit(im,(0,0))
    else:
      SCREEN.blit(background_surface(target,size=SCREEN.get_size(),fit=True),(0,0))
    return
  # Render a single full-display photograph and use the corresponding central
  # region behind the logical board. Outer and inner backgrounds are aligned.
  display=pygame.display.get_surface()
  size=display.get_size(); logical=SCREEN.get_size()
  _,view,_=_persistent_sidebar.layout(size,logical)
  key=(target,SAVE['backgrounds'].get(target,'auto'),size,logical,view)
  if key!=_FRAME_VIEW_KEY or _FRAME_VIEW is None:
    frame=background_surface(target,size=size,fit=True)
    crop=frame.subsurface(view)
    middle=pygame.transform.smoothscale(crop,logical)
    _FRAME_VIEW=(frame,middle); _FRAME_VIEW_KEY=key
  _FRAME_SURFACE,middle=_FRAME_VIEW
  SCREEN.blit(middle,(0,0))
  # Browser body remains neutral; never publish a game image into CSS.

# Keep each board's geometry but use its own material, not a recoloured flat fill.
_v2_old_material=material_surface
_V2_BOARD_MAT={'classic':'walnut','forest':'walnut','ocean':'teal_mineral','cherry':'walnut','lavender':'crystal','sand':'natural_stone','mint':'teal_mineral','peach':'walnut','ice':'crystal','slate':'natural_stone','rose':'marble','sunset':'engraved_bronze','walnut':'walnut','marble_stone':'marble','obsidian':'obsidian','cyber':'brushed_steel','medieval':'natural_stone','crystal_ice':'crystal','jade_inlay':'teal_mineral','steel_forged':'brushed_steel','bronze_inlay':'engraved_bronze','onyx_glass':'obsidian'}
def material_surface(key,color,size):
  mat=_V2_BOARD_MAT.get(key); ck=('v2mat',key,tuple(color),tuple(size))
  if not mat:return _v2_old_material(key,color,size)
  if ck not in _P_MATERIAL_CACHE:
    im=premium_image('textures/materials/'+mat+'.jpg',size)
    if im is None:return _v2_old_material(key,color,size)
    surf=pygame.Surface(size);surf.fill(color);grain=im.copy();grain.set_alpha(115 if key not in ('bronze_inlay','jade_inlay','steel_forged','onyx_glass') else 155);surf.blit(grain,(0,0))
    if len(_P_MATERIAL_CACHE)>160:_P_MATERIAL_CACHE.clear()
    _P_MATERIAL_CACHE[ck]=surf
  return _P_MATERIAL_CACHE[ck]

# Textured pieces used by the shop, Morris, Go, chess and Connect Four.
_v2_old_disc=draw_disc
_v2_old_chess=draw_chess_piece
_v2_old_c4=draw_c4_piece
_V2_PIECES={k for k in PIECE_STYLES}
def _v2_style_side(fill,border,deco=None):
  active=SAVE['equipped']['pieces']; order=[active]+[k for k in PIECE_STYLES if k!=active]
  for k in order:
    st=PIECE_STYLES[k]
    if deco is not None and st['deco']!=deco:continue
    for side in ('w','b','c1','c2'):
      if tuple(st[side][0])==tuple(fill) and tuple(st[side][1])==tuple(border):return k,side
  return None

def draw_disc(pos,fill,border,deco,r):
  found=_v2_style_side(fill,border,deco)
  if found:
    k,side=found; im=f45_alpha('pieces/'+k+'_'+side+'.png',(int(2*r+3),int(2*r+3)))
    if im is not None:SCREEN.blit(im,im.get_rect(center=tuple(map(round,pos))));return
  _v2_old_disc(pos,fill,border,deco,r)

def draw_c4_piece(owner,pos,r=32):
  k=SAVE['equipped']['pieces']
  if k=='classic':return _v2_old_c4(owner,pos,r)
  im=f45_alpha('pieces/'+k+'_c'+str(owner)+'.png',(2*r+2,2*r+2))
  if im is not None:SCREEN.blit(im,im.get_rect(center=tuple(map(round,pos))));return
  _v2_old_c4(owner,pos,r)

# Chess silhouettes retain recognisable identities. Raster texture inside the silhouette.
_V2_CHESS_CACHE={}
def draw_chess_piece(kind,cx,cy,size,fill,border):
  global SCREEN
  found=_v2_style_side(fill,border)
  if not found:return _v2_old_chess(kind,cx,cy,size,fill,border)
  k,side=found; n=max(8,int(size)); ck=(kind,k,side,n)
  if ck not in _V2_CHESS_CACHE:
    d=2*n+10; old=SCREEN; mask=pygame.Surface((d,d),pygame.SRCALPHA); SCREEN=mask
    try:_v2_old_chess(kind,d//2,d//2,n,fill,border)
    finally:SCREEN=old
    im=f45_alpha('pieces/'+k+'_'+side+'.png',(d,d))
    if im is not None:
      # Preserve outline and original silhouette; only non-transparent pixels receive texture.
      for y in range(d):
        for x in range(d):
          c=mask.get_at((x,y)); t=im.get_at((x,y))
          if c[3] and t[3] and sum(c[:3])>sum(border)+20:
            mask.set_at((x,y),tuple(round(c[i]*.39+t[i]*.61) for i in range(3))+(c[3],))
    if len(_V2_CHESS_CACHE)>240:_V2_CHESS_CACHE.clear()
    _V2_CHESS_CACHE[ck]=mask
  im=_V2_CHESS_CACHE[ck];SCREEN.blit(im,im.get_rect(center=(round(cx),round(cy))))

# Different last-move shapes, not just different colours.
def v2_mark(center,r,key=None):
  key=key or SAVE['equipped']['marks'];item=MARK_STYLES[key];shape=item.get('symbol');c=item['color'];x,y=map(round,center);r=int(r)
  if shape=='compass':
    for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
      a=(x+dx*r,y+dy*r);b=(x+dx*(r-9)-dy*4,y+dy*(r-9)+dx*4);d=(x+dx*(r-9)+dy*4,y+dy*(r-9)-dx*4);pygame.draw.polygon(SCREEN,c,[a,b,d])
  elif shape=='brackets':
    for dx,dy in ((1,1),(-1,1),(1,-1),(-1,-1)):
      a=(x+dx*r,y+dy*r);pygame.draw.lines(SCREEN,c,False,[(a[0]-dx*9,a[1]),a,(a[0],a[1]-dy*9)],3)
  elif shape=='orbit':
    pygame.draw.circle(SCREEN,c,(x,y),r,2);pygame.draw.circle(SCREEN,c,(x,y),max(3,r-7),1)
  elif shape=='rune':pygame.draw.polygon(SCREEN,c,[(x,y-r),(x+r,y),(x,y+r),(x-r,y)],2)
  else:pygame.draw.circle(SCREEN,c,(x,y),r,2)

_v2_morris=draw_morris; _v2_go=draw_go; _v2_chessboard=draw_chess

def draw_morris(app):
  _v2_morris(app);g=app.game
  if g.last_move and not app.anim and MARK_STYLES[SAVE['equipped']['marks']].get('symbol'):v2_mark(POINT_POSITIONS[g.last_move[1]],27)
def draw_go(app):
  _v2_go(app);g=app.game
  if isinstance(g.last_move,int) and MARK_STYLES[SAVE['equipped']['marks']].get('symbol'):v2_mark(go_xy(g.last_move),28)
def draw_chess(app):
  _v2_chessboard(app);g=app.game
  if g.last_move and MARK_STYLES[SAVE['equipped']['marks']].get('symbol'):
    for sq in g.last_move:
      x,y=chess_pos(sq,app.chess_flip());v2_mark((x+CH_SQ//2,y+CH_SQ//2),CH_SQ//2-4)

_v2_c4_board=draw_c4
def draw_c4(app):
  _v2_c4_board(app);g=app.game
  if g.last_move and not app.anim and MARK_STYLES[SAVE['equipped']['marks']].get('symbol'):v2_mark(c4_cell_center(*g.last_move),29)

_v2_shogi=draw_shogi
_v2_shogi_piece=shogi_piece
_V2_SHOGI={}
def shogi_piece(p,rect,small=False):
  k=SAVE['equipped']['pieces']; st=PIECE_STYLES[k]; side='w' if p>0 else 'b';w,h=rect.size;ck=(k,p>0,w,h)
  if ck not in _V2_SHOGI:
    surf=pygame.Surface((w,h),pygame.SRCALPHA); x,y=w//2,h//2;rw=w//2-3;rh=h//2-3;sign=1 if p>0 else -1
    pts=[(x,y-sign*rh),(x+rw,y-sign*(rh//2)),(x+rw-3,y+sign*rh),(x-rw+3,y+sign*rh),(x-rw,y-sign*(rh//2))]
    fill,border=st[side];pygame.draw.polygon(surf,fill,pts);pygame.draw.polygon(surf,border,pts,2)
    tex=f45_alpha('pieces/'+k+'_'+side+'.png',(w,h))
    if tex is not None:
      for yy in range(h):
        for xx in range(w):
          c=surf.get_at((xx,yy));t=tex.get_at((xx,yy))
          if c[3] and t[3] and tuple(c[:3])==tuple(fill):surf.set_at((xx,yy),tuple(round(c[i]*.42+t[i]*.58) for i in range(3))+(255,))
    if len(_V2_SHOGI)>160:_V2_SHOGI.clear()
    _V2_SHOGI[ck]=surf
  SCREEN.blit(_V2_SHOGI[ck],rect.topleft)
  icon_size=max(14,min(w,h)-(16 if small else 12));icon=_shogi_icon_surface(abs(p),icon_size,abs(p)>=9)
  if p<0:icon=pygame.transform.rotate(icon,180)
  # pale backing improves readability of the original black kanji on dark pieces.
  if sum(st[side][0])<270:
    pygame.draw.ellipse(SCREEN,(218,207,177),pygame.Rect(rect.centerx-icon_size//2,rect.centery-icon_size//2,icon_size,icon_size))
  SCREEN.blit(icon,icon.get_rect(center=(rect.centerx,rect.centery+(1 if small else 2))))

def draw_shogi(app):
  _v2_shogi(app); g=app.game
  if g.last_move and MARK_STYLES[SAVE['equipped']['marks']].get('symbol'):
    sq=g.last_move[1];r,c=divmod(sq,9);v2_mark((SH_X+c*SH_CELL+SH_CELL//2,SH_Y+r*SH_CELL+SH_CELL//2),SH_CELL//2-3)

_v2_old_fx=fx_draw
_V2_FX={'aurora','celestial','gold_rain'}
def fx_draw(fx,animate=True):
  style=fx['style']
  if style not in _V2_FX:return _v2_old_fx(fx,animate)
  if not motion7() and animate:return
  now=time.monotonic(); t=now if animate else 1.25; x,y,w,h=fx['box'];cx=x+w//2;cy=y+h//2
  if style=='aurora':
    for i in range(5):
      r=round((.14+((t*.13+i*.17)%1)*.58)*min(w,h));r=max(8,r);pygame.draw.arc(SCREEN,((76,180,151),(143,219,191),(198,222,173))[i%3],(cx-r,cy-r,r*2,r*2),.2+i*.25,math.pi*1.55+i*.19,2)
  elif style=='celestial':
    for i in range(18):
      a=i*2.39996;r=min(w,h)*(.12+.31*((i*17)%19)/18);px=round(cx+math.cos(a)*r);py=round(cy+math.sin(a)*r);sz=max(3,round(5+3*math.sin(t*2+i)));pygame.draw.polygon(SCREEN,(230,219,177),[(px,py-sz),(px+2,py-2),(px+sz,py),(px+2,py+2),(px,py+sz),(px-2,py+2),(px-sz,py),(px-2,py-2)])
    pygame.draw.circle(SCREEN,(182,163,113),(cx,cy),round(min(w,h)*.28),1)
  else:
    for i in range(30):
      px=x+int((i*.618%1)*w);py=y+int(((i*.381+t*.38)%1)*h);pygame.draw.line(SCREEN,(214,167,84),(px,py),(px-4,py+12),2);pygame.draw.circle(SCREEN,(255,224,153),(px,py),2)

_v2_old_visual=draw_item_visual
def draw_item_visual(tab,key,area,big=False):
  if tab=='pieces':
    prev=SCREEN.get_clip();SCREEN.set_clip(area)
    try:
      SCREEN.fill((22,39,43),area);size=max(12,min(area.h-16,area.w//3-6));
      for i,side in enumerate(('w','b')):
        im=f45_alpha('pieces/'+key+'_'+side+'.png',(size,size))
        if im is None:return _v2_old_visual(tab,key,area,big)
        SCREEN.blit(im,im.get_rect(center=(area.x+(i+1)*area.w//3,area.centery)))
    finally:SCREEN.set_clip(prev)
    return
  if tab=='marks' and MARK_STYLES[key].get('symbol'):
    SCREEN.fill((26,44,48),area);v2_mark(area.center,max(15,min(area.h,area.w)//3),key);return
  if tab=='boards':
    # Show the actual material across the full card rather than tiny identical chessboards.
    SCREEN.blit(material_surface(key,BOARD_THEMES[key]['bg'],area.size),area.topleft)
    pygame.draw.rect(SCREEN,BOARD_THEMES[key]['line'],area.inflate(-8,-8),3)
    cell=max(6,min((area.w-20)//8,(area.h-16)//8)); x=area.centerx-cell*4;y=area.centery-cell*4
    pygame.draw.rect(SCREEN,BOARD_THEMES[key]['line'],(x-4,y-4,cell*8+8,cell*8+8))
    for j in range(8):
      for i in range(8):
        col=_mix(BOARD_THEMES[key]['bg'],(240,234,219) if (i+j)%2==0 else BOARD_THEMES[key]['line'],.56)
        SCREEN.blit(material_surface(key,col,(cell,cell)),(x+i*cell,y+j*cell))
    pygame.draw.rect(SCREEN,(184,149,96),(x-2,y-2,cell*8+4,cell*8+4),1)
    return
  return _v2_old_visual(tab,key,area,big)

# Dino: real cycle of articulated legs; no frozen photo cutout.
def dino_animated_image(pose,phase,skin,size):
  key=('v2',pose,int(phase)%12,skin,tuple(size))
  if key not in _DINO_ANIM_SCALE:
    if len(_DINO_ANIM_SCALE)>300:_DINO_ANIM_SCALE.clear()
    anim_pose='run' if pose=='run' else 'jump' if pose in ('rise','jump') else 'fall' if pose in ('fall','hit','land') else 'idle'
    source=f45_alpha('gameplay/v2_runner_%d_%s_%d.png'%(skin,anim_pose,int(phase)%12 if anim_pose=='run' else 0),(int(size[0]*1.32),max(1,int(size[1]*.86))))
    if source is None:source=pygame.transform.smoothscale(dino_skin_sprite(pose,phase,skin),size)
    target=source;w,h=target.get_size();outline=pygame.Surface((w+4,h+4),pygame.SRCALPHA)
    # A light rim plus a dark shadow around the alpha silhouette.
    # SDL colour multiplication replaces the per-pixel Python loop.
    rim=target.copy()
    rim.fill((255,255,255,166),special_flags=pygame.BLEND_RGBA_MULT)
    rim.fill((215,191,129,0),special_flags=pygame.BLEND_RGBA_MAX)
    rim.fill((215,191,129,255),special_flags=pygame.BLEND_RGBA_MIN)
    for dx,dy in ((0,2),(4,2),(2,0),(2,4)):outline.blit(rim,(dx,dy))
    outline.blit(target,(2,2));_DINO_ANIM_SCALE[key]=outline
  return _DINO_ANIM_SCALE[key]

def dino_landscape(g):
  global FRAME_COLOR,_FRAME_SURFACE
  name,top,bottom,far,near,sand,ink=dino_stage(g); ground=int(g.ground)
  custom=SAVE['backgrounds'].get('dino','auto')
  if custom!='auto': image=background_surface('dino',custom,(WIDTH,ground),fit=True)
  else:image=premium_image('gameplay/dino_'+name+'.jpg',(840,ground))
  if image is not None:
    offset=0 if custom!='auto' else round(70+65*math.sin(g.distance*.00013));SCREEN.blit(image,(-offset,0))
  else:SCREEN.fill((58,76,74))
  # The lower play lane is deliberately darker and quieter than the backdrop.
  ck=('dino_lane',ground)
  if ck not in _P_IMAGE_CACHE:
    lane=pygame.Surface((WIDTH,ground),pygame.SRCALPHA)
    for yy in range(ground):pygame.draw.line(lane,(14,27,30,round(100*max(0,(yy-ground*.48)/(ground*.52)))),(0,yy),(WIDTH,yy))
    _P_IMAGE_CACHE[ck]=lane
  SCREEN.blit(_P_IMAGE_CACHE[ck],(0,0))
  # No horizontal or vertical distortion of a low-resolution screenshot.
  tile=premium_image('gameplay/dino_ground.jpg',(2048,130));x=int(g.distance)%2048
  if tile is not None:
    SCREEN.blit(tile,(-x,ground));SCREEN.blit(tile,(2048-x,ground))
  else:pygame.draw.rect(SCREEN,(110,87,56),(0,ground,WIDTH,HEIGHT-ground))
  pygame.draw.line(SCREEN,(196,183,116),(0,ground),(WIDTH,ground),1)
  for c in getattr(g,'caves',[]):
    x,w=round(c['x']),round(c['w']);roof=c.get('roof',178);left=max(0,x);right=min(WIDTH,x+w)
    if right<=left:continue
    rock=premium_image('textures/materials/natural_stone.jpg',(WIDTH,roof+32))
    if rock:SCREEN.blit(rock,(left,0),(0,0,right-left,roof+32))
    pygame.draw.line(SCREEN,(151,130,97),(left,roof+32),(right,roof+32),3)
  FRAME_COLOR=_P_DARK;_FRAME_SURFACE=None
  return 'Cova' if getattr(g,'in_cave',lambda:False)() else name

_v2_hazard=dino_draw_hazard
def dino_draw_hazard(h,g):
  if h.get('warn',0)>0:return
  r=dino_rect(h)
  if r.right<0 or r.left>WIDTH:return
  _v2_hazard(h,g)
  # Clear, subtle safety-colour chevron; the actual collision rectangle is unchanged.
  x=r.centerx;y=r.y-8
  pygame.draw.lines(SCREEN,(18,29,30),False,[(x-7,y-5),(x,y+2),(x+7,y-5)],5)
  pygame.draw.lines(SCREEN,(255,205,116),False,[(x-7,y-5),(x,y+2),(x+7,y-5)],2)

# Keep the runner inside the same hitbox while showing actual movement on every stride.
_v2_draw_player=dino_draw_player
# Existing phase is based on distance, not wall-clock; the original articulated frames now animate.

def draw_result(app):
  res=app.result; panel,again,menu=result_buttons(); title=res['title'];col=res.get('color',COLOR_DRAW)
  win=col==COLOR_WIN;loss=col==COLOR_LOSE;accent=(205,166,98) if win else (205,111,103) if loss else (153,189,188)
  veil=pygame.Surface((WIDTH,HEIGHT),pygame.SRCALPHA);veil.fill((8,17,20,155));SCREEN.blit(veil,(0,0))
  if getattr(app,'fx',None):fx_draw(app.fx)
  pygame.draw.rect(SCREEN,(12,24,29),panel.move(0,6),border_radius=6);premium_panel(panel,(25,45,49),accent)
  top=pygame.Rect(panel.x+2,panel.y+2,panel.w-4,82);pygame.draw.rect(SCREEN,(46,60,54) if win else (58,40,42) if loss else (40,57,61),top)
  pygame.draw.line(SCREEN,accent,(panel.x+16,panel.y+82),(panel.right-16,panel.y+82),2)
  guide_fit('RESULTAT DE LA PARTIDA',(panel.centerx,panel.y+19),SMALL,accent,panel.w-25)
  guide_fit(title,(panel.centerx,panel.y+51),RES_FONT,_P_IVORY,panel.w-28)
  for i,line in enumerate(res.get('lines',[])[:6]):
    y=panel.y+100+i*25
    if i%2==0:pygame.draw.rect(SCREEN,(32,53,57),(panel.x+18,y-12,panel.w-36,24))
    guide_fit(line,(panel.centerx,y),FONT,_P_IVORY,panel.w-45)
  for rect,label in ((again,'Torna a jugar (R)'),(menu,'Menú (M)')):premium_button(rect,label,True,rect==again)

import ratlla_academy as _academy
_academy.install(globals())

async def main():
  import traceback
  clock = pygame.time.Clock()
  configure_browser()
  SCREEN.fill((27,45,43))
  dino_text('RATLLA',(350,325),BIG_FONT,(248,221,137))
  dino_text('Carregant els jocs…',(350,383),FONT)
  present()
  await asyncio.sleep(0)
  app = None
  try:
    app = App()
    while app.running:
      app.frame_dt = min(0.1, clock.tick(60) / 1000.0)
      events = pygame.event.get()
      events = _persistent_sidebar.route(pygame, app, events, SIDEBAR_VIEW, VIEW)
      events = [pygame.event.Event(e.type, {**e.dict, "pos": logical_pos(e.pos)})
                if hasattr(e, "pos") else e for e in events]
      app.process(events)
      app.update()
      app.draw()
      present(app)
      app.bot_step()
      await asyncio.sleep(0)
  except Exception as exc:
    traceback.print_exc()
    select_screen(False)
    # Mostra la causa sense esborrar les dades desades ni quedar en negre.
    detail=type(exc).__name__+': '+str(exc)
    print('RATLLA ERROR:',detail)
    while True:
      clock.tick(30)
      events=pygame.event.get()
      if any(e.type==pygame.QUIT for e in events): break
      SCREEN.fill((29,43,43))
      dino_text('RATLLA',(350,210),BIG_FONT,(248,221,137))
      dino_text('Error en carregar el joc',(350,275),TITLE_FONT)
      import textwrap
      for i,line in enumerate(textwrap.wrap(detail,52)[:6]):
        guide_fit(line,(350,332+i*25),SMALL,(248,211,158),650)
      dino_text('Fes una captura d’aquest error.',(350,525),FONT)
      dino_text('Actualitza la pàgina per tornar a provar.',(350,565),SMALL)
      present()
      await asyncio.sleep(0)
  pygame.quit()
  sys.exit()


if __name__ == "__main__":
  asyncio.run(main())
