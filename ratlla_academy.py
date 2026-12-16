"""RATLLA Academy: persistent unlocks, real-board challenges and a local coach."""
import copy
import random
import time
from ratlla_home import PygamePainter, SIDE, PANEL, LINE, GOLD, IVORY, MUTED, DIM, ACTIVE, TITLES

UNLOCK=1000
PRICE=5000
GAMES=("chess","c4","morris","go","shogi")
LABELS={"chess":"Escacs","c4":"4 en ratlla","morris":"Tres en ratlla","go":"Go","shogi":"Shogi"}
DIFFICULTIES=("easy","medium","hard","impossible")
DIFF_LABELS={"easy":"Fàcil","medium":"Mitjà","hard":"Difícil","impossible":"Impossible"}
DIFF_DESC={"easy":"Victòries o captures clares; ajuda inicial.","medium":"Defensa, contraatac i combinacions sense pistes.","hard":"Diverses amenaces i jugades menys evidents.","impossible":"Alternatives molt semblants i anàlisi més profunda."}
GREEN=(133,195,160)
RED=(214,135,118)
A=None

TRAIN_FIELDS=("games","wins","losses","draws","moves","best","attacks","attack_good","defenses","defense_good","aggressive")
def normalize_training(raw):
    raw=raw if isinstance(raw,dict) else {}
    result={}
    for k in GAMES:
        old=raw.get(k,{})
        if not isinstance(old,dict):old={}
        p={f:max(0,min(10000000,old.get(f,0))) if type(old.get(f,0)) is int else 0 for f in TRAIN_FIELDS}
        for success,total in (("best","moves"),("aggressive","moves"),("attack_good","attacks"),("defense_good","defenses")):
            p[success]=min(p[success],p[total])
        for f in ("last_attack","last_defense","last_lesson"):
            v=old.get(f,"")
            p[f]=v[:360 if f=="last_lesson" else 180] if isinstance(v,str) else ""
        result[k]=p
    return result

def normalize_archive(raw):
    if not isinstance(raw,list):return []
    return [r for r in raw[-16:] if isinstance(r,dict) and r.get("kind") in GAMES and isinstance(r.get("initial"),dict) and isinstance(r.get("moves"),list) and 1<=len(r["moves"])<=200 and all(m is None or type(m) is int or (isinstance(m,list) and 2<=len(m)<=4 and all(v is None or type(v) is int for v in m)) for m in r["moves"])]

def normalize(raw,points=0):
    raw=raw if isinstance(raw,dict) else {}
    result={"unlocked":bool(raw.get("unlocked") is True or points>=UNLOCK or raw.get("coach") is True),
            "coach":raw.get("coach") is True,"sessions":{},"training":normalize_training(raw.get("training")),"archive":normalize_archive(raw.get("archive"))}
    from ratlla_observer import normalize as normalize_observations
    result["observations"]=normalize_observations(raw.get("observations"))
    sessions=raw.get("sessions",{})
    if isinstance(sessions,dict):
        for k in GAMES:
            for mode in ("best","tactics"):
                key=k+":"+mode
                old=sessions.get(key,{})
                if isinstance(old,dict):
                    result["sessions"][key]={field:max(0,min(limit,old.get(field,0))) if type(old.get(field,0)) is int else 0 for field,limit in (("runs",1000000),("best",5))}
    return result

def progress():
    save=A["SAVE"]
    p=save.get("academy")
    if not isinstance(p,dict):
        p=normalize({},save["points"]);save["academy"]=p
    if not p["unlocked"] and save["points"]>=UNLOCK:
        p["unlocked"]=True
        A["write_save"]()
    if "training" not in p:p["training"]=normalize_training({})
    p.setdefault("archive",[])
    return p

def buy(save):
    p=save["academy"]
    if p["coach"] or save["points"]<PRICE:return False
    save["points"]-=PRICE
    p["coach"]=True
    p["unlocked"]=True
    return True

def fresh(k):
    return {"chess":A["Chess"],"c4":A["Connect4"],"morris":A["Morris"],"go":A["Go"],"shogi":A["Shogi"]}[k]()

def legal(k,g):
    if g.winner or g.draw:return []
    if k in ("chess","shogi"):return g.legal_moves()
    if k=="c4":return [c for c in range(7) if g.legal(c)]
    if k=="go":return [i for i in range(81) if g.is_legal(i)]
    b=morris_bot(g)
    return b.moves(1 if g.turn=="W" else 2)

def morris_bot(g):
    b=A["Bot"]()
    b.fly=g.rules.fly
    b.lines,b.lop,b.adj=A["idx_tables"](g.rules)
    b.b=[0 if g.board[p] is None else 1 if g.board[p]=="W" else 2 for p in A["POINTS_CONFIG"]]
    b.unp={1:g.unplaced["W"],2:g.unplaced["B"]}
    return b

def play(k,g,m):
    if k in ("chess","shogi"):g.play(m)
    elif k=="c4":g.drop(m,g.turn)
    elif k=="go":g.handle_click(m,g.turn)
    else:
        s,d=m
        if s is not None:g.handle_click(A["POINTS_CONFIG"][s],g.turn)
        g.handle_click(A["POINTS_CONFIG"][d],g.turn)

def rank(k,g,strong=False,expert=False,stage=1):
    """Rank legal moves at a completed search depth; no live game mutation."""
    moves=legal(k,g)
    if not moves:return []
    stage=max(1,min(5,stage))
    deadline=time.monotonic()+((1.05+.19*stage) if expert else (.45+.12*stage) if strong else (.11+.035*stage))
    if k=="chess":
        bot=A["ChessBot"](think=.65,max_depth=4,blunder=0)
        base=g.clone()
        moves=bot.order(base,moves)
        # Use a fresh clone per candidate so an engine timeout cannot corrupt it.
        def score(m,depth):
            p=g.clone();p.make(m)
            if depth==0:
                if not p.legal_moves():return 100000 if p.in_check() else 0
                return -bot.evaluate(p)
            bot.deadline=time.time()+max(.001,deadline-time.monotonic())
            bot.nodes=0
            return -bot.nega(p,depth,-A["INF"],A["INF"],1)
        depths=range(1,5 if expert else 4 if strong else 2)
    elif k=="shogi":
        bot=A["ShogiBot"](depth=3,blunder=0)
        p=copy.deepcopy(g);moves=bot.ordered(p,moves)
        def score(m,depth):
            rec=p.make(m)
            try:
                if depth==0:return -bot.evaluate(p)
                return -bot.search(p,depth,-1e9,1e9,deadline)
            finally:p.unmake(rec)
        depths=range(1,4 if expert else 3 if strong else 2)
    elif k=="c4":
        bot=A["C4Bot"](think=.65,max_depth=8,blunder=0)
        bits=[0,0,0]
        for c in range(7):
            for r in range(6):
                v=g.grid[c][r]
                if v:bits[v]|=1<<(c*A["C4_H"]+r)
        me,opp=bits[g.turn],bits[3-g.turn]
        mask=me|opp
        def score(m,depth):
            b=(mask+(1<<(m*A["C4_H"])))&A["C4_COLMASK"][m]
            if A["c4_has4"](me|b):return 10000
            bot.deadline=time.time()+max(.001,deadline-time.monotonic())
            bot.nodes=0
            return -bot.nega(opp,me|b,mask|b,depth,-A["INF"],A["INF"],1)
        depths=range(1,9 if expert else 7 if strong else 4)
    elif k=="morris":
        role=1 if g.turn=="W" else 2
        def score(m,depth):
            b=morris_bot(g)
            if b.apply(role,m):return 10000
            b.deadline=time.time()+max(.001,deadline-time.monotonic())
            return -b.nega(3-role,depth,-A["INF"],A["INF"],1)
        depths=range(1,5 if expert else 4 if strong else 2)
    else:
        color=g.cur
        def score(m,depth):
            nb,cap=A["go_play"](g.board,m,color)
            group,libs=A["go_group"](nb,m)
            value=cap*16+min(5,len(libs))*2
            if len(libs)==1:value-=12+5*len(group)
            nbs=A["GO_NB"][m]
            if all(g.board[n]==color for n in nbs) and not cap:value-=100
            visited=set()
            for n in nbs:
                if g.board[n]==color and n not in visited:
                    old,l=A["go_group"](g.board,n);visited|=old
                    if len(l)==1 and len(libs)>1:value+=12+3*len(old)
            visited=set()
            for n in nbs:
                if nb[n]==3-color and n not in visited:
                    enemy,l=A["go_group"](nb,n);visited|=enemy
                    if len(l)==1:value+=8+2*len(enemy)
            r,c=divmod(m,9)
            value+=min(r,c,8-r,8-c,3)*.65
            if depth:
                replies=set()
                for n,v in enumerate(nb):
                    if v==color:
                        own,l=A["go_group"](nb,n)
                        if len(l)==1:replies.update(l)
                risk=0
                for n in replies:
                    res=A["go_play"](nb,n,3-color)
                    if res:risk=max(risk,res[1])
                value-=risk*13
            if depth>=2:
                # Local counterplay: test replies that attack weak groups or
                # challenge the newly placed stone. Do not mutate the real board.
                local=set(nbs)|replies
                for n,v in enumerate(nb):
                    if v==color:
                        own,lib=A["go_group"](nb,n)
                        if len(lib)<=2:local.update(lib)
                danger=0
                for n in local:
                    if nb[n]:continue
                    res=A["go_play"](nb,n,3-color)
                    if res:
                        rb,captured=res
                        _,r_libs=A["go_group"](rb,n)
                        if len(r_libs)>1:
                            danger=max(danger,10*captured+min(4,len(r_libs)))
                value-=danger*.65
            return value
        depths=range(1,3 if strong or expert else 2)
    result=sorted([(m,score(m,0)) for m in moves],key=lambda item:-item[1])
    for depth in depths:
        trial=[]
        try:
            for m,_ in result:
                if time.monotonic()>deadline:raise TimeoutError
                trial.append((m,score(m,depth)))
        except (TimeoutError,A["Timeout"]):break
        result=sorted(trial,key=lambda item:-item[1])
    return result

def sq(i,n):return chr(97+i%n)+str(n-i//n)
def notation(k,m):
    if k=="c4":return "Columna "+str(m+1)
    if k=="go":return sq(m,9)
    if k=="morris":
        def pt(i):
            r,y,x=A["POINTS_CONFIG"][i]
            return ("Ext.","Mig","Int.")[r]+" "+str(y+1)+","+str(x+1)
        return ("Posa a "+pt(m[1])) if m[0] is None else pt(m[0])+" > "+pt(m[1])
    n=8 if k=="chess" else 9
    f,t,pr=m[:3]
    label=(sq(f,n) if f>=0 else "Mà "+A["SH_NAMES"].get(-f,str(-f)))+" > "+sq(t,n)
    if pr:label+=" = "+(("PNBRQK"[pr-1]) if k=="chess" else A["SH_NAMES"][pr])
    return label

def reason(k,g,m,score):
    if score>=9000 and k!="go":return "El motor detecta una continuació guanyadora."
    if score<=-9000 and k!="go":return "El rival disposa d'una continuació guanyadora."
    if k=="go":
        nb,cap=A["go_play"](g.board,m,g.cur)
        if cap:return "Captura "+str(cap)+" pedres i redueix la força rival."
        _,libs=A["go_group"](nb,m)
        return "El grup resultant té "+str(len(libs))+" llibertats; valora connexions i territori."
    if k in ("chess","shogi"):
        if g.board[m[1]]:return "Captura una peça; comprova la resposta del rival."
        if m[2]:return "Promoció: augmenta el valor de la peça."
        return "Valora activitat de peces, material i seguretat del rei."
    if k=="c4":return "Crea o bloqueja amenaces de quatre fitxes; controla el centre."
    return "Construeix línies de tres i evita amenaces immediates."

def tactical_value(k,g,m,score):
    if k=="morris":
        b=morris_bot(g);return 3 if b.apply(1 if g.turn=="W" else 2,m) else 0
    if k=="c4":
        h=copy.deepcopy(g);h.drop(m,g.turn)
        return 3 if h.winner else 0
    if k=="go":
        nb,cap=A["go_play"](g.board,m,g.cur)
        return min(3,cap)
    if g.board[m[1]]:return 2
    if m[2]:return 1
    return 0

# Each of the 20 steps has a progressively later target position.
# Bounds overlap slightly to avoid predictable boards, but their centers increase.
PLY_RANGES={
    "morris":(3,29), "c4":(4,31), "chess":(5,48),
    "go":(5,58), "shogi":(5,46),
}
SCORE_SCALE={"morris":90,"c4":120,"chess":100,"go":12,"shogi":100}

def challenge_profile(k,difficulty="medium",stage=1):
    level=DIFFICULTIES.index(difficulty) if difficulty in DIFFICULTIES else 1
    stage=max(1,min(5,int(stage)))
    step=level*5+stage-1
    first,last=PLY_RANGES[k]
    center=round(first+(last-first)*step/19)
    spread=2+level
    return {"level":level,"stage":stage,"step":step,
            "lo":max(2,center-spread),"hi":center+spread,
            "strong":level>=2 or (level==1 and stage>=4),
            "expert":level==3,
            "assist":level==0 and stage<=3}

def position_quality(k,g,ranked,profile,mode):
    m,score=ranked[0]
    level,stage=profile["level"],profile["stage"]
    tactical=tactical_value(k,g,m,score)
    scale=SCORE_SCALE[k]
    gap=max(0,score-ranked[1][1])/scale
    ties=sum(abs(v-score)<1e-6 for _,v in ranked)
    near=sum(0<=score-v<=scale*.75 for _,v in ranked)
    alternatives=min(5,near)
    # For easy favor immediately recognizable tactics and a clear best move.
    # Later challenges favor several plausible moves, not an instant win,
    # and penalize positions where most possible moves are equally correct.
    instant=(k in ("morris","c4") and tactical==3) or (k in ("chess","shogi") and score>=9000)
    if level==0:
        q=(5-.45*(stage-1))*tactical+min(5,gap)*(1-.13*(stage-1))
        if stage>=4:q+=alternatives*.8
    elif level==1:
        q=alternatives*.85+min(4,len(ranked)/8)+min(2,tactical)*(1-.18*(stage-1))
        if instant:q-=3+stage
    else:
        q=alternatives*(1.15+.12*stage)+min(6,len(ranked)/8)-min(6,gap)*1.3
        q-=tactical*(1.1+.2*level)
        if instant:q-=12+stage
        if mode=="tactics" and tactical==1:q+=1
        if level==3 and ties==1:q+=2
    q-=max(0,ties-1)*(.35+.2*level)
    return q

def exercise(k,mode,seed,difficulty="medium",stage=1):
    rng=random.Random(seed)
    profile=challenge_profile(k,difficulty,stage)
    level=profile["level"];stage=profile["stage"]
    candidates=[]
    # Preserve playable positions encountered en route so games with early
    # victories do not fall back to the initial empty board.
    fallback=[]
    for _ in range(12):
        g=fresh(k);target=rng.randint(profile["lo"],profile["hi"])
        for i in range(target):
            moves=legal(k,g)
            if not moves:break
            # At advanced levels avoid ending during generation when possible.
            if k in ("morris","c4") and level>=2:
                if k=="morris":
                    bot=morris_bot(g);role=1 if g.turn=="W" else 2
                    safe=[]
                    for m in moves:
                        win=bot.apply(role,m);bot.undo(role,m)
                        if not win:safe.append(m)
                else:
                    safe=[]
                    for m in moves:
                        h=copy.deepcopy(g);h.drop(m,g.turn)
                        if not h.winner:safe.append(m)
                if safe:moves=safe
            if len(moves)>=3 and i>=max(2,profile["lo"]-4):
                if not fallback or i>fallback[0][0]:
                    fallback=[(i,copy.deepcopy(g))]
            play(k,g,rng.choice(moves))
        if g.winner or g.draw:continue
        ranked=rank(k,g,False,False,stage)
        if len(ranked)<3:continue
        quality=position_quality(k,g,ranked,profile,mode)
        candidates.append((quality,g,ranked))
        if len(candidates)>=(3 if level<2 else 4):break
    if not candidates:
        g=fallback[0][1] if fallback else fresh(k)
        ranked=rank(k,g,False,False,stage)
    else:
        _,g,ranked=max(candidates,key=lambda item:item[0])
    if profile["strong"]:
        ranked=rank(k,g,True,profile["expert"],stage)
    return g,ranked

def panel(p,r,fill=PANEL,edge=LINE):p.rect(r,fill,edge)
def btn(p,r,label,mouse,enabled=True,accent=False):
    from ratlla_home import contains
    x,y,w,h=r
    p.rect(r,GOLD if accent and enabled else ACTIVE if enabled and contains(r,mouse) else SIDE,GOLD if enabled else LINE)
    p.text(label,x+w//2,y+(h-20)//2,19,SIDE if accent and enabled else IVORY if enabled else DIM,"bold",align="center",maxw=w-12)
_painter_cache=None
def painter():
    global _painter_cache
    surface=A["SCREEN"];pg=A["pygame"]
    if _painter_cache is None or _painter_cache.surface is not surface or _painter_cache.pg is not pg:
        _painter_cache=PygamePainter(pg,surface)
    return _painter_cache
def base(p,title,sub):
    p.image("background.jpg",(0,0,700,750));p.rect((0,0,700,106),SIDE)
    p.text("RATLLA  /  ACADÈMIA",24,12,16,GOLD,"bold")
    p.text(title,24,35,36,IVORY,"serif",maxw=650)
    p.text(sub,24,79,20,MUTED,maxw=650)
def board(p,k,g,x=32,y=145,size=322):
    pg=A["pygame"]; surf=p.surface
    panel(p,(x-4,y-4,size+8,size+8),SIDE,GOLD)
    if k=="morris":
        for ring in range(3):
            h=size//2-20-ring*(size//7)
            p.rect((x+size//2-h,y+size//2-h,2*h,2*h),None,GOLD)
        c=x+size//2;cy=y+size//2
        for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
            p.line((c+dx*(size//2-20),cy+dy*(size//2-20)),(c+dx*(size//2-20-2*(size//7)),cy+dy*(size//2-20-2*(size//7))),GOLD,2)
        for i,(r,a,b) in enumerate(A["POINTS_CONFIG"]):
            h=size//2-20-r*(size//7)
            xx=c+(b-1)*h;yy=cy+(a-1)*h
            v=g.board[(r,a,b)]
            p.circle((xx,yy),max(10,size//31),IVORY if v=="W" else (51,85,96) if v else SIDE,GOLD,1)
        return
    if k=="c4":
        cell=size//7
        for c in range(7):
            p.text(str(c+1),x+c*cell+cell//2,y+2,13,GOLD,align="center")
            for r in range(6):
                v=g.grid[c][5-r]
                p.circle((x+c*cell+cell//2,y+28+r*cell+cell//2),cell//2-4,(195,94,71) if v==1 else GOLD if v==2 else (24,46,51),LINE,1)
        return
    n=8 if k=="chess" else 9; cell=size//n
    for i in range(n*n):
        r,c=divmod(i,n); xx=x+c*cell; yy=y+r*cell;v=g.board[i]
        if k=="go":
            p.rect((xx,yy,cell,cell),(165,135,87))
            p.line((xx,yy+cell//2),(xx+cell,yy+cell//2),(70,54,38))
            p.line((xx+cell//2,yy),(xx+cell//2,yy+cell),(70,54,38))
            if v:p.circle((xx+cell//2,yy+cell//2),cell//2-3,(25,32,36) if v==1 else IVORY,LINE)
        else:
            p.rect((xx,yy,cell,cell),(177,151,107) if (r+c)%2==0 or k=="shogi" else (88,111,105),LINE)
            if v:
                if k=="chess":
                    A["draw_chess_piece"](abs(v),xx+cell//2,yy+cell//2,max(12,int(cell*.63)),IVORY if v>0 else (41,52,55), (54,52,47) if v>0 else (205,185,143))
                else:
                    A["shogi_piece"](v,pg.Rect(xx+2,yy+2,cell-4,cell-4),True)
        if r==n-1:p.text(chr(97+c),xx+3,yy+cell-12,10,SIDE,"bold")
        if c==0:p.text(str(n-r),xx+2,yy+1,10,SIDE,"bold")

BACK=(24,695,235,42)
ROUND_BACK=(24,695,145,42)
RETRY=(177,695,203,42)
SOLVE=(388,695,112,42)
ROUND_NEXT=(508,695,168,42)
BUY=(385,695,291,38)
MODES=((24,502,318,43),(358,502,318,43))
LEVEL_ROWS=tuple((24+i*165,575,157,45) for i in range(4))
START=(24,649,652,38)
COACH=(248,8,194,33)
CLOSE=(24,690,170,40)
def game_rows():return [(24+(i%2)*330,186+(i//2)*94,318,88) for i in range(5)]
ROUND_BOARD=(28,137,420)
def board_point(k,i):
    x,y,size=ROUND_BOARD
    if k=="morris":
        r,a,b=A["POINTS_CONFIG"][i]
        h=size//2-20-r*(size//7)
        return x+size//2+(b-1)*h,y+size//2+(a-1)*h
    n=7 if k=="c4" else 8 if k=="chess" else 9
    cell=size//n
    if k=="c4":return x+i*cell+cell//2,y+28+cell//2
    row,col=divmod(i,n)
    return x+col*cell+cell//2,y+row*cell+cell//2

def board_hit(k,pos):
    x,y,size=ROUND_BOARD;px,py=pos
    if k=="morris":
        hits=[((px-u)**2+(py-v)**2,i) for i in range(24) for u,v in [board_point(k,i)]]
        d,i=min(hits)
        return i if d<=22**2 else None
    n=7 if k=="c4" else 8 if k=="chess" else 9
    cell=size//n
    if k=="c4":
        return (px-x)//cell if x<=px<x+7*cell and y<=py<y+28+6*cell else None
    if x<=px<x+n*cell and y<=py<y+n*cell:
        return ((py-y)//cell)*n+(px-x)//cell
    return None

def turn_info(k,g):
    if k=="c4":
        return ("Vermelles",(195,94,71)) if g.turn==1 else ("Daurades",GOLD)
    if g.turn=="W":return "Blanques",IVORY
    return ("Negres",(51,85,96)) if k=="morris" else ("Negres",(25,32,36) if k=="go" else (41,52,55))

def hand_rows(app):
    if app._ac_kind!="shogi":return []
    g=app._ac_board
    pieces=[a for a,count in g.hands[g.side].items() if count]
    return [(-a,(467+(i%2)*101,385+(i//2)*40,96,36)) for i,a in enumerate(pieces)]

def promotion_rows(app):
    return [(m,(467,365+i*45,198,41)) for i,m in enumerate(getattr(app,"_ac_pending",[]))]

def instruction(app):
    k=app._ac_kind;g=app._ac_board
    if k=="morris" and g.unplaced[g.turn]>0:return ("Col·loca una fitxa","en un punt buit.")
    if k=="c4":return ("Toca la columna","on vols jugar.")
    if k=="go":return ("Col·loca una pedra","en un punt buit.")
    if getattr(app,"_ac_selected",None) is not None:return ("Tria la destinació","de la peça.")
    return ("Selecciona una peça","i mou-la al tauler.")

def select_source(app,source):
    if any(isinstance(m,tuple) and m[0]==source for m,_ in app._ac_rank):
        app._ac_selected=source;app._ac_notice=""
    else:app._ac_notice="Peça no disponible."

def choose_point(app,i,submit=None):
    submit=submit or answer
    if i is None or app._ac_answer is not None or getattr(app,"_ac_pending",[]):return
    k=app._ac_kind;g=app._ac_board
    moves=[m for m,_ in app._ac_rank]
    if k in ("go","c4"):
        if i in moves:submit(app,i)
        else:app._ac_notice="Jugada no vàlida."
        return
    if k=="morris" and g.unplaced[g.turn]>0:
        m=(None,i)
        if m in moves:submit(app,m)
        else:app._ac_notice="Punt ocupat."
        return
    src=getattr(app,"_ac_selected",None)
    if src is not None:
        candidates=[m for m in moves if m[0]==src and m[1]==i]
        if len(candidates)==1:submit(app,candidates[0]);return
        if candidates:app._ac_pending=candidates;app._ac_notice="";return
    if src==i:app._ac_selected=None;app._ac_notice="";return
    if any(m[0]==i for m in moves):select_source(app,i)
    else:app._ac_notice="Jugada no vàlida."

def mark_point(p,k,i,color):
    if i is None or i<0:return
    x,y=board_point(k,i)
    if k=="morris":p.circle((x,y),17,None,color,3)
    elif k=="c4":
        x0,y0,size=ROUND_BOARD;cell=size//7
        p.rect((x-cell//2+2,y0+24,cell-4,6*cell+4),None,color,3)
    else:
        cell=ROUND_BOARD[2]//(8 if k=="chess" else 9)
        p.rect((x-cell//2+1,y-cell//2+1,cell-2,cell-2),None,color,3)

def start_round(app):
    app._ac_seed=random.randrange(1<<30)
    app._ac_index=0;app._ac_score=0
    next_question(app)
def next_question(app):
    app._ac_index+=1
    app._ac_board,app._ac_rank=exercise(app._ac_kind,app._ac_mode,app._ac_seed+app._ac_index,getattr(app,"_ac_difficulty","medium"),app._ac_index)
    app._ac_done=False
    app._ac_attempts=0;app._ac_revealed=False
    reset_attempt(app)

def reset_attempt(app):
    app._ac_answer=None
    app._ac_selected=None;app._ac_pending=[];app._ac_notice=""
    app._ac_played_board=None;app._ac_showing_solution=False

def retry_question(app):
    if app._ac_answer is not None and not app._ac_done:
        reset_attempt(app)

def answer(app,m,solution=False):
    if app._ac_answer is not None or m not in dict(app._ac_rank):return
    top=app._ac_rank[0][1]
    value=dict(app._ac_rank)[m]
    played=copy.deepcopy(app._ac_board)
    play(app._ac_kind,played,m)
    app._ac_played_board=played
    app._ac_pending=[];app._ac_selected=None;app._ac_notice=""
    good=abs(value-top)<1e-6
    attempts=getattr(app,"_ac_attempts",0)
    if solution:app._ac_revealed=True
    app._ac_showing_solution=solution
    # The record reflects independent first attempts, not repeated answers.
    if not attempts and not solution and not getattr(app,"_ac_revealed",False):
        app._ac_score+=int(good)
    app._ac_attempts=attempts+1
    app._ac_answer=(m,good)

def solve_question(app):
    if not app._ac_rank or app._ac_done:return
    if getattr(app,"_ac_showing_solution",False):return
    if app._ac_answer is not None and app._ac_answer[1]:return
    reset_attempt(app)
    answer(app,app._ac_rank[0][0],solution=True)

def finish_round(app):
    if app._ac_done or app._ac_index!=5 or app._ac_answer is None:return
    key=app._ac_kind+":"+app._ac_mode
    rec=progress()["sessions"].setdefault(key,{"runs":0,"best":0})
    rec["runs"]+=1;rec["best"]=max(rec["best"],app._ac_score)
    app._ac_done=True;A["write_save"]()

def draw_academy(app):
    p=painter();mouse=A["mouse_pos"]();pr=progress();pts=A["SAVE"]["points"]
    if app.state=="academy":
        base(p,"Acadèmia","Entrena amb posicions reals i un entrenador personal.")
        panel(p,(24,112,652,66),SIDE,GOLD)
        p.text("ACTIVITATS  /  "+("DESBLOQUEJADES" if pr["unlocked"] else "1.000 PUNTS"),38,117,19,GOLD,"bold")
        p.text("5 posicions per sessió · 2 tipus d'exercici per joc",38,144,18,IVORY,maxw=620)
        if not pr["unlocked"]:
            p.rect((38,169,620,5),LINE);p.rect((38,169,int(620*min(1,max(0,pts/UNLOCK))),5),GOLD)
        for k,r in zip(GAMES,game_rows()):
            x,y,w,h=r;panel(p,r,ACTIVE if getattr(app,"_ac_kind","chess")==k else PANEL)
            p.image(k+"_card.jpg",(x+4,y+4,115,h-8))
            p.text(LABELS[k],x+130,y+10,27,IVORY,"serif",maxw=179)
            recs=[pr["sessions"].get(k+":"+m,{}).get("best",0) for m in ("best","tactics")]
            p.text("Millor marca: "+str(max(recs))+"/5",x+130,y+43,17,MUTED,maxw=176)
            p.text("Selecciona" if pr["unlocked"] else "Bloquejat",x+130,y+64,16,GOLD,maxw=176)
        p.text("TIPUS D'EXERCICI",24,474,18,GOLD,"bold")
        for r,mode,l in zip(MODES,("best","tactics"),("Les 5 millors jugades","Tàctica i defensa")):
            btn(p,r,l,mouse,pr["unlocked"],getattr(app,"_ac_mode","best")==mode)
        p.text("DIFICULTAT",24,550,19,GOLD,"bold")
        difficulty=getattr(app,"_ac_difficulty","medium")
        for r,level in zip(LEVEL_ROWS,DIFFICULTIES):
            btn(p,r,DIFF_LABELS[level],mouse,pr["unlocked"],difficulty==level)
        p.text(DIFF_DESC[difficulty] if pr["unlocked"] else "Desbloqueja l'acadèmia amb 1.000 punts.",24,623,17,MUTED,maxw=652)
        btn(p,START,"Comença l'entrenament",mouse,pr["unlocked"],True)
        btn(p,BACK,"Biblioteca",mouse)
        from ratlla_editor import ENTRY
        btn(p,ENTRY,"Editor",mouse,pr["unlocked"],True)
        btn(p,BUY,"Entrenador personal" if pr["coach"] else "Entrenador · 5.000 pts",mouse,pr["coach"] or pts>=PRICE,True)
    else:
        k=app._ac_kind;g=app._ac_board
        base(p,LABELS[k]+" · "+str(app._ac_index)+"/5",DIFF_LABELS[getattr(app,"_ac_difficulty","medium")]+" · Troba la millor jugada sobre el tauler.")
        answered=app._ac_answer is not None
        displayed=getattr(app,"_ac_played_board",None) if answered else None
        board(p,k,displayed if displayed is not None else g,*ROUND_BOARD)
        panel(p,(458,133,218,429),SIDE,GOLD)
        name,color=turn_info(k,g)
        p.text("ETS EL JUGADOR",467,148,19,GOLD,"bold",maxw=200)
        p.circle((567,207),22,color,GOLD,2)
        p.text(name.upper(),567,239,28,IVORY,"bold",align="center",maxw=201)
        p.text("Repte "+str(app._ac_index)+" de 5",567,264,16,MUTED,align="center",maxw=200)
        if not answered:
            pending=getattr(app,"_ac_pending",[])
            lines=("Tria la promoció","de la peça.") if pending else instruction(app)
            for i,line in enumerate(lines):p.text(line,467,290+i*27,21,IVORY,"bold",maxw=200)
            if pending:
                for m,r in promotion_rows(app):
                    label=("Promociona" if m[2] else "No promocionis") if k=="shogi" else {2:"Cavall",3:"Alfil",4:"Torre",5:"Reina"}.get(m[2],str(m[2]))
                    btn(p,r,label,mouse)
            else:
                hands=hand_rows(app)
                if hands:p.text("Peces a la mà",467,350,18,GOLD,"bold")
                for source,r in hands:
                    label=A["SH_NAMES"][-source]+" ×"+str(g.hands[g.side][-source])
                    btn(p,r,label,mouse,True,source==getattr(app,"_ac_selected",None))
                notice=getattr(app,"_ac_notice","")
                if notice:p.text(notice,467,330,17,RED,"bold",maxw=200)
                selected=getattr(app,"_ac_selected",None)
                if selected is None and challenge_profile(k,getattr(app,"_ac_difficulty","medium"),app._ac_index)["assist"]:
                    if k in ("go","c4") or (k=="morris" and g.unplaced[g.turn]>0):
                        # Show permitted destinations, never the correct answer.
                        for m,_ in app._ac_rank:
                            point=m if k in ("go","c4") else m[1]
                            px,py=board_point(k,point)
                            p.circle((px,py),4,GOLD)
                if selected is not None:
                    mark_point(p,k,selected,GOLD)
                    if challenge_profile(k,getattr(app,"_ac_difficulty","medium"),app._ac_index)["assist"]:
                        for m,_ in app._ac_rank:
                            if m[0]==selected:
                                p.circle(board_point(k,m[1]),5,GOLD)
        else:
            m,good=app._ac_answer
            solution=getattr(app,"_ac_showing_solution",False)
            p.text("SOLUCIÓ" if solution else "JUGADA FETA",467,290,20,GOLD,"bold",maxw=200)
            p.text("Millor jugada" if solution else "Correcta" if good else "Incorrecta",467,323,25,GOLD if solution else GREEN if good else RED,"bold",maxw=200)
            color=GOLD if solution else GREEN if good else RED
            if solution and k not in ("go","c4") and m[0] is not None and m[0]>=0:
                mark_point(p,k,m[0],color)
                p.line(board_point(k,m[0]),board_point(k,m[1]),color,3)
            mark_point(p,k,m if k in ("go","c4") else m[1],color)
        panel(p,(24,571,652,112),SIDE)
        if answered:
            m,good=app._ac_answer
            best,sc=app._ac_rank[0]
            solution=getattr(app,"_ac_showing_solution",False)
            p.text("Solució del motor" if solution else "Molt bé!" if good else "No és la millor jugada",36,577,24,GOLD if solution else GREEN if good else RED,"bold")
            p.text(str(app._ac_score)+"/"+str(app._ac_index),661,580,22,IVORY,"bold",align="right")
            if good or solution:
                p.text("Millor jugada: "+notation(k,best),36,612,20,GOLD,"bold",maxw=624)
                p.text(reason(k,g,best,sc),36,647,18,IVORY,maxw=624)
            else:
                p.text("Torna-ho a intentar o prem Resol per veure la solució.",36,612,20,IVORY,maxw=624)
                p.text("Pots repetir la mateixa posició tantes vegades com vulguis.",36,647,18,MUTED,maxw=624)
        else:
            p.text("Fes la jugada directament al tauler.",36,585,24,IVORY,"bold",maxw=624)
            attempts=getattr(app,"_ac_attempts",0)
            p.text("Intent "+str(attempts+1)+" · només compta el primer intent." if attempts else "Cada repte augmenta de dificultat.",36,627,19,MUTED,maxw=624)
        btn(p,ROUND_BACK,"Acadèmia",mouse)
        btn(p,RETRY,"Torna-ho a intentar",mouse,answered)
        btn(p,SOLVE,"Resol",mouse,not answered or not app._ac_answer[1])
        btn(p,ROUND_NEXT,"Acabar" if app._ac_index==5 else "Següent",mouse,answered,True)

def process_academy(app,events):
    pg=A["pygame"];from ratlla_home import contains
    for e in events:
        if e.type==pg.QUIT:app.running=False;return
        if e.type==pg.KEYDOWN and e.key in (pg.K_ESCAPE,pg.K_m):
            app.state="academy" if app.state=="academy_round" else "main";return
        if e.type!=pg.MOUSEBUTTONDOWN or e.button!=1:continue
        pos=e.pos
        if contains(ROUND_BACK if app.state=="academy_round" else BACK,pos):
            app.state="academy" if app.state=="academy_round" else "main";return
        if app.state=="academy":
            if contains(BUY,pos):
                if progress()["coach"] or buy(A["SAVE"]):
                    A["write_save"]()
                    app._ac_kind=getattr(app,"_ac_kind","chess")
                    app.state="academy_coach"
                else:app._ac_message="Encara et falten punts."
                return
            if not progress()["unlocked"]:continue
            from ratlla_editor import ENTRY,open_editor
            if contains(ENTRY,pos):open_editor(app);return
            for k,r in zip(GAMES,game_rows()):
                if contains(r,pos):app._ac_kind=k;return
            for mode,r in zip(("best","tactics"),MODES):
                if contains(r,pos):app._ac_mode=mode;return
            for level,r in zip(DIFFICULTIES,LEVEL_ROWS):
                if contains(r,pos):app._ac_difficulty=level;return
            if contains(START,pos):
                app._ac_kind=getattr(app,"_ac_kind","chess")
                app._ac_mode=getattr(app,"_ac_mode","best")
                app._ac_difficulty=getattr(app,"_ac_difficulty","medium")
                start_round(app);app.state="academy_round";return
        elif contains(RETRY,pos):
            retry_question(app);return
        elif contains(SOLVE,pos):
            solve_question(app);return
        elif contains(ROUND_NEXT,pos) and app._ac_answer:
            if app._ac_index==5:
                finish_round(app);app.state="academy"
            else:next_question(app)
            return
        elif app._ac_answer is None:
            if getattr(app,"_ac_pending",[]):
                for m,r in promotion_rows(app):
                    if contains(r,pos):answer(app,m);return
                continue
            for source,r in hand_rows(app):
                if contains(r,pos):select_source(app,source);return
            choose_point(app,board_hit(app._ac_kind,pos));return

def coach_ok(app):
    g=app.game
    return (app.state=="play" and app.kind in GAMES and app.mode=="bot" and
            progress()["coach"] and g is not None and not app.result and not g.winner
            and not g.draw and g.turn==app.me and not getattr(g,"promotion",[]) and
            not (app.anim and app.anim.active()))

def draw_coach(app):
    p=painter();mouse=A["mouse_pos"]();k=app.kind
    p.rect((12,56,676,681),SIDE,GOLD)
    p.text("Entrenador avançat",30,72,29,IVORY,"serif")
    p.text("Anàlisi del motor local · no és una garantia de jugada perfecta",30,110,13,MUTED,maxw=640)
    board(p,k,app.game,32,155,300)
    ranked=app._ac_coach_rank
    for i,(m,score) in enumerate(ranked[:5]):
        y=155+i*62
        panel(p,(353,y,311,55),PANEL,GOLD if i==0 else LINE)
        p.text(str(i+1)+". "+notation(k,m),366,y+7,17,IVORY,"bold",maxw=284)
        p.text("Recomanada" if i==0 else "Alternativa · valor "+str(round(score,1)),366,y+31,12,GOLD if i==0 else MUTED,maxw=282)
    if ranked:
        p.text(reason(k,app.game,*ranked[0]),30,482,15,IVORY,maxw=640)
        p.text("Compara les opcions abans de moure.",30,516,15,MUTED)
    review=getattr(app,"_ac_review","")
    if review:p.text(review,30,553,14,GOLD,maxw=640)
    p.text("L'ajuda marca la partida com a assistida.",30,624,13,MUTED)
    btn(p,CLOSE,"Tanca",mouse)
    btn(p,(360,690,305,40),"Marca la millor jugada",mouse,bool(ranked),True)

def open_coach(app):
    app._ac_coach_rank=rank(app.kind,app.game,True)
    app._ac_review=""
    # Review the previous human move using a private copy; never undo live play.
    if len(app.game.stack)>=2:
        try:
            g=copy.deepcopy(app.game);g.undo_one();after=g.last_move;g.undo_one()
            if app.kind=="c4":m=after[0]
            elif app.kind=="go":m=after
            elif app.kind=="morris":m=tuple(None if q is None else A["IDX"][q] for q in after)
            else:m=next((m for m in legal(app.kind,g) if m[:2]==after),None)
            r=rank(app.kind,g,False);scores=dict(r)
            if r and m in scores:
                app._ac_review="Jugada anterior: "+("bona opció." if scores[m]>=r[0][1] else "compara-la amb "+notation(app.kind,r[0][0])+".")
        except (ValueError,TypeError,KeyError,IndexError):pass
    app._ac_coach_open=True
    app.assisted=True;app.hinted=True

def install(namespace):
    from ratlla_training import draw_training, process_training, update_training
    from ratlla_bots import install as install_bots
    from ratlla_replay import install as install_replay, draw_replay, process_replay, update_replay, STATES
    from ratlla_stratego import install as install_stratego
    import ratlla_editor as editor
    global A
    A=namespace
    install_bots(namespace)
    install_replay(namespace)
    App=A["App"];pg=A["pygame"]
    old_process,old_draw,old_update,old_bot=App.process,App.draw,App.update,App.bot_step
    def process(app,events):
        from ratlla_home import contains
        if app.state in editor.STATES:return editor.process(app,events)
        if app.state in STATES:return process_replay(app,events)
        if app.state in ("academy_coach","academy_training","academy_report"):
            return process_training(app,events)
        if app.state in ("academy","academy_round"):
            app._ac_coach_open=False
            return process_academy(app,events)
        if getattr(app,"_ac_coach_open",False):
            if app.state!="play":app._ac_coach_open=False
            else:
                for e in events:
                    if e.type==pg.QUIT:app.running=False;return
                    if e.type==pg.KEYDOWN and e.key in (pg.K_ESCAPE,pg.K_m):
                        app._ac_coach_open=False;return
                    if e.type==pg.MOUSEBUTTONDOWN and e.button==1:
                        if contains(CLOSE,e.pos):app._ac_coach_open=False;return
                        if contains((360,690,305,40),e.pos) and app._ac_coach_rank:
                            app.hint=app._ac_coach_rank[0][0];app._ac_coach_open=False;return
                return
        if coach_ok(app):
            for e in events:
                if e.type==pg.MOUSEBUTTONDOWN and e.button==1 and contains(COACH,e.pos):
                    open_coach(app);return
        return old_process(app,events)
    def draw(app):
        if app.state in editor.STATES:return editor.draw(app)
        if app.state in STATES:
            A["select_screen"](False);draw_replay(app);return
        if app.state in ("academy_coach","academy_training","academy_report"):
            A["select_screen"](False);draw_training(app);return
        if app.state in ("academy","academy_round"):
            A["select_screen"](False);draw_academy(app);return
        old_draw(app)
        if coach_ok(app):
            if getattr(app,"_ac_coach_open",False):draw_coach(app)
            else:btn(painter(),COACH,"Entrenador",A["mouse_pos"](),True,True)
    def update(app):
        if app.state in editor.STATES:return editor.update(app)
        progress()
        if app.state in STATES:return update_replay(app)
        if app.state in ("academy_coach","academy_training","academy_report"):
            return update_training(app)
        if app.state in ("academy","academy_round") or (app.state=="play" and getattr(app,"_ac_coach_open",False)):return
        return old_update(app)
    def bot(app):
        if app.state in editor.STATES:return
        if app.state in STATES:return
        if app.state in ("academy_coach","academy_training","academy_report"):return
        if getattr(app,"_ac_coach_open",False):return
        return old_bot(app)
    App.process=process;App.draw=draw;App.update=update;App.bot_step=bot
    install_stratego(namespace)
    from ratlla_loading import install as install_loading
    install_loading(namespace)
    from ratlla_online import install as install_online
    install_online(namespace)
    from ratlla_observer import install as install_observer
    install_observer(namespace)
