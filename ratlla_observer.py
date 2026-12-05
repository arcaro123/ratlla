"""FASE 1: observador local de decisions reals, separat de l'entrenador antic.

No consulta informació oculta, no concedeix punts ni intervé en el motor.
Les valoracions heurístiques són observacions, no errors demostrats.
"""
import copy
import time
from functools import wraps

KINDS=("morris","c4","chess","go","shogi","stratego","dino","mines")
TITLES=("3 en ratlla","4 en ratlla","Escacs","Go","Shogi","Stratego","Dino Run","Buscamines")
N=None
ACTIVE=None
BUTTON=(248,695,428,40)
BACK=(24,695,220,40)
TABS=[(24+(i%4)*165,117+(i//4)*43,155,38) for i in range(8)]
LABELS={
 "win":"Victòria immediata","block":"Bloqueig d'amenaces","fork":"Dobles amenaces",
 "plan":"Preparació de línies","centre":"Control del centre","direction":"Direcció de l'amenaça",
 "tactic":"Captures tàctiques","develop":"Desenvolupament","king":"Seguretat del rei",
 "mate":"Mat","endgame":"Finals","connect":"Connexió de grups","liberties":"Llibertats",
 "capture":"Captures","territory":"Territori aproximat","drop":"Peces de la mà",
 "promotion":"Promocions","coord":"Coordinació","info":"Informació coneguda",
 "flag":"Protecció de la bandera","scout":"Exploradors","exchange":"Intercanvis",
 "unknown":"Decisions sota incertesa","jump":"Precisió del salt","anticipation":"Anticipació",
 "collision":"Patrons d'obstacles","deduction":"Deducció visible","risk":"Decisions incertes",
 "mark":"Marcatge de mines"
}

def normalize(raw):
    raw=raw if isinstance(raw,dict) else {}
    out={}
    for k in KINDS:
        item=raw.get(k,{})
        if not isinstance(item,dict):item={}
        games=item.get("games",0)
        from ratlla_strategy_profile import normalize_history
        data={"games":max(0,min(games,10000000)) if type(games) is int else 0,"metrics":{},"history":normalize_history(k,item.get("history"))}
        ms=item.get("metrics",{})
        if isinstance(ms,dict):
            for name,v in ms.items():
                if name not in LABELS or not isinstance(v,dict):continue
                data["metrics"][name]={q:max(0,min(v.get(q,0),10000000)) if type(v.get(q,0)) is int else 0 for q in ("good","issue","observed")}
                note=v.get("note","")
                data["metrics"][name]["note"]=note[:180] if isinstance(note,str) else ""
        out[k]=data
    return out

def event(name,status,note):
    return [name,status,note]

def lean(g):
    h=copy.copy(g)
    h.__dict__={k:copy.deepcopy(v) for k,v in g.__dict__.items() if k not in ("stack","_ratlla_obs")}
    h.stack=[]
    return h

def wins(k,g,side):
    if k=="c4":
        result=[]
        for c in range(7):
            if not g.legal(c):continue
            r=g.grid[c].index(0);g.grid[c][r]=side
            try:
                line=g.find_four(c,r,side)
                if line:result.append((c,line))
            finally:g.grid[c][r]=0
        return result
    import ratlla_academy as ac
    b=ac.morris_bot(g);role=1 if side=="W" else 2
    result=[]
    for m in b.moves(role):
        win=b.apply(role,m)
        b.undo(role,m)
        if win:result.append((m,None))
    return result

def has_safe_reply(k,b,side,other):
    import ratlla_academy as ac
    # Compare against an alternative before calling a forced loss an error.
    # This search is bounded; unknown is not a demonstrated mistake.
    deadline=time.monotonic()+.025
    for move in ac.legal(k,b):
        if time.monotonic()>deadline:return None
        h=lean(b)
        if k=="morris":h.selected_point=None
        ac.play(k,h,move)
        if h.winner==side or h.draw or not wins(k,h,other):return True
    return False

def c4_forced_fork(g,side):
    if g.winner or g.draw:return False
    other=3-side
    for c in range(7):
        if not g.legal(c):continue
        h=lean(g);h.drop(c,other)
        if h.winner or h.draw or not wins("c4",h,side):return False
    return True

def immediate_mate(k,b):
    # A positive result is proven by the engine's legal moves; a timeout
    # never becomes an accusation. Use a copy so the game remains untouched.
    h=lean(b);side=h.side;deadline=time.monotonic()+.025
    for m in h.legal_moves():
        if time.monotonic()>deadline:return False
        rec=h.make(m)
        try:
            checked=h.in_check() if k=="chess" else h.checked(-side)
            if checked and not h.legal_moves():return True
        finally:h.unmake(rec)
    return False

def board_events(k,b,g,m):
    out=[]
    add=lambda n,s,t:out.append(event(n,s,t))
    if k in ("morris","c4"):
        side=b.turn;other=("B" if side=="W" else "W") if k=="morris" else 3-side
        own=wins(k,b,side);enemy=wins(k,b,other)
        won=g.winner==side
        if own:add("win","good" if won else "issue","Victòria immediata aprofitada." if won else "Hi havia una jugada guanyadora immediata.")
        if not (g.winner or g.draw):
            danger=wins(k,g,other)
            if danger:
                avoidable=has_safe_reply(k,b,side,other)
                add("block","issue" if avoidable else "observed","Hi havia una alternativa que evitava la victòria rival immediata." if avoidable else "Amenaça immediata rival; no s'ha demostrat una defensa.")
            elif enemy:add("block","good","Amenaces immediates bloquejades.")
            forks=wins(k,g,side)
            distinct={v[0][1] if k=="morris" else v[0] for v in forks}
            if len(distinct)>=2:
                forced=k=="c4" and c4_forced_fork(g,side)
                add("fork","good" if forced else "observed","Doble amenaça forçada: cap resposta rival evita la victòria següent." if forced else "Diverses caselles guanyadores; cal comprovar la resposta rival.")
            if k=="c4":
                add("centre","observed","Columna central." if m in (2,3,4) else "Columna exterior.")
                if danger:
                    line=danger[0][1]
                    dx=abs(line[0][0]-line[1][0]);dy=abs(line[0][1]-line[1][1])
                    add("direction","observed","Amenaça "+("vertical" if not dx else "horitzontal" if not dy else "diagonal")+".")
            else:
                pairs=sum(sum(g.board[p]==side for p in line)==2 and any(g.board[p] is None for p in line) for line in g.rules.lines)
                add("plan","observed",str(pairs)+" línies amb dues fitxes pròpies i un buit.")
        return out
    if k=="go":
        color=b.cur;enemy=3-color
        def groups(pos,c):
            seen=set();res=[]
            for i,v in enumerate(pos.board):
                if v!=c or i in seen:continue
                grp,libs=N["go_group"](pos.board,i);seen.update(grp);res.append((grp,libs))
            return res
        before=groups(b,color);after=groups(g,color)
        a=sum(len(grp) for grp,libs in before if len(libs)==1)
        z=sum(len(grp) for grp,libs in after if len(libs)==1)
        if a or z:add("liberties","observed",f"Pedres pròpies en atari: {a} → {z}.")
        if m is not None:
            joined=sum(any(q in grp for q in N["go_group"](g.board,m)[0]) for grp,_ in before)
            if joined>=2:add("connect","good","Has connectat grups abans separats.")
        captured=g.caps[color]-b.caps[color]
        if captured:add("capture","good",f"Has capturat {captured} pedres.")
        x,y=N["go_area"](g.board);old_x,old_y=N["go_area"](b.board)
        delta=(x-old_x) if color==1 else (y-old_y)
        add("territory","observed",f"Àrea provisional pròpia: canvi {delta:+g}; no és territori assegurat.")
        return out
    side=b.side;chess=k=="chess";king=6 if chess else 8
    if g.winner==b.turn:
        checkmate=(chess and g.checkmate) or (not chess and g.checked(g.side))
        add("mate","good" if checkmate else "observed","Mat aconseguit." if checkmate else "Final guanyador.")
    elif immediate_mate(k,b):
        add("mate","issue","Hi havia un mat immediat legal que no s'ha jugat.")
    if m[0]>=0:
        piece=abs(b.board[m[0]])
        if chess and b.move_count<20 and piece in (2,3) and m[0]//8 in (0,7):
            add("develop","observed","Has desenvolupat una peça de la fila inicial.")
    if chess:
        if m[1] in (27,28,35,36):add("centre","observed","Has ocupat una casella central.")
        if sum(abs(v) in (2,3,4,5) for v in g.board)<=6:add("endgame","observed","Posició amb poc material major i menor; revisa activitat i peons.")
        attacked=lambda i:g.attacked(i,-side)
    else:
        if m[0]<0:add("drop","observed","Has utilitzat una peça de la mà.")
        if m[2]:add("promotion","observed","Has promocionat una peça.")
        elif any(x[:2]==m[:2] and x[2] for x in b.legal_moves()):
            add("promotion","observed","Hi havia una promoció opcional; compara les dues variants.")
        if g.board[m[1]]*side>0:
            # targets excludes allied destinations; use geometric proximity instead.
            near=sum(1 for i,v in enumerate(g.board) if v*side>0 and i!=m[1] and max(abs(i//9-m[1]//9),abs(i%9-m[1]%9))==1)
            add("coord","observed",f"Peces pròpies adjacents: {near}. No implica defensa legal.")
        attacked=lambda i:any(i in g.targets(j) for j,v in enumerate(g.board) if v*side<0)
    if not (g.winner or g.draw):
        ki=g.board.index(king*side)
        if chess:
            zone=[i for i in range(64) if max(abs(i//8-ki//8),abs(i%8-ki%8))<=1]
        else:
            zone=[i for i in range(81) if max(abs(i//9-ki//9),abs(i%9-ki%9))<=1]
        add("king","observed",f"Caselles de l'entorn del rei sota atac geomètric: {sum(attacked(i) for i in zone)}.")
        threats=[r for r in g.legal_moves() if g.board[r[1]]*side>0 and abs(g.board[r[1]])!=king]
        if threats:add("tactic","observed",f"El rival té {len(threats)} captures legals; poden ser intercanvis favorables o desfavorables.")
    if b.board[m[1]]*side<0:add("tactic","observed","Has capturat una peça; cal valorar la compensació.")
    return out

def stratego_view(g):
    # No rank of an unknown opponent is read by the analysis.
    return {p:(v[0],v[1] if v[0]==1 or p in g.revealed else None) for p,v in g.board.items()}

def stratego_events(board,p,q,moved):
    import ratlla_stratego as st
    side,rank=board[p];target=board.get(q);out=[]
    if target and target[0]!=side:
        if target[1] is None:
            out.append(event("unknown","observed","Atac amb identitat desconeguda; no es pot garantir el resultat."))
            if q in moved:out.append(event("info","observed","La peça rival s'havia mogut: no pot ser bandera ni bomba."))
        else:
            v=st.combat(rank,target[1])
            out.append(event("exchange","observed","Intercanvi amb rang conegut: "+("guanya" if v>0 else "empat" if v==0 else "perd")+" el combat."))
    if rank==2:out.append(event("scout","observed","Has utilitzat un explorador."))
    flag=next((x for x,v in board.items() if v==(1,0)),None)
    if flag is not None:
        adjacent=lambda x:abs(x[0]-flag[0])+abs(x[1]-flag[1])==1
        if adjacent(p) and not adjacent(q):out.append(event("flag","observed","Has allunyat una peça de la bandera; revisa la cobertura."))
    return out

def mine_visible(g):
    # counts is only indexed at opened cells. Flags are hypotheses, not facts.
    opened=set(g.opened);known_mines=set();safe=set()
    changed=True
    while changed:
        prev=(len(known_mines),len(safe))
        for i in opened:
            ns=set(g.neighbors(i));unknown=ns-opened-known_mines-safe
            remain=g.counts[i]-len(ns&known_mines)
            if remain==0:safe.update(unknown)
            elif remain==len(unknown) and remain>0:known_mines.update(unknown)
        changed=prev!=(len(known_mines),len(safe))
    return safe,known_mines

def append(g,number,events,move=""):
    rows=getattr(g,"_ratlla_obs",[])
    # Replace observations from abandoned variations after undo.
    if number is not None:rows=[r for r in rows if r[0] is None or r[0]<number]
    rows.append([number,events,str(move)[:80]]);g._ratlla_obs=rows[-500:]

def guarded(g,k):
    return ACTIVE is not None and ACTIVE[0] is g and ACTIVE[1]==k

def observe_method(cls,name,k):
    old=getattr(cls,name)
    @wraps(old)
    def wrapped(g,*args,**kwargs):
        if not guarded(g,k):return old(g,*args,**kwargs)
        before=lean(g);n=g.move_count
        result=old(g,*args,**kwargs)
        if g.move_count>n:
            try:
                if k=="morris":m=tuple(None if p is None else N["IDX"][p] for p in g.last_move)
                elif k=="c4":m=g.last_move[0]
                elif k=="go":m=g.last_move
                else:m=args[0]
                import ratlla_academy as ac
                label="Passa" if m is None else ac.notation(k,m)
                append(g,g.move_count,board_events(k,before,g,m),label)
            except Exception as exc:print("Observador:",type(exc).__name__)
        return result
    setattr(cls,name,wrapped)

def hook_special():
    import ratlla_stratego as st
    old_play=st.Game.play
    @wraps(old_play)
    def play(g,p,q):
        active=guarded(g,"stratego") and g.turn==1
        if active:
            view=stratego_view(g);moved=set(g.moved)
        result=old_play(g,p,q)
        if active and result:
            try:append(g,g.moves,stratego_events(view,p,q,moved),f"{p} → {q}")
            except Exception as exc:print("Observador Stratego:",type(exc).__name__)
        return result
    st.Game.play=play
    cls=N["MinesRun"]
    for name in ("reveal","flag"):
        old=getattr(cls,name)
        def wrapper(old,name):
            @wraps(old)
            def call(g,i):
                if not guarded(g,"mines") or getattr(g,"_obs_nested",False):return old(g,i)
                n=g.move_count;started=g.started;opened=i in g.opened;flagged=i in g.flags
                safe,mines=mine_visible(g) if started else (set(),set())
                from ratlla_real_exercises import mine_candidate
                puzzle=mine_candidate(g,i,name,safe,mines) if started and not opened and not flagged else None
                g._obs_nested=True
                try:result=old(g,i)
                finally:g._obs_nested=False
                if g.move_count>n:
                    if name=="flag":
                        es=[event("mark","observed" if flagged or i not in safe|mines else "good" if i in mines else "issue","Bandera retirada." if flagged else "Marca coherent amb la deducció." if i in mines else "La informació visible permet deduir que és segura." if i in safe else "Bandera sense certesa demostrada.")]
                    elif not started:es=[event("deduction","observed","Primer clic segur per les regles.")]
                    elif opened:es=[event("risk","observed","Obertura de veïns a partir de banderes; comprova les hipòtesis.")]
                    elif i in safe:es=[event("deduction","good","Casella deduïda com a segura.")]
                    elif i in mines:es=[event("deduction","issue","Els números visibles permetien deduir una mina.")]
                    else:es=[event("risk","observed","Casella sense certesa segons les regles de deducció simples.")]
                    append(g,g.move_count,es,f"{name}: {i//g.n+1},{i%g.n+1}")
                    if puzzle:
                        pool=getattr(g,"_real_mine_puzzles",[]);g._real_mine_puzzles=(pool+[puzzle])[-12:]
                return result
            return call
        setattr(cls,name,wrapper(old,name))
    cls=N["DinoRun"];old_jump=cls.jump
    @wraps(old_jump)
    def jump(g):
        active=guarded(g,"dino") and g.started and not g.paused and not g.winner
        prev=(g.jumps,g.vy)
        if active:
            distances=[h["x"]-N["DINO_X"]-54 for h in g.hazards if not h.get("warn") and h["x"]+h["w"]>=N["DINO_X"]]
        result=old_jump(g)
        if active:
            accepted=prev!=(g.jumps,g.vy)
            es=[event("jump","observed","Salt executat." if accepted else "Intent de salt sense canvi de moviment.")]
            if distances and accepted:
                frames=max(0,min(distances))/max(1,g.speed)
                es.append(event("anticipation","observed",f"Salt a uns {round(frames)} passos de simulació de l'obstacle més proper; estimació."))
            append(g,None,es,f"{g.seconds:.1f} s")
        return result
    cls.jump=jump

def commit(k,g):
    if getattr(g,"_obs_done",False):return
    rows=getattr(g,"_ratlla_obs",[])
    limit=getattr(g,"moves",getattr(g,"move_count",0))
    rows=[r for r in rows if r[0] is None or r[0]<=limit]
    if k=="dino" and getattr(g,"hit","") and not g.complete:
        rows=rows+[[None,[event("collision","observed","Final de cursa: "+str(g.hit)[:100])],f"{g.seconds:.1f} s"]]
    if not rows:return
    ac=N["SAVE"].setdefault("academy",{})
    if "observations" not in ac:ac["observations"]=normalize({})
    data=ac["observations"][k]
    data["games"]+=1
    for row in rows:
        for name,status,note in row[1]:
            m=data["metrics"].setdefault(name,{"good":0,"issue":0,"observed":0,"note":""})
            m[status]+=1;m["note"]=note
    from ratlla_strategy_profile import record_session
    record_session(data,k,rows)
    if k=="mines":
        from ratlla_real_exercises import add_puzzles
        add_puzzles(getattr(g,"_real_mine_puzzles",[]))
    g._obs_done=True
    N["write_save"]()

def draw(app):
    import ratlla_academy as ac
    N["select_screen"](False);p=ac.painter();mouse=N["mouse_pos"]()
    k=getattr(app,"_obs_kind","morris")
    from ratlla_strategy_profile import data_for
    data=data_for(k)
    ac.base(p,"Observador de partides","Anàlisi de decisions reals · valoracions prudents")
    for game,title,r in zip(KINDS,TITLES,TABS):ac.btn(p,r,title,mouse,True,game==k)
    p.text(f'{data["games"]} partides registrades · '+("Perfil provisional" if data["games"]<5 else "Mostra disponible"),24,213,18,ac.GOLD,maxw=650)
    metrics=sorted(data["metrics"].items(),key=lambda x:(-x[1]["issue"],-sum(x[1][s] for s in ("good","issue","observed")),x[0]))
    page=getattr(app,"_obs_page",0);pages=max(1,(len(metrics)+3)//4);page=min(page,pages-1);app._obs_page=page
    if not metrics:
        p.text("Encara no hi ha decisions registrades.",24,268,22,ac.IVORY,maxw=650)
        p.text("Completa una partida contra el bot o una partida individual.",24,312,17,ac.MUTED,maxw=650)
    for i,(name,metric) in enumerate(metrics[page*4:page*4+4]):
        y=248+i*97
        ac.panel(p,(24,y,652,89),ac.SIDE,ac.LINE)
        p.text(LABELS[name],37,y+8,19,ac.GOLD,"bold",maxw=625)
        p.text(f'{metric["good"]} encerts · {metric["issue"]} errors demostrats · {metric["observed"]} observacions',37,y+34,15,ac.IVORY,maxw=625)
        p.text(metric["note"],37,y+58,14,ac.MUTED,maxw=625)
    ac.btn(p,(24,647,150,38),"Anterior",mouse,page>0)
    p.text(f"{page+1} / {pages}",350,654,16,ac.MUTED,align="center")
    ac.btn(p,(526,647,150,38),"Següent",mouse,page+1<pages)
    ac.btn(p,BACK,"Entrenador",mouse)
    p.text("Sense dades inventades ni ajuda online",670,708,13,ac.MUTED,align="right")

def install(namespace):
    global N
    N=namespace
    for k,cls,methods in (("morris","Morris",("handle_click",)),("c4","Connect4",("drop",)),("chess","Chess",("play",)),("go","Go",("handle_click","pass_move")),("shogi","Shogi",("play",))):
        for name in methods:observe_method(N[cls],name,k)
    hook_special()
    import ratlla_academy as ac
    from ratlla_home import contains
    App=N["App"];pg=N["pygame"]
    oldp,oldd,oldu,oldf=App.process,App.draw,App.update,App.finish
    def process(app,events):
        global ACTIVE
        if app.state=="academy_observer":
            for e in events:
                if e.type==pg.QUIT:app.running=False;return
                if e.type==pg.KEYDOWN and e.key in (pg.K_ESCAPE,pg.K_m):app.state="academy_coach";return
                if e.type==pg.MOUSEBUTTONDOWN and e.button==1:
                    if contains(BACK,e.pos):app.state="academy_coach";return
                    for k,r in zip(KINDS,TABS):
                        if contains(r,e.pos):app._obs_kind=k;app._obs_page=0;return
                    if contains((24,647,150,38),e.pos):app._obs_page=max(0,app._obs_page-1)
                    if contains((526,647,150,38),e.pos):app._obs_page+=1
            return
        if app.state=="academy_coach" and ac.progress()["coach"]:
            for e in events:
                if e.type==pg.MOUSEBUTTONDOWN and e.button==1 and contains(BUTTON,e.pos):
                    app._obs_kind=app._ac_kind;app._obs_page=0;app.state="academy_observer";return
        g=getattr(app,"game",None);k=getattr(app,"kind",None)
        if app.state=="stratego_play":ACTIVE=(app._st_game,"stratego")
        elif app.state=="play" and g is not None and ((k in ac.GAMES and app.mode=="bot" and g.turn==app.me) or (k in ("mines","dino") and app.mode=="solo")):
            ACTIVE=(g,k)
        try:return oldp(app,events)
        finally:
            ACTIVE=None
            if app.state=="stratego_result":commit("stratego",app._st_game)
    def draw_app(app):
        if app.state=="academy_observer":return draw(app)
        oldd(app)
        if app.state=="academy_coach" and ac.progress()["coach"]:ac.btn(ac.painter(),BUTTON,"Observador de partides",N["mouse_pos"](),True,True)
    def update(app):
        if app.state=="academy_observer":return
        result=oldu(app)
        if app.state=="stratego_result":commit("stratego",app._st_game)
        return result
    def finish(app):
        g=app.game;k=app.kind
        result=oldf(app)
        if g is not None and (g.winner or g.draw) and ((k in ac.GAMES and app.mode=="bot") or (k in ("mines","dino") and app.mode=="solo")):commit(k,g)
        return result
    App.process=process;App.draw=draw_app;App.update=update;App.finish=finish
    from ratlla_strategy_profile import install as install_profile
    install_profile(namespace)
