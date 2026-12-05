"""Real-game exercises: exact one-move objectives, plus explicitly limited Go practice.
Never changes an archived or live board. Mine puzzles contain only visible information.
"""
import copy
import hashlib
import json
import time
from datetime import datetime
import ratlla_academy as ac
import ratlla_observer as obs
import ratlla_replay as replay
from ratlla_home import contains

N=None
KINDS=("morris","c4","chess","go","shogi","mines")
LIMIT=60
LIST="academy_real_exercises"
PLAY="academy_real_exercise"
BACK=(24,695,160,40)
OPEN=(235,695,441,40)
SCAN=(24,647,318,38)
NEXT=(358,647,318,38)
HINT=(24,589,150,43)
RETRY=(184,589,160,43)
SOLVE=(354,589,150,43)
LINE=(514,589,162,43)
TABS=[(24+i*108,115,102,38) for i in range(6)]
MINE_BOARD=(28,137,420)
LABEL={"win":"Guanya en una jugada","block":"Evita la victòria immediata","mate":"Mat en una jugada","capture":"Maximitza la captura immediata","safe":"Obre una casella segura","mark":"Marca una mina deduïda"}
WHY={"win":"Acaba la partida ara: totes les jugades guanyadores són vàlides.","block":"Troba qualsevol jugada que guanyi, empati o elimini totes les victòries immediates rivals.","mate":"Troba qualsevol mat legal en una jugada.","capture":"Objectiu limitat: captura el màxim de pedres ara. No implica que sigui la millor estratègia global.","safe":"Dedueix una casella segura només amb els números oberts.","mark":"Dedueix una mina només amb els números oberts."}
def num(v):return max(0,min(10000000,v)) if type(v) is int else 0
def digest(v):
    return hashlib.sha256(json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()[:24]
def normalize(raw):
    raw=raw if isinstance(raw,dict) else {}
    out={"items":[],"scanned":[]}
    seen=set()
    items=raw.get("items",[])
    if isinstance(items,list):
        for r in items[-LIMIT:]:
            if not isinstance(r,dict) or r.get("kind") not in KINDS or r.get("concept") not in LABEL:continue
            if not isinstance(r.get("position"),dict) or not isinstance(r.get("id"),str) or r["id"] in seen:continue
            try:
                if len(json.dumps(r["position"]))>80000:continue
            except (TypeError,ValueError):continue
            seen.add(r["id"])
            out["items"].append({"id":r["id"][:40],"kind":r["kind"],"concept":r["concept"],"position":r["position"],"original":r.get("original"),"date":str(r.get("date",""))[:32],"number":num(r.get("number")),"attempts":num(r.get("attempts")),"correct":num(r.get("correct")),"independent":num(r.get("independent")),"reveals":num(r.get("reveals"))})
    scanned=raw.get("scanned",[])
    if isinstance(scanned,list):out["scanned"]=[v[:40] for v in scanned[-80:] if isinstance(v,str)]
    return out

def bank():
    p=ac.progress()
    if "real_exercises" not in p:p["real_exercises"]=normalize({})
    return p["real_exercises"]

def add_puzzles(puzzles):
    b=bank();seen={p["id"] for p in b["items"]}
    for p in puzzles:
        if p["id"] not in seen:b["items"].append(p);seen.add(p["id"])
    b["items"][:]=b["items"][-LIMIT:]

def build_item(k,concept,position,original,number,date):
    key=digest([k,concept,position])
    return {"id":key,"kind":k,"concept":concept,"position":position,"original":list(original) if isinstance(original,tuple) else original,"date":date,"number":number,"attempts":0,"correct":0,"independent":0,"reveals":0}

def mine_candidate(g,i,action,safe,mines):
    if action=="flag" and i in safe:concept="mark"
    elif action=="reveal" and i in mines:concept="safe"
    else:return None
    # The alternative must exist; store visible numbers, never mines or unopen counts.
    choices=(mines-g.flags) if concept=="mark" else (safe-g.flags)
    if not choices:return None
    visible={"n":g.n,"opened":sorted(g.opened),"flags":sorted(g.flags),"numbers":{str(x):g.counts[x] for x in g.opened}}
    return build_item("mines",concept,visible,i,g.move_count+1,datetime.now().isoformat(timespec="seconds"))

class VisibleMines:
    def __init__(self,pos):
        self.n=int(pos["n"])
        if not 3<=self.n<=50:raise ValueError("Mida incorrecta")
        self.opened=set(pos["opened"]);self.flags=set(pos["flags"])
        self.counts={int(k):int(v) for k,v in pos["numbers"].items()}
        if set(self.counts)!=self.opened or any(not 0<=i<self.n*self.n for i in self.opened|self.flags):raise ValueError("Posició incorrecta")
    def neighbors(self,i):
        r,c=divmod(i,self.n)
        return [rr*self.n+cc for rr in range(max(0,r-1),min(self.n,r+2)) for cc in range(max(0,c-1),min(self.n,c+2)) if (rr,cc)!=(r,c)]

def clone(g):
    h=obs.lean(g)
    for name in ("_obs_done","_obs_nested","_real_mine_puzzles"):h.__dict__.pop(name,None)
    if hasattr(h,"selected_point"):h.selected_point=None
    if hasattr(h,"selected"):h.selected=None
    if hasattr(h,"promotion"):h.promotion=[]
    if hasattr(h,"sel_moves"):h.sel_moves=[]
    return h

def apply(k,g,m):
    h=clone(g);replay.apply_record(k,h,m);return h

def exact_mates(k,g,deadline):
    h=clone(g);side=h.side;result=[]
    for m in h.legal_moves():
        if time.monotonic()>deadline:return None
        rec=h.make(m)
        try:
            checked=h.in_check() if k=="chess" else h.checked(-side)
            if checked and not h.legal_moves():result.append(m)
        finally:h.unmake(rec)
    return result

def capture_score(g,m):
    if m is None:return 0
    res=N["go_play"](g.board,m,g.cur)
    return res[1] if res is not None else -1

def answers(k,g,concept):
    if k=="mines":
        safe,mines=obs.mine_visible(g)
        return sorted((mines if concept=="mark" else safe)-g.flags-g.opened)
    if g.winner or g.draw:return []
    moves=ac.legal(k,g)
    if concept=="mate":
        return exact_mates(k,g,time.monotonic()+.35)
    if concept=="capture":
        scores=[(m,capture_score(g,m)) for m in moves]
        top=max((v for _,v in scores),default=0)
        return [m for m,v in scores if v==top and top>0]
    side=g.turn;other=3-side if k=="c4" else ("B" if side=="W" else "W")
    if concept=="win":
        return [m for m,_ in obs.wins(k,g,side)]
    if concept=="block":
        result=[];deadline=time.monotonic()+.12
        for m in moves:
            if time.monotonic()>deadline:return None
            h=apply(k,g,m)
            if h.winner==side or h.draw or not obs.wins(k,h,other):result.append(m)
        return result
    return []

def candidate(k,g,m,number,date):
    if g.winner or g.draw:return None
    if k in ("morris","c4"):
        if answers(k,g,"win"):concept="win"
        else:
            side=g.turn;other=3-side if k=="c4" else ("B" if side=="W" else "W")
            h=apply(k,g,m)
            if h.winner or h.draw or not obs.wins(k,h,other):return None
            concept="block"
    elif k in ("chess","shogi"):concept="mate"
    elif k=="go":concept="capture"
    else:return None
    options=answers(k,g,concept)
    if not options or m in options:return None
    position=N["encode_state"](clone(g).__dict__)
    return build_item(k,concept,position,m,number,date)

def load(p):
    k=p["kind"]
    if k=="mines":return VisibleMines(p["position"])
    g=ac.fresh(k);g.__dict__.update(N["decode_state"](copy.deepcopy(p["position"])));g.stack=[]
    return g

def eligible_records(k):
    return [r for r in ac.progress()["archive"] if r["kind"]==k and r.get("side") is not None and r.get("mode") in ("bot","training","coach")]

def start_scan(app):
    k=app._rx_kind;done=set(bank()["scanned"])
    app._rx_queue=[(digest([r["kind"],r["initial"],r["moves"],r["side"]]),r) for r in eligible_records(k)]
    app._rx_queue=[(key,r) for key,r in app._rx_queue if key not in done]
    app._rx_work=None;app._rx_message="Analitzant partides arxivades..." if app._rx_queue else "No hi ha noves partides recuperables."
def scan_step(app):
    if app._rx_work is None:
        if not app._rx_queue:return
        key,r=app._rx_queue.pop(0)
        try:app._rx_work=[key,r,replay.load_initial(r),0]
        except (ValueError,TypeError,KeyError,AttributeError,IndexError):return
    key,r,g,i=app._rx_work
    if i>=len(r["moves"]):
        b=bank();b["scanned"].append(key);b["scanned"][:]=b["scanned"][-80:]
        N["write_save"]();app._rx_work=None;app._rx_message="Anàlisi completada." if not app._rx_queue else "Analitzant partides arxivades...";return
    m=replay.decode_move(r["moves"][i])
    try:
        if g.turn==r["side"]:
            p=candidate(r["kind"],g,m,g.move_count+1,r.get("date",""))
            if p:add_puzzles([p])
        replay.apply_record(r["kind"],g,m);app._rx_work[3]+=1
    except (ValueError,TypeError,KeyError,AttributeError,IndexError):
        app._rx_work=None;app._rx_message="S'ha omès una partida incompleta."

def items(app):
    return sorted((p for p in bank()["items"] if p["kind"]==app._rx_kind),key=lambda p:(p["independent"]>0,p["independent"],-p["attempts"],p["id"]))
def open_list(app,k):
    app._rx_kind=k if k in KINDS else "morris";app._rx_page=0
    app._rx_queue=[];app._rx_work=None;app._rx_message="";app.state=LIST
def open_item(app,p):
    try:
        g=load(p);options=answers(p["kind"],g,p["concept"])
        if not options:
            app._rx_message="La posició no es pot verificar ara.";return False
        app._rx_item=p;app._rx_options=options;app._rx_hint=0;app._rx_status="";app._rx_display=None;app._rx_reply=None
        app._ac_kind=p["kind"];app._ac_board=g;app._ac_rank=[(m,0) for m in ac.legal(p["kind"],g)] if p["kind"]!="mines" else []
        app._ac_selected=None;app._ac_pending=[];app._ac_notice="";app._ac_answer=None
        app.state=PLAY;return True
    except (ValueError,TypeError,KeyError,AttributeError,IndexError):
        app._rx_message="No s'ha pogut recuperar la posició.";return False

def submit(app,m):
    if app._rx_status:return
    p=app._rx_item;k=p["kind"];g=app._ac_board
    if k=="mines" and (m in g.flags or m in g.opened):return
    p["attempts"]+=1
    good=m in app._rx_options
    if good:
        p["correct"]+=1
        if not app._rx_hint:p["independent"]+=1
    app._rx_status="correct" if good else "wrong";app._rx_chosen=m;app._ac_pending=[]
    if k!="mines":
        app._rx_display=apply(k,g,m)
        if not good and p["concept"]=="block" and not app._rx_display.winner and not app._rx_display.draw:
            wins=obs.wins(k,app._rx_display,app._rx_display.turn)
            if wins:app._rx_reply=wins[0][0]
    N["write_save"]()
def retry(app):
    # Keep assistance history for this attempt series: revealing then retrying
    # is not an independent solution until a new exercise session is opened.
    app._rx_status="";app._rx_display=None;app._rx_reply=None;app._ac_pending=[];app._ac_selected=None;app._ac_notice=""
def solve(app):
    if app._rx_status=="revealed":return
    p=app._rx_item;p["reveals"]+=1;app._rx_hint=2;app._rx_status="revealed"
    app._rx_chosen=app._rx_options[0];app._rx_reply=None
    if p["kind"]!="mines":app._rx_display=apply(p["kind"],app._ac_board,app._rx_chosen)
    N["write_save"]()
def line(app):
    if app._rx_reply is None:return
    app._rx_display=apply(app._rx_item["kind"],app._rx_display,app._rx_reply);app._rx_reply=None
    app._rx_status="reply"
def mine_cell(g,pos):
    x,y,size=MINE_BOARD;c=size//g.n
    px,py=pos
    if x<=px<x+c*g.n and y<=py<y+c*g.n:return ((py-y)//c)*g.n+(px-x)//c
def dest(k,m):return m if k in ("go","c4","mines") else m[1]
def draw_mines(p,g,app):
    x,y,size=MINE_BOARD;c=size//g.n
    for i in range(g.n*g.n):
        r,col=divmod(i,g.n);rect=(x+col*c,y+r*c,c-1,c-1)
        p.rect(rect,ac.PANEL if i in g.opened else ac.SIDE,ac.LINE)
        val=str(g.counts[i]) if i in g.opened and g.counts[i] else "B" if i in g.flags else ""
        if val:p.text(val,rect[0]+c//2,rect[1]+max(1,(c-18)//2),min(18,c-2),ac.IVORY,align="center")
    marks=[]
    if app._rx_status:marks=[(app._rx_chosen,ac.RED if app._rx_status=="wrong" else ac.GREEN)]
    elif app._rx_hint>=2:marks=[(app._rx_options[0],ac.GOLD)]
    for i,color in marks:
        r,col=divmod(i,g.n);p.rect((x+col*c,y+r*c,c-1,c-1),None,color,3)
def draw(app):
    from ratlla_training import wrapped
    N["select_screen"](False);p=ac.painter();mouse=N["mouse_pos"]()
    if app.state==LIST:
        ac.base(p,"Exercicis reals","Practica decisions de les teves partides")
        for k,r in zip(KINDS,TABS):ac.btn(p,r,obs.TITLES[obs.KINDS.index(k)],mouse,True,k==app._rx_kind)
        p.text("Taulers reals · les solucions equivalents són vàlides",24,166,16,ac.MUTED,maxw=650)
        rows=items(app);pages=max(1,(len(rows)+4)//5);app._rx_page=min(app._rx_page,pages-1)
        if not rows:
            p.text("Encara no hi ha exercicis verificats.",24,245,21,ac.IVORY,maxw=650)
            wrapped(p,"Analitza les partides arxivades. Buscamines registra errors deduïbles en noves partides acabades.",24,285,650,17,ac.MUTED)
        for i,q in enumerate(rows[app._rx_page*5:app._rx_page*5+5]):
            y=200+i*79;ac.panel(p,(24,y,652,70),ac.SIDE,ac.LINE)
            p.text(LABEL[q["concept"]],36,y+7,20,ac.GOLD,maxw=470)
            p.text(f'{q["date"][:16]} · Jugada {q["number"]} · {q["attempts"]} intents · {q["independent"]} sense ajuda',36,y+36,14,ac.MUTED,maxw=500)
            ac.btn(p,(535,y+12,130,45),"Practica",mouse,True,True)
        p.text(app._rx_message,24,611,15,ac.MUTED,maxw=652)
        ac.btn(p,SCAN,"Analitza partides" if app._rx_kind!="mines" else "Noves partides",mouse,app._rx_kind!="mines" and not app._rx_queue and app._rx_work is None)
        ac.btn(p,NEXT,f"Pàgina següent · {app._rx_page+1}/{pages}",mouse,pages>1)
        ac.btn(p,BACK,"Perfil",mouse);return
    q=app._rx_item;k=q["kind"];g=app._ac_board;status=app._rx_status
    ac.base(p,LABEL[q["concept"]],"Partida real · "+("objectiu limitat, no valoració global" if q["concept"]=="capture" else "objectiu verificable"))
    if k=="mines":draw_mines(p,g,app)
    else:
        ac.board(p,k,app._rx_display or g,*ac.ROUND_BOARD)
        if not status and app._rx_hint>=2:ac.mark_point(p,k,dest(k,app._rx_options[0]),ac.GOLD)
        elif not status and app._ac_selected is not None:ac.mark_point(p,k,app._ac_selected,ac.GOLD)
        elif status and status!="reply":ac.mark_point(p,k,dest(k,app._rx_chosen),ac.RED if status=="wrong" else ac.GREEN)
    ac.panel(p,(458,137,218,429),ac.SIDE,ac.GOLD)
    p.text("OBJECTIU",470,151,18,ac.GOLD,"bold")
    wrapped(p,WHY[q["concept"]],470,183,193,16,ac.IVORY,maxlines=5)
    if not status:
        if app._rx_hint:p.text("Pista "+str(app._rx_hint)+"/2",470,301,17,ac.GOLD)
        if app._rx_hint==1:wrapped(p,"Compara les opcions abans d'escollir. "+("Compta les caselles veïnes." if k=="mines" else "Comprova la resposta immediata."),470,329,193,15,ac.MUTED)
        if app._rx_hint>=2:wrapped(p,"Una destinació possible està marcada al tauler.",470,329,193,15,ac.MUTED)
        if k!="mines":
            for m,r in ac.promotion_rows(app):ac.btn(p,r,"Promoció" if m[2] else "Sense promoció",mouse)
            if not app._ac_pending:
                for source,r in ac.hand_rows(app):ac.btn(p,r,N["SH_NAMES"][-source],mouse)
    else:
        title={"correct":"Correcte!","wrong":"Torna-ho a provar","revealed":"Solució mostrada","reply":"Resposta rival"}[status]
        p.text(title,470,301,18,ac.GREEN if status=="correct" else ac.GOLD,"bold",maxw=195)
        note="La jugada compleix l'objectiu." if status=="correct" else "La jugada no compleix l'objectiu." if status=="wrong" else "Una solució vàlida de les "+str(len(app._rx_options))+" disponibles." if status=="revealed" else "El rival aprofita l'amenaça immediata."
        wrapped(p,note,470,334,193,16,ac.IVORY)
        if status!="reply":
            original=q["original"];original=tuple(original) if isinstance(original,list) else original
            p.text("Jugada original:",470,445,14,ac.MUTED)
            text=str(original) if k=="mines" else ("Passa" if original is None else ac.notation(k,original))
            p.text(text,470,468,16,ac.IVORY,maxw=195)
    p.text(app._ac_notice,24,566,14,ac.RED,maxw=652)
    ac.btn(p,HINT,"Pista",mouse,not status and app._rx_hint<2)
    ac.btn(p,RETRY,"Tornar a intentar",mouse,bool(status))
    ac.btn(p,SOLVE,"Resoldre",mouse,status!="revealed",True)
    ac.btn(p,LINE,"Veure resposta",mouse,app._rx_reply is not None)
    p.text(f'{q["attempts"]} intents · {q["correct"]} encerts · {q["independent"]} sense ajuda · {q["reveals"]} solucions',24,657,15,ac.MUTED,maxw=652)
    ac.btn(p,BACK,"Exercicis",mouse)
def install(namespace):
    global N
    N=namespace;App=N["App"];pg=N["pygame"]
    oldp,oldd,oldu=App.process,App.draw,App.update
    def process(app,events):
        if app.state not in (LIST,PLAY):
            if app.state=="academy_strategy_profile" and ac.progress()["coach"]:
                for e in events:
                    if e.type==pg.MOUSEBUTTONDOWN and e.button==1 and contains(OPEN,e.pos):open_list(app,app._sp_kind);return
            return oldp(app,events)
        for e in events:
            if e.type==pg.QUIT:app.running=False;return
            if e.type==pg.KEYDOWN and e.key in (pg.K_ESCAPE,pg.K_m):
                app.state="academy_strategy_profile" if app.state==LIST else LIST;return
            if e.type!=pg.MOUSEBUTTONDOWN or e.button!=1:continue
            pos=e.pos
            if contains(BACK,pos):app.state="academy_strategy_profile" if app.state==LIST else LIST;return
            if app.state==LIST:
                for k,r in zip(KINDS,TABS):
                    if contains(r,pos):open_list(app,k);return
                if contains(SCAN,pos) and app._rx_kind!="mines" and not app._rx_queue and app._rx_work is None:start_scan(app);return
                if contains(NEXT,pos):app._rx_page=(app._rx_page+1)%max(1,(len(items(app))+4)//5);return
                for i,q in enumerate(items(app)[app._rx_page*5:app._rx_page*5+5]):
                    if contains((535,212+i*79,130,45),pos):open_item(app,q);return
            else:
                if contains(HINT,pos) and not app._rx_status:app._rx_hint=min(2,app._rx_hint+1);return
                if contains(RETRY,pos) and app._rx_status:retry(app);return
                if contains(SOLVE,pos):solve(app);return
                if contains(LINE,pos):line(app);return
                if app._rx_status:return
                k=app._rx_item["kind"]
                if k=="mines":
                    i=mine_cell(app._ac_board,pos)
                    if i is not None:submit(app,i)
                    return
                if app._ac_pending:
                    for m,r in ac.promotion_rows(app):
                        if contains(r,pos):submit(app,m);return
                    return
                for source,r in ac.hand_rows(app):
                    if contains(r,pos):ac.select_source(app,source);return
                ac.choose_point(app,ac.board_hit(k,pos),submit);return
    def draw_app(app):
        if app.state in (LIST,PLAY):return draw(app)
        oldd(app)
        if app.state=="academy_strategy_profile" and ac.progress()["coach"]:ac.btn(ac.painter(),OPEN,"Exercicis reals",N["mouse_pos"](),True,True)
    def update(app):
        if app.state==LIST:
            if app._rx_work is not None or app._rx_queue:scan_step(app)
            return
        if app.state==PLAY:return
        return oldu(app)
    App.process=process;App.draw=draw_app;App.update=update
