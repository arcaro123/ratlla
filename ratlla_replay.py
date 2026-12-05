"""Local archive, analysis and playable alternatives; original games never change."""
import copy
import time
import ratlla_academy as ac
import ratlla_training as tr
from ratlla_home import contains, SIDE, PANEL, GOLD, IVORY, MUTED, LINE
STATES=("academy_history","academy_scan","academy_replay","academy_branch","academy_branch_end")
BACK=(24,695,150,40)
PREV=(182,695,112,40)
NEXT=(302,695,112,40)
ACTION=(422,695,254,40)
OWN=(467,410,198,40)
BEST=(467,457,198,40)
BEFORE=(467,504,198,40)
PAGE_PREV=(24,642,130,38)
PAGE_NEXT=(546,642,130,38)
SIDE_CHOICE=(24,642,318,38)
LINE_STEP=(358,642,318,38)
LINE_ALL=(24,642,652,38)
PASS=(275,695,139,40)
def outcome(g,side):
    if g.draw:return "Taules"
    if not g.winner:return "Sense acabar"
    if side is None:return "Partida acabada"
    return "Victòria" if g.winner==side else "Derrota"
def position_data(k,g):
    if k=="c4":return g.grid
    if k=="shogi":return (g.board,g.hands)
    return g.board
def identify(k,before,after):
    last=after.last_move
    if k=="go":
        if last is None:return None
        if last in ac.legal(k,before):return last
    elif k=="c4":
        if last and last[0] in ac.legal(k,before):return last[0]
    elif k=="morris":
        if last:
            m=tuple(None if p is None else ac.A["IDX"][p] for p in last)
            if m in ac.legal(k,before):return m
    elif last:
        for m in ac.legal(k,before):
            if m[:2]!=tuple(last):continue
            g=lean(before);ac.play(k,g,m)
            if position_data(k,g)==position_data(k,after):return m
    raise ValueError("Moviment no recuperable")
def lean(g):
    h=copy.copy(g);h.__dict__={key:copy.deepcopy(v) for key,v in g.__dict__.items() if key!="stack"};h.stack=[]
    return h

def reconstruct(k,g):
    if not getattr(g,"stack",None) or len(g.stack)>200:raise ValueError("Historial incomplet")
    work=copy.deepcopy(g);reverse=[]
    while work.stack:
        # Keep a lightweight copy of the position after the move.
        after=copy.copy(work);after.__dict__=dict(work.__dict__)
        if not work.undo_one():raise ValueError("Historial incomplet")
        m=identify(k,work,after)
        reverse.append(list(m) if isinstance(m,tuple) else m)
    work.stack=[]
    for f in ("_ratlla_obs","_obs_done","_obs_nested"):work.__dict__.pop(f,None)
    for f in ("selected","selected_point"):
        if hasattr(work,f):setattr(work,f,None)
    for f in ("promotion","sel_moves"):
        if hasattr(work,f):setattr(work,f,[])
    return ac.A["encode_state"](work.__dict__),list(reversed(reverse))
def load_initial(r):
    g=ac.fresh(r["kind"])
    g.__dict__.update(ac.A["decode_state"](copy.deepcopy(r["initial"])))
    g.stack=[];return g
def decode_move(m):return tuple(m) if isinstance(m,list) else m
def apply_record(k,g,m):
    m=decode_move(m)
    if k=="go" and m is None:
        if not g.pass_move(g.turn):raise ValueError("Passi incorrecte")
    elif m in ac.legal(k,g):ac.play(k,g,m)
    else:raise ValueError("Moviment incorrecte")
def make_record(k,g,side,mode,difficulty,date=None):
    if k not in ac.GAMES:return None
    try:initial,moves=reconstruct(k,g)
    except (ValueError,TypeError,KeyError,AttributeError,IndexError):return None
    return {"kind":k,"side":side,"mode":mode,"difficulty":difficulty,"result":outcome(g,side),"date":date or time.strftime("%d/%m/%Y %H:%M"),"initial":initial,"moves":moves}
def archive_game(k,g,side,mode,difficulty,persist=True):
    r=make_record(k,g,side,mode,difficulty)
    if r is None:return False
    history=ac.progress()["archive"]
    if not any(x["kind"]==k and x["moves"]==r["moves"] and x["initial"]==r["initial"] and x.get("side")==side for x in history):
        history.append(r);del history[:-16]
        if persist:ac.A["write_save"]()
    return True
def install(N):
    App=N["App"];old=App.finish
    def finish(app):
        if not app.result and app.kind in ac.GAMES and app.mode in ("bot","local") and app.game is not None:
            archive_game(app.kind,app.game,app.me if app.mode=="bot" else None,app.mode,app.difficulty,persist=False)
        return old(app)
    App.finish=finish
def slot_records():
    out=[]
    for slot in ac.A["SAVE"].get("slots",[]):
        if not isinstance(slot,dict) or slot.get("kind") not in ac.GAMES:continue
        k=slot["kind"]
        try:
            g=ac.fresh(k);g.__dict__.update(ac.A["decode_state"](copy.deepcopy(slot["game"])))
            side=(ac.A["FIRST"][k] if slot.get("human_first") else ac.A["SECOND"][k]) if slot.get("mode")=="bot" else None
            r=make_record(k,g,side,slot.get("mode","local"),slot.get("difficulty","hard"),slot.get("date"))
            if r:out.append(r)
        except (ValueError,TypeError,KeyError,AttributeError,IndexError):continue
    return out
def open_library(app):
    if not ac.progress()["coach"]:return
    app._rp_items=list(reversed(ac.progress()["archive"]))+slot_records()
    app._rp_page=0;app._rp_error="";app.state="academy_history"
def row_rect(i):return (24,158+i*75,652,66)
def select_record(app,r):
    try:g=load_initial(r)
    except (ValueError,TypeError,KeyError,AttributeError,IndexError):
        app._rp_error="No s'ha pogut recuperar la partida.";return
    app._rp_record=r;app._ac_kind=r["kind"]
    app._rp_side=r.get("side") or g.turn
    start_scan(app)
def start_scan(app):
    app._rp_game=load_initial(app._rp_record);app._rp_at=0;app._rp_reviews=[];app._rp_all=[]
    app.state="academy_scan"
def scan_one(app):
    r=app._rp_record;k=r["kind"];g=app._rp_game;i=app._rp_at
    if i>=len(r["moves"]):
        app._rp_reviews=app._rp_reviews or app._rp_all
        app._rp_index=0;app._rp_view="own";app._rp_line=None;app.state="academy_replay";return
    m=decode_move(r["moves"][i])
    try:
        if g.turn==app._rp_side:
            ranked=ac.rank(k,g,False,False,2)
            if ranked and m in dict(ranked):
                L=tr.lesson(k,lean(g),m,ranked)
                app._rp_all.append(L)
                if not L["good"]:app._rp_reviews.append(L)
            elif ranked and k=="go" and m is None:
                own=lean(g);own.pass_move(own.turn)
                best=ranked[0][0];alt=lean(g);ac.play(k,alt,best)
                L={"before":lean(g),"own":own,"best_board":alt,"move":None,"best":best,"title":"Revisa el passi","detail":"Passar pot cedir la iniciativa si encara hi ha grups febles.","advice":tr.why_move(k,g,best,alt),"reply":None,"good":False,"number":own.move_count}
                app._rp_reviews.append(L);app._rp_all.append(L)
        apply_record(k,g,m)
    except (ValueError,TypeError,KeyError,AttributeError,IndexError):
        app._rp_error="Hi ha moviments que no es poden recuperar.";app.state="academy_history";return
    app._rp_at+=1
def side_label(k,s):
    if k=="c4":return "Vermelles" if s==1 else "Daurades"
    return "Blanques" if s=="W" else "Negres"
def label(k,m):return "Passa" if m is None else ac.notation(k,m)
def current(app):return app._rp_reviews[app._rp_index]
def line_step(app):
    L=current(app);k=app._ac_kind
    if app._rp_view!="line" or app._rp_line is None:
        app._rp_line=lean(L["before"]);app._rp_line_moves=[]
        app._rp_view="line"
        m=L["best"]
    else:
        g=app._rp_line
        if g.winner or g.draw or len(app._rp_line_moves)>=6:
            app._rp_line=None;app._rp_view="best";return
        bot=ac.A["make_bot"](k,ac.A["BOT_PARAMS"][k]["medium"])
        m=bot.choose(g,g.turn)
        if m is None and k!="go":return
    g=app._rp_line
    apply_record(k,g,m)
    app._rp_line_moves.append(m)

def branch_start(app):
    L=current(app);k=app._ac_kind
    app._ac_board=copy.deepcopy(L["before"]);app._ac_answer=None
    if k=="morris":app._ac_board.track=True
    app._ac_selected=None;app._ac_pending=[];app._ac_notice=""
    app._rp_branch_side=app._rp_side;app._rp_branch_last=None
    app._rp_branch_initial=app._ac_board.move_count
    app._rp_branch_bot=ac.A["make_bot"](k,ac.A["BOT_PARAMS"][k]["hard"])
    app._rp_branch_due=time.monotonic()+.35
    app.state="academy_branch";tr.prepare(app)
def branch_finish(app):app.state="academy_branch_end"
def branch_submit(app,m):
    g=app._ac_board;k=app._ac_kind
    if g.turn!=app._rp_branch_side or m not in ac.legal(k,g):return
    ac.play(k,g,m);app._rp_branch_last=m
    app._ac_selected=None;app._ac_pending=[];app._ac_rank=[];app._ac_notice=""
    app._rp_branch_due=time.monotonic()+.35
    if g.winner or g.draw:branch_finish(app)
def branch_pass(app):
    g=app._ac_board
    if app._ac_kind=="go" and g.turn==app._rp_branch_side and not g.winner and not g.draw:
        g.pass_move(g.turn);app._rp_branch_last=None;app._ac_rank=[];app._ac_selected=None;app._ac_pending=[]
        app._rp_branch_due=time.monotonic()+.35
        if g.winner or g.draw:branch_finish(app)
def branch_update(app):
    k=app._ac_kind;g=app._ac_board
    if g.winner or g.draw:branch_finish(app);return
    if g.turn==app._rp_branch_side or time.monotonic()<app._rp_branch_due:return
    m=app._rp_branch_bot.choose(g,g.turn)
    if m is None:
        if k=="go":g.pass_move(g.turn)
        else:branch_finish(app);return
    else:ac.play(k,g,m)
    app._rp_branch_last=m
    if g.winner or g.draw:branch_finish(app)
    else:tr.prepare(app)
def update_replay(app):
    if app.state=="academy_scan":scan_one(app)
    elif app.state=="academy_branch":branch_update(app)
def mark(p,k,m,c):
    if m is None:return
    d=m if k in ("go","c4") else m[1]
    if k not in ("go","c4") and m[0] is not None and m[0]>=0:
        ac.mark_point(p,k,m[0],c);p.line(ac.board_point(k,m[0]),ac.board_point(k,d),c,3)
    ac.mark_point(p,k,d,c)
def draw_replay(app):
    p=ac.painter();mouse=ac.A["mouse_pos"]();state=app.state
    if state=="academy_history":
        ac.base(p,"Les meves partides","Tria una partida acabada o desada.")
        rows=app._rp_items[app._rp_page*6:app._rp_page*6+6]
        for i,r in enumerate(rows):
            x,y,w,h=row_rect(i);ac.panel(p,(x,y,w,h),PANEL,GOLD if contains((x,y,w,h),mouse) else LINE)
            p.text(ac.LABELS[r["kind"]]+" · "+str(r.get("result","Partida")),x+14,y+8,23,IVORY,"bold",maxw=625)
            p.text(str(r.get("date",""))+" · "+str(len(r["moves"]))+" jugades",x+14,y+37,17,MUTED)
        if not rows:tr.wrapped(p,"Encara no hi ha partides amb historial. Acaba una partida normal o desa-la per revisar-la aquí.",36,210,620,23)
        if app._rp_error:p.text(app._rp_error,24,612,18,ac.RED,maxw=652)
        ac.btn(p,PAGE_PREV,"Anterior",mouse,app._rp_page>0);ac.btn(p,PAGE_NEXT,"Següent",mouse,(app._rp_page+1)*6<len(app._rp_items))
        ac.btn(p,BACK,"Entrenador",mouse);return
    if state=="academy_scan":
        ac.base(p,"Analitzant partida","Comparant les teves decisions amb alternatives legals.")
        n=len(app._rp_record["moves"])
        p.text(str(app._rp_at)+" / "+str(n)+" jugades revisades",350,290,29,IVORY,"bold",align="center")
        p.rect((45,345,610,15),LINE);p.rect((45,345,round(610*app._rp_at/max(1,n)),15),GOLD)
        ac.btn(p,BACK,"Cancel·la",mouse);return
    if state=="academy_replay":
        ac.base(p,"Revisió de partida",ac.LABELS[app._ac_kind]+" · "+side_label(app._ac_kind,app._rp_side))
        if not app._rp_reviews:tr.wrapped(p,"No s'han trobat moviments analitzables d'aquest color.",36,200,620,23)
        else:
            L=current(app);k=app._ac_kind;view=app._rp_view
            g=app._rp_line if view=="line" else L["before"] if view=="before" else L["best_board"] if view=="best" else L["own"]
            ac.board(p,k,g,*ac.ROUND_BOARD)
            if view=="line":mark(p,k,app._rp_line_moves[-1],GOLD)
            elif view!="before":mark(p,k,L["best"] if view=="best" else L["move"],GOLD if view=="best" else ac.RED if not L["good"] else ac.GREEN)
            if view=="own" and L["reply"] is not None:mark(p,k,L["reply"],ac.RED)
            ac.panel(p,(458,133,218,429),SIDE,GOLD)
            p.text("JUGADA "+str(L["number"]),467,148,23,GOLD,"bold",maxw=200)
            p.text(str(app._rp_index+1)+" / "+str(len(app._rp_reviews))+" revisions",467,181,17,MUTED)
            p.text("Vas jugar:",467,221,18,MUTED);p.text(label(k,L["move"]),467,245,21,IVORY,"bold",maxw=200)
            p.text("Recomanada:",467,284,18,MUTED);p.text(label(k,L["best"]),467,308,21,GOLD,"bold",maxw=200)
            if L["reply"] is not None:
                p.text("Possible resposta:",467,348,17,MUTED,maxw=200);p.text(label(k,L["reply"]),467,371,19,ac.RED,maxw=200)
            ac.btn(p,OWN,"La teva jugada",mouse,True,view=="own");ac.btn(p,BEST,"Millor jugada",mouse,True,view=="best");ac.btn(p,BEFORE,"Posició anterior",mouse,True,view=="before")
            ac.panel(p,(24,571,652,66),SIDE,LINE)
            if view=="line":
                p.text("Possible continuació · "+str(len(app._rp_line_moves))+"/6",36,575,21,GOLD,"bold")
                tr.wrapped(p," · ".join(label(k,m) for m in app._rp_line_moves),36,601,624,16)
            else:
                p.text(L["title"] if view!="best" else "Per què és millor?",36,575,21,GOLD,"bold")
                tr.wrapped(p,L["advice"] if view=="best" else L["detail"],36,601,624,16)
        local=app._rp_record.get("side") is None
        if local:ac.btn(p,SIDE_CHOICE,"Canvia el color analitzat",mouse)
        line_label="Mostra una continuació"
        if app._rp_view=="line":line_label="Següent moviment" if len(app._rp_line_moves)<6 and not (app._rp_line.winner or app._rp_line.draw) else "Torna a la millor jugada"
        ac.btn(p,LINE_STEP if local else LINE_ALL,line_label,mouse,bool(app._rp_reviews))
        ac.btn(p,BACK,"Partides",mouse);ac.btn(p,PREV,"Anterior",mouse,app._rp_index>0);ac.btn(p,NEXT,"Següent",mouse,app._rp_index+1<len(app._rp_reviews));ac.btn(p,ACTION,"Rejuga des d'aquí",mouse,bool(app._rp_reviews),True);return
    k=app._ac_kind;g=app._ac_board;human=g.turn==app._rp_branch_side
    ac.base(p,"Simulació de partida",ac.LABELS[k]+" · "+side_label(k,app._rp_branch_side)+" · Sense modificar l'original")
    ac.board(p,k,g,*ac.ROUND_BOARD);ac.panel(p,(458,133,218,429),SIDE,GOLD)
    p.text("NOVA CONTINUACIÓ",467,150,19,GOLD,"bold",maxw=200)
    p.text(side_label(k,app._rp_branch_side),467,190,25,IVORY,"bold",maxw=200)
    if state=="academy_branch_end":
        p.text(outcome(g,app._rp_branch_side),467,250,25,GOLD,"bold",maxw=200)
        p.text("Original:",467,312,18,MUTED);p.text(str(app._rp_record.get("result")),467,340,21,IVORY,maxw=200)
    else:
        p.text("El teu torn" if human else "Torn del bot",467,237,22,ac.GREEN if human else GOLD,"bold",maxw=200)
        if g.move_count==app._rp_branch_initial:
            p.text("Prova:",467,272,18,MUTED);p.text(label(k,current(app)["best"]),467,298,21,GOLD,"bold",maxw=200);mark(p,k,current(app)["best"],GOLD)
        if human:
            if app._ac_pending:
                for m,r in ac.promotion_rows(app):
                    name=("Promociona" if m[2] else "No promocionis") if k=="shogi" else {2:"Cavall",3:"Alfil",4:"Torre",5:"Reina"}.get(m[2],str(m[2]))
                    ac.btn(p,r,name,mouse)
            else:
                hands=ac.hand_rows(app)
                if hands:p.text("Peces a la mà",467,350,18,GOLD,"bold")
                for source,r in hands:ac.btn(p,r,ac.A["SH_NAMES"][-source]+" ×"+str(g.hands[g.side][-source]),mouse,True,source==app._ac_selected)
                if app._ac_selected is not None:ac.mark_point(p,k,app._ac_selected,GOLD)
                if app._ac_notice:p.text(app._ac_notice,467,331,16,ac.RED,maxw=200)
        if app._rp_branch_last is not None:mark(p,k,app._rp_branch_last,MUTED)
    ac.panel(p,(24,571,652,112),SIDE,LINE)
    if state=="academy_branch_end":
        p.text("Resultat: "+outcome(g,app._rp_branch_side),36,583,22,GOLD,"bold",maxw=624)
        tr.wrapped(p,"És una continuació possible, no una predicció del resultat original.",36,620,624,19)
        ac.btn(p,ACTION,"Torna a provar",mouse,True,True)
    else:
        p.text("Juga tu contra l'entrenador",36,583,22,IVORY,"bold")
        tr.wrapped(p,current(app)["advice"] if g.move_count==app._rp_branch_initial else "Continua amb les regles normals. El resultat no afecta els teus punts.",36,620,624,18)
        ac.btn(p,ACTION,"Finalitza simulació",mouse,True,True)
        if k=="go":ac.btn(p,PASS,"Passa",mouse,human and not app._ac_pending)
    ac.btn(p,BACK,"Revisió",mouse)
def process_replay(app,events):
    pg=ac.A["pygame"]
    for e in events:
        if e.type==pg.QUIT:app.running=False;return
        state=app.state
        cancel=e.type==pg.KEYDOWN and e.key in (pg.K_ESCAPE,pg.K_m)
        if not cancel and (e.type!=pg.MOUSEBUTTONDOWN or e.button!=1):continue
        if cancel or contains(BACK,e.pos):
            app.state="academy_coach" if state=="academy_history" else "academy_replay" if state in ("academy_branch","academy_branch_end") else "academy_history";return
        pos=e.pos
        if state=="academy_history":
            if contains(PAGE_PREV,pos):app._rp_page=max(0,app._rp_page-1);return
            if contains(PAGE_NEXT,pos) and (app._rp_page+1)*6<len(app._rp_items):app._rp_page+=1;return
            for i,r in enumerate(app._rp_items[app._rp_page*6:app._rp_page*6+6]):
                if contains(row_rect(i),pos):select_record(app,r);return
        elif state=="academy_replay":
            if contains(SIDE_CHOICE,pos) and app._rp_record.get("side") is None:
                k=app._ac_kind;app._rp_side=ac.A["SECOND"][k] if app._rp_side==ac.A["FIRST"][k] else ac.A["FIRST"][k];start_scan(app);return
            if not app._rp_reviews:continue
            if contains(LINE_STEP if app._rp_record.get("side") is None else LINE_ALL,pos):line_step(app);return
            if contains(PREV,pos):app._rp_index=max(0,app._rp_index-1);app._rp_view="own";return
            if contains(NEXT,pos):app._rp_index=min(len(app._rp_reviews)-1,app._rp_index+1);app._rp_view="own";return
            if contains(OWN,pos):app._rp_view="own";return
            if contains(BEST,pos):app._rp_view="best";return
            if contains(BEFORE,pos):app._rp_view="before";return
            if contains(ACTION,pos):branch_start(app);return
        elif state=="academy_branch_end":
            if contains(ACTION,pos):branch_start(app);return
        elif state=="academy_branch":
            if contains(ACTION,pos):branch_finish(app);return
            if app._ac_board.turn!=app._rp_branch_side:continue
            if contains(PASS,pos) and app._ac_kind=="go" and not app._ac_pending:branch_pass(app);return
            if app._ac_pending:
                for m,r in ac.promotion_rows(app):
                    if contains(r,pos):branch_submit(app,m);return
                continue
            for source,r in ac.hand_rows(app):
                if contains(r,pos):ac.select_source(app,source);return
            ac.choose_point(app,ac.board_hit(app._ac_kind,pos),branch_submit);return
