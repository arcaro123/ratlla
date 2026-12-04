"""Stratego: classic hidden-rank board game with a fair local opponent."""
import random
import time
from collections import Counter
import ratlla_home as home

N=None
SIZE=10
LAKES=frozenset((r,c) for r in (4,5) for c in (2,3,6,7))
# 40 tokens per side; 0 flag, 11 immobile bomb, 1 spy, 2 scout.
COUNTS={0:1,1:1,2:8,3:5,4:4,5:4,6:4,7:3,8:2,9:1,10:1,11:6}
NAMES={0:"Bandera",1:"Espia",2:"Explorador",3:"Miner",4:"Sergent",5:"Tinent",6:"Capità",7:"Major",8:"Coronel",9:"General",10:"Mariscal",11:"Bomba"}
SYMBOLS={0:"B",11:"X"}
LEVELS=("easy","medium","hard","impossible")
LEVEL_NAMES=("Fàcil","Mitjà","Difícil","Impossible")
DIRS=((1,0),(-1,0),(0,1),(0,-1))
HUMAN=1
BOT=2
STATES=("stratego_menu","stratego_diff","stratego_setup","stratego_play","stratego_result","stratego_guide")
BACK=(24,695,180,40)
AUTO=(220,695,210,40)
START=(446,695,230,40)
MENU_PLAY=(24,575,652,54)
MENU_GUIDE=(24,637,652,42)
LEVEL_RECTS=[(24+i*165,278,157,48) for i in range(4)]
BOARD=(24,126,45)
BLUE=(64,108,159);RED=(155,76,66);GREEN=(127,188,144)

def army():return [rank for rank,count in COUNTS.items() for _ in range(count)]
def deploy(side,rng):
    rows=list(range(6,10)) if side==HUMAN else list(range(4))
    back=9 if side==HUMAN else 0
    cells=[(r,c) for r in rows for c in range(10)]
    flag=(back,rng.choice((0,1,3,6,8,9)))
    out={flag:0}
    near=[(flag[0]+dr,flag[1]+dc) for dr,dc in DIRS if (flag[0]+dr,flag[1]+dc) in cells]
    rng.shuffle(near)
    for p in near[:2]:out[p]=11
    remaining=army();remaining.remove(0)
    for v in out.values():
        if v==11:remaining.remove(11)
    rng.shuffle(remaining)
    for p,v in zip([p for p in cells if p not in out],remaining):out[p]=v
    return out

def combat(a,b):
    if b==0:return 1
    if b==11:return 1 if a==3 else -1
    if a==1 and b==10:return 1
    return (a>b)-(a<b)

class Game:
    def __init__(self,seed=None):
        self.rng=random.Random(seed)
        self.board={}
        self.turn=HUMAN;self.winner=None;self.draw=False
        self.moves=0;self.revealed=set();self.moved=set();self.captured={1:Counter(),2:Counter()}
        self.last=None;self.last_event="";self.history=Counter();self.reset_army(HUMAN);self.reset_army(BOT)
    def reset_army(self,side):
        self.board={p:v for p,v in self.board.items() if v[0]!=side}
        self.board.update({p:(side,v) for p,v in deploy(side,self.rng).items()})
    def swap(self,a,b):
        if a in self.board and b in self.board and self.board[a][0]==self.board[b][0]==HUMAN:
            self.board[a],self.board[b]=self.board[b],self.board[a];return True
        return False
    def legal_from(self,p,side):
        piece=self.board.get(p)
        if not piece or piece[0]!=side or piece[1] in (0,11):return []
        result=[]
        for dr,dc in DIRS:
            for n in range(1,10 if piece[1]==2 else 2):
                q=(p[0]+dr*n,p[1]+dc*n)
                if not (0<=q[0]<10 and 0<=q[1]<10) or q in LAKES:break
                occupant=self.board.get(q)
                if occupant:
                    if occupant[0]!=side:result.append(q)
                    break
                result.append(q)
        return result
    def legal(self,side):
        return [(p,q) for p in self.board if self.board[p][0]==side for q in self.legal_from(p,side)]
    def key(self):
        return (self.turn,tuple(sorted(self.board.items())))
    def play(self,p,q):
        if self.winner or self.draw or q not in self.legal_from(p,self.turn):return False
        side,rank=self.board[p];enemy=self.board.get(q)
        known=p in self.revealed
        self.board.pop(p);self.revealed.discard(p);self.moved.discard(p)
        self.last=(p,q);self.moves+=1
        self.last_event=""
        if enemy:
            es,er=enemy;result=combat(rank,er)
            self.last_event=NAMES[rank]+" contra "+NAMES[er]+": "+("guanya l'atacant" if result>0 else "guanya el defensor" if result<0 else "empat")
            self.revealed.discard(q);self.moved.discard(q)
            if result>=0:
                self.board.pop(q);self.captured[es][er]+=1
            if result<=0:self.captured[side][rank]+=1
            if result>0:
                self.board[q]=(side,rank);self.revealed.add(q);self.moved.add(q)
                if er==0:self.winner=side
            elif result<0:self.revealed.add(q)
        else:
            self.board[q]=(side,rank);self.moved.add(q)
            if known or abs(p[0]-q[0])+abs(p[1]-q[1])>1:self.revealed.add(q)
        self.turn=3-side
        if not self.winner and not self.legal(self.turn):self.winner=side
        key=self.key();self.history[key]+=1
        if not self.winner and (self.history[key]>=3 or self.moves>=600):self.draw=True
        return True

def choose(g,level):
    moves=g.legal(BOT)
    if not moves:return None
    # The opponent never reads an unrevealed enemy's rank. Estimate the
    # distribution from public captures and exclude immobile ranks if moved.
    known=Counter(v for p,(side,v) in g.board.items() if side==HUMAN and p in g.revealed)
    unseen={v:max(0,n-g.captured[HUMAN][v]-known[v]) for v,n in COUNTS.items()}
    enemies=[p for p,(side,_) in g.board.items() if side==HUMAN]
    ownflag=next((p for p,(side,v) in g.board.items() if side==BOT and v==0),None)
    def dist(a,b):return abs(a[0]-b[0])+abs(a[1]-b[1])
    def value(r):return 12 if r==0 else 4 if r==11 else 1+r*.6
    def attack(r,q):
        if q in g.revealed:
            er=g.board[q][1];return 1000 if er==0 else (value(er)+3 if combat(r,er)>0 else value(er)-value(r) if combat(r,er)==0 else -value(r)-3)
        weights={v:n for v,n in unseen.items() if n and (q not in g.moved or v not in (0,11))}
        total=sum(weights.values()) or 1
        return sum(n*((15 if v==0 else value(v)+2) if combat(r,v)>0 else value(v)-value(r) if combat(r,v)==0 else -value(r)-2) for v,n in weights.items())/total
    def score(m):
        p,q=m;r=g.board[p][1]
        target=g.board.get(q)
        v=0.25*(q[0]-p[0])+.06*(4.5-abs(q[1]-4.5))
        if enemies:v+=.45*(min(dist(p,e) for e in enemies)-min(dist(q,e) for e in enemies))
        if target:v+=attack(r,q)*(1.3 if level!="easy" else .85)
        if level in ("hard","impossible"):
            for e in enemies:
                if dist(e,q)!=1 or e==q:continue
                if e in g.revealed:
                    er=g.board[e][1]
                    if er not in (0,11) and combat(er,r)>=0:v-=value(r)*.75
                else:v-=.15*value(r)
            if ownflag and any(dist(e,ownflag)<=3 for e in enemies):
                v+=.35*(dist(p,ownflag)-dist(q,ownflag))
            if r==3 and q[0]>=6:v+=.3
        if g.last and q==g.last[0]:v+=.08
        v+=g.rng.random()*({"easy":1.3,"medium":.55,"hard":.18,"impossible":.02}[level])
        return v
    return max(moves,key=score)

def hit(pos):
    x,y,c=BOARD;px,py=pos
    if x<=px<x+10*c and y<=py<y+10*c:return ((py-y)//c,(px-x)//c)
def cell(p):
    x,y,c=BOARD;return (x+p[1]*c,y+p[0]*c,c,c)
def btn(p,r,label,mouse,active=False,enabled=True):
    p.rect(r,home.GOLD if active and enabled else home.ACTIVE if enabled and home.contains(r,mouse) else home.SIDE,home.GOLD if enabled else home.LINE)
    p.text(label,r[0]+r[2]//2,r[1]+(r[3]-20)//2,19,home.SIDE if active and enabled else home.IVORY if enabled else home.DIM,"bold",align="center",maxw=r[2]-10)
def base(p,title,sub):
    p.image("stratego_background.jpg",(0,0,700,750));p.rect((0,0,700,105),(19,35,39))
    p.line((24,104),(676,104),home.GOLD,1)
    p.text("RATLLA / ESTRATÈGIA",24,12,16,home.GOLD,"bold")
    p.text(title,24,35,36,home.IVORY,"serif",maxw=652);p.text(sub,24,79,19,home.MUTED,maxw=652)
def setup(app):
    app._st_game=Game();app._st_selected=None;app._st_due=0;app.state="stratego_setup"
def mode_options():
    return [("local","JUGAR EN LOCAL","No disponible en aquest joc de rangs ocults",False),("bot","CONTRA L'ORDINADOR","Tria la dificultat del rival",True),("online","JUGAR EN LÍNIA","Crea una sala privada o entra amb un codi",bool(N["HAS_JS"])),("guide","COM ES JUGA","Regles i demostració",True)]

def menu(app):
    app._st_level=getattr(app,"_st_level","medium");app.state="stratego_menu"
def draw(app):
    N["select_screen"](False)
    p=getattr(app,"_st_painter",None)
    if p is None or p.surface is not N["SCREEN"]:
        p=app._st_painter=home.PygamePainter(N["pygame"],N["SCREEN"])
    mouse=N["mouse_pos"]()
    state=app.state
    if state in ("stratego_menu","stratego_diff"):
        import ratlla_secondary as secondary
        if state=="stratego_menu":
            opts=mode_options();title="Stratego";sub="Tria el mode de joc";screen="modes"
        else:
            opts=[(k,name.upper(),desc,True) for k,name,desc in zip(LEVELS,LEVEL_NAMES,("Exploració i moviments senzills","Prioritza captures i avanç","Anticipa amenaces i protegeix peces","Màxima força del motor local"))]
            title="Dificultat";sub="Com de fort vols el bot?";screen="diff"
        secondary.render(p,screen,"stratego",title,sub,opts,"Tria una opció",N["SAVE"]["points"],N["UNLOCK_POINTS"],mouse,N["pygame"].mouse.get_pressed()[0])
        return
    if state=="stratego_guide":
        base(p,"Regles de Stratego","Captura la bandera del rival o deixa'l sense moviments.")
        for i,line in enumerate(("Cada jugador col·loca 40 fitxes en les quatre files pròpies.","Les fitxes mòbils avancen una casella en vertical o horitzontal.","L'explorador (2) pot avançar diverses caselles en línia recta.","Les zones d'aigua no es poden travessar.","En un enfrontament, el rang superior guanya; iguals s'eliminen.","El miner (3) supera la bomba; altres fitxes hi perden.","L'espia (1) supera el mariscal (10) si l'espia inicia el duel.","Bandera i bomba no es mouen. Capturar la bandera guanya.","A RATLLA, tres repeticions o 600 moviments donen taules.")):
            p.text(line,24,132+i*43,20,home.IVORY,maxw=652)
        btn(p,BACK,"Torna",mouse);return
    g=app._st_game;selected=app._st_selected;setup_mode=state=="stratego_setup";result=state=="stratego_result"
    title="Prepara la formació" if setup_mode else "Partida finalitzada" if result else "Stratego"
    base(p,title,"Intercanvia dues fitxes blaves." if setup_mode else "Tu: blau · Rival: vermell · "+LEVEL_NAMES[LEVELS.index(app._st_level)])
    targets=g.legal_from(selected,HUMAN) if selected is not None and not setup_mode else []
    # Brushed-brass frame with coordinates. The textured board is cached
    # once and remains aligned to the original click geometry.
    bx,by,cs=BOARD
    p.rect((bx-7,by-7,10*cs+14,10*cs+14),(16,28,30),home.GOLD,2)
    p.rect((bx-3,by-3,10*cs+6,10*cs+6),(50,59,48),home.LINE,1)
    p.image("stratego_board.jpg",(bx,by,10*cs,10*cs))
    for j in range(10):
        p.text(chr(65+j),bx+j*cs+cs//2,by-17,12,home.MUTED,"bold",align="center")
        p.text(str(10-j),bx-12,by+j*cs+15,12,home.MUTED,align="center")
    for r in range(10):
        for c in range(10):
            q=(r,c);x,y,w,h=cell(q)
            piece=g.board.get(q)
            if piece and not (setup_mode and piece[0]==BOT):
                side,rank=piece;shown=side==HUMAN or q in g.revealed or result
                pg=p.pg
                face=BLUE if side==HUMAN else RED
                dark=home.mix(face,(12,20,24),.46)
                light=home.mix(face,(237,216,169),.22)
                pg.draw.rect(p.surface,(19,31,31),(x+5,y+7,w-9,h-9),border_radius=5)
                pg.draw.rect(p.surface,dark,(x+4,y+3,w-9,h-9),border_radius=5)
                pg.draw.rect(p.surface,face,(x+6,y+5,w-13,h-13),border_radius=4)
                p.line((x+9,y+7),(x+w-11,y+7),light,2)
                pg.draw.rect(p.surface,home.mix(face,home.GOLD,.55),(x+4,y+3,w-9,h-9),1,border_radius=5)
                p.text(SYMBOLS.get(rank,str(rank)) if shown else "?",x+w//2,y+8,24,home.IVORY,"bold",align="center")
            if q in targets:p.circle((x+w//2,y+h//2),7,GREEN)
            if q==selected:p.rect((x+1,y+1,w-2,h-2),None,home.GOLD,3)
            if g.last and q==g.last[1]:p.rect((x+2,y+2,w-4,h-4),None,home.IVORY,2)
    p.rect((487,126,189,450),(19,35,39),home.GOLD)
    p.line((498,163),(664,163),home.LINE,1)
    p.text("LES TEVES FITXES",498,139,17,home.GOLD,"bold",maxw=167)
    for i,rank in enumerate((10,9,8,7,6,5,4,3,2,1,11,0)):
        label=SYMBOLS.get(rank,str(rank))+" · "+NAMES[rank]
        remaining=COUNTS[rank]-g.captured[HUMAN][rank]
        p.text(label,498,172+i*29,17,home.IVORY,maxw=135)
        p.text(str(remaining),661,172+i*29,16,home.MUTED,align="right")
    p.rect((24,588,652,95),(19,35,39),home.GOLD)
    p.rect((24,588,3,95),home.GOLD)
    if result:
        message="Has guanyat!" if g.winner==HUMAN else "El rival ha guanyat" if g.winner==BOT else "Taules"
        p.text(message,36,598,26,GREEN if g.winner==HUMAN else home.GOLD,"bold")
        p.text(str(g.moves)+" moviments · Pots tornar a jugar.",36,639,18,home.IVORY)
    elif setup_mode:
        p.text("Col·loca la teva bandera i les peces",36,598,22,home.GOLD,"bold")
        p.text("Clica dues peces per intercanviar-les o genera una formació.",36,639,18,home.IVORY,maxw=624)
    else:
        p.text("El teu torn" if g.turn==HUMAN else "El rival està pensant...",36,598,24,GREEN if g.turn==HUMAN else home.GOLD,"bold")
        p.text(g.last_event or "Selecciona una fitxa blava i la destinació.",36,639,18,home.IVORY,maxw=624)
    btn(p,BACK,"Torna",mouse)
    if setup_mode:btn(p,AUTO,"Formació nova",mouse);btn(p,START,"Comença",mouse,True)
    elif result:btn(p,START,"Una altra partida",mouse,True)
def process(app,events):
    pg=N["pygame"]
    for e in events:
        if e.type==pg.QUIT:app.running=False;return
        if e.type==pg.KEYDOWN and e.key in (pg.K_ESCAPE,pg.K_m):
            app.state="main" if app.state=="stratego_menu" else "stratego_menu";return
        if e.type!=pg.MOUSEBUTTONDOWN or e.button!=1:continue
        pos=e.pos;state=app.state
        if home.contains(BACK,pos):app.state="main" if state=="stratego_menu" else "stratego_menu";return
        if state in ("stratego_menu","stratego_diff"):
            import ratlla_secondary as secondary
            if home.contains(secondary.BACK,pos):app.state="main" if state=="stratego_menu" else "stratego_menu";return
            for i,r in enumerate(secondary.rects(4)):
                if not home.contains(r,pos):continue
                if state=="stratego_diff":app._st_level=LEVELS[i];setup(app);return
                if i==1:app.state="stratego_diff";return
                if i==2 and N["HAS_JS"]:
                    from ratlla_online import open_lobby
                    open_lobby(app,"stratego");return
                if i==3:app.state="stratego_guide";return
        elif state=="stratego_setup":
            if home.contains(AUTO,pos):app._st_game.reset_army(HUMAN);app._st_selected=None;return
            if home.contains(START,pos):
                app.state="stratego_play";app._st_selected=None;return
            q=hit(pos)
            if q in app._st_game.board and app._st_game.board[q][0]==HUMAN:
                if app._st_selected is None:app._st_selected=q
                else:app._st_game.swap(app._st_selected,q);app._st_selected=None
        elif state=="stratego_result":
            if home.contains(START,pos):setup(app);return
        elif state=="stratego_play":
            g=app._st_game
            if g.turn!=HUMAN:continue
            q=hit(pos)
            if q is None:continue
            if app._st_selected is not None and g.play(app._st_selected,q):
                app._st_selected=None;app._st_due=time.monotonic()+.35
                if g.winner or g.draw:app.state="stratego_result"
            elif q in g.board and g.board[q][0]==HUMAN and g.board[q][1] not in (0,11):app._st_selected=q
def update(app):
    if app.state!="stratego_play":return
    g=app._st_game
    if g.winner or g.draw:app.state="stratego_result";return
    if g.turn==BOT and time.monotonic()>=app._st_due:
        m=choose(g,app._st_level)
        if m:g.play(*m)
        else:g.winner=HUMAN
        if g.winner or g.draw:app.state="stratego_result"
def install(namespace):
    global N
    N=namespace;App=N["App"];pg=N["pygame"]
    oldp,oldd,oldu,oldb=App.process,App.draw,App.update,App.bot_step
    def p(app,events):
        if app.state in STATES:return process(app,events)
        if app.state=="main":
            rs=home.rects()
            for e in events:
                if e.type==pg.MOUSEBUTTONDOWN and e.button==1:
                    if home.contains(rs["stratego"],e.pos):app.home_selected="stratego";return
                    if getattr(app,"home_selected","chess")=="stratego":
                        if home.contains(rs["play"],e.pos):menu(app);return
                        if home.contains(rs["guide"],e.pos):menu(app);app.state="stratego_guide";return
                if e.type==pg.KEYDOWN and getattr(app,"home_selected","chess")=="stratego" and e.key in (pg.K_RETURN,pg.K_KP_ENTER):
                    menu(app);return
        return oldp(app,events)
    def d(app):
        if app.state in STATES:return draw(app)
        return oldd(app)
    def u(app):
        if app.state in STATES:return update(app)
        return oldu(app)
    def b(app):
        if app.state in STATES:return
        return oldb(app)
    App.process=p;App.draw=d;App.update=u;App.bot_step=b
