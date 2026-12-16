"""Personal adaptive opponent and persistent, game-specific practice reports."""
import copy
import time
import ratlla_academy as ac
from ratlla_home import contains, SIDE, PANEL, GOLD, IVORY, MUTED, LINE, ACTIVE

GAMES=ac.GAMES
LABELS=ac.LABELS
ADVICE={
    "morris":(("Prepara dues línies de tres alhora.","Aprofita fitxes que poden completar més d'una línia."),
              ("Bloqueja les línies de dos del rival.","Vigila les fitxes que poden moure's i completar una línia.")),
    "c4":(("Crea dues amenaces de quatre en torns futurs.","Controla les columnes centrals i evita donar suport al rival."),
          ("Abans de jugar, busca una victòria rival immediata.","No deixis una casella de suport sota una amenaça rival.")),
    "chess":(("Busca captures segures, escacs i amenaces dobles.","Activa les peces abans d'iniciar un atac al rei."),
             ("Comprova escacs, captures i amenaces del rival.","Protegeix les peces penjades i la seguretat del rei.")),
    "go":(("Pressiona grups amb poques llibertats i captura en atari.","Connecta les pedres per construir influència i territori."),
          ("Salva grups amb una o dues llibertats.","Connecta grups febles i evita l'autocaptura.")),
    "shogi":(("Combina peces del tauler amb les peces de la mà.","Busca promocions i amenaces coordinades al rei."),
             ("Vigila també les peces capturades que el rival pot posar.","Protegeix el rei i evita perdre peces sense compensació.")),
}
TABS=tuple((24+i*131,116,124,39) for i in range(5))
PLAY=(24,646,652,42)
BACK=(24,695,210,40)
FINISH=(448,695,228,40)
PASS=(275,695,163,40)
REPORT_BACK=(24,695,242,40)
REPORT_PLAY=(350,695,326,40)
REVIEW_OWN=(24,695,155,40)
REVIEW_BEST=(187,695,155,40)
REVIEW_END=(350,695,145,40)
REVIEW_NEXT=(503,695,173,40)
REVIEW_LAST=(448,695,228,40)

def profile(k):
    return ac.progress()["training"][k]

def percent(p,success,total):
    return None if not p[total] else round(100*p[success]/p[total])

def weak(p):
    a=percent(p,"attack_good","attacks")
    d=percent(p,"defense_good","defenses")
    if p["attacks"]<2 and p["defenses"]<2:return "balanced"
    if a is None:return "defense" if d<75 else "balanced"
    if d is None:return "attack" if a<75 else "balanced"
    if min(a,d)>=85:return "balanced"
    return "defense" if d<=a else "attack"

def observed_focus(metrics):
    """Only proven recurring errors count; heuristic observations never do."""
    counts={}
    for focus,keys in (("attack",("win","mate")),("defense",("block",))):
        errors=sum(metrics.get(key,{}).get("issue",0) for key in keys)
        successes=sum(metrics.get(key,{}).get("good",0) for key in keys)
        if errors>=2 and errors>successes:counts[focus]=errors/(errors+successes)
    return max(counts,key=counts.get) if counts else "balanced"

def coach_focus(k,p):
    focus=weak(p)
    if focus!="balanced":return focus
    metrics=ac.progress().get("observations",{}).get(k,{}).get("metrics",{})
    return observed_focus(metrics)

def adaptive_stage(p):
    """Increase search depth only when enough decisions have been observed."""
    n=p["moves"]
    if n<12:return 1
    quality=p["best"]/max(1,n)
    if n>=80 and quality>=.75:return 5
    if n>=40 and quality>=.60:return 4
    if n>=24 and quality>=.45:return 3
    return 2

def personal_challenge(app):
    import ratlla_positions as positions
    import ratlla_editor as editor
    k=app._ac_kind
    if not ac.progress()["coach"]:return
    records=[r for r in reversed(ac.progress()["archive"]) if r.get("kind")==k and r.get("side") is not None][:3]
    deadline=time.monotonic()+.65
    for record in records:
        if time.monotonic()>=deadline:break
        try:d,goal,solutions,n=positions.missed_challenge(record,deadline)
        except (ValueError,TypeError,KeyError,AttributeError,IndexError):continue
        editor.open_editor(app,k)
        app._ed_draft=d;app._ed_goal=goal;app._ed_solution=solutions
        app._ed_source="La teva partida · jugada "+str(n)
        editor.start_practice(app,True)
        return
    app._tr_challenge_notice="No hi ha cap repte verificat a les últimes partides."

def flip(k,g):
    h=copy.deepcopy(g)
    if k=="morris":h.turn="B" if h.turn=="W" else "W";h.selected_point=None
    elif k=="c4":h.turn=3-h.turn
    elif k=="go":h.cur=3-h.cur
    else:h.side=-h.side
    return h

def tactical_gain(k,g,m):
    if k=="morris":
        b=ac.morris_bot(g);return 12 if b.apply(1 if g.turn=="W" else 2,m) else 0
    if k=="c4":
        h=copy.deepcopy(g);h.drop(m,g.turn);return 12 if h.winner else 0
    if k=="go":
        res=ac.A["go_play"](g.board,m,g.cur)
        return min(12,2*res[1]) if res else 0
    v=abs(g.board[m[1]])
    values=(0,1,3,3,5,9,12) if k=="chess" else (0,1,3,3,4,5,8,10,12,5,5,5,5,10,12)
    return (values[v] if v<len(values) else 0)+(2 if m[2] else 0)

def threat(k,g):
    if g.winner or g.draw:return 0
    if k=="morris":
        b=ac.morris_bot(g);role=1 if g.turn=="W" else 2;wins=0
        for m in b.moves(role):
            win=b.apply(role,m);b.undo(role,m);wins+=int(win)
        return min(12,6*wins)
    if k=="c4":
        wins=0
        for c in range(7):
            if g.legal(c):
                row=g.grid[c].index(0);g.grid[c][row]=g.turn
                try:wins+=int(bool(g.find_four(c,row,g.turn)))
                finally:g.grid[c][row]=0
        return min(12,6*wins)
    if k=="go":
        seen=set();danger=0
        for i,v in enumerate(g.board):
            if v!=3-g.cur or i in seen:continue
            group,libs=ac.A["go_group"](g.board,i);seen.update(group)
            if len(libs)==1:
                point=next(iter(libs))
                if g.is_legal(point):danger=max(danger,min(12,2*len(group)))
        return danger
    # Use pseudo-legal capture opportunities for threat detection; a flipped
    # position is only a counterfactual, not a legal game state.
    moves=g.gen() if k=="chess" else g.pseudo()
    king=6 if k=="chess" else 8
    return max((tactical_gain(k,g,m) for m in moves if abs(g.board[m[1]])!=king),default=0)

def features(k,g,m,own_before=None):
    if own_before is None:own_before=threat(k,g)
    gain=tactical_gain(k,g,m)
    h=copy.deepcopy(g);ac.play(k,h,m)
    if h.winner:return (12,0) if h.winner==g.turn else (gain,12)
    if h.draw:return (gain,0)
    own_after=threat(k,flip(k,h))
    return (min(12,gain+max(0,own_after-own_before)),threat(k,h))

def observe(k,g,m,ranked,p):
    """Compare actual play to a local engine suggestion, not an absolute rating."""
    if not ranked:return "", ""
    scores=dict(ranked);best,top=ranked[0]
    if m not in scores:return "", ""
    own=threat(k,g);enemy=threat(k,flip(k,g))
    attack,risk=features(k,g,m,own)
    target_attack,target_risk=features(k,g,best,own) if m!=best else (attack,risk)
    good=top-scores[m]<=1e-6
    p["moves"]+=1;p["best"]+=int(good);p["aggressive"]+=int(attack>=2)
    attack_note=defense_note=""
    if max(attack,target_attack)>0:
        p["attacks"]+=1
        success=good or attack>=target_attack
        p["attack_good"]+=int(success)
        attack_note=("Bona oportunitat d'atac: "+ac.notation(k,m) if success else
                     "Atac a millorar: "+ac.notation(k,m)+"; valora "+ac.notation(k,best))
        p["last_attack"]=attack_note
    if max(enemy,risk,target_risk)>0:
        p["defenses"]+=1
        success=good or risk<=target_risk
        p["defense_good"]+=int(success)
        defense_note=("Bona defensa: "+ac.notation(k,m) if success else
                      "Defensa a millorar: "+ac.notation(k,m)+"; valora "+ac.notation(k,best))
        p["last_defense"]=defense_note
    return attack_note,defense_note

def immediate_reply(k,g):
    if g.winner or g.draw:return None,0
    moves=ac.legal(k,g)
    if not moves:return None,0
    m=max(moves,key=lambda m:tactical_gain(k,g,m))
    gain=tactical_gain(k,g,m)
    return (m,gain) if gain>0 else (None,0)

def piece_name(k,v):
    names=("","peó","cavall","alfil","torre","reina","rei") if k=="chess" else ("","peó","llança","cavall","plata","or","alfil","torre","rei","peó promocionat","llança promocionada","cavall promocionat","plata promocionada","alfil promocionat","torre promocionada")
    return names[abs(v)] if 0<abs(v)<len(names) else "peça"

def why_move(k,g,m,h):
    if h.winner==g.turn:return "Amb aquesta jugada guanyes la partida."
    if k in ("morris","c4"):
        n=threat(k,flip(k,h))
        if n>=12:return "Crees diverses opcions de victòria al pròxim torn."
        if n>=6:return "Crees una amenaça de victòria al pròxim torn."
        if threat(k,flip(k,g))>threat(k,h):return "Redueixes les opcions de victòria immediata del rival."
        if k=="c4":
            if m==3:return "La columna central participa en més línies de quatre."
            return "Construeix connexions i comprova les diagonals abans de posar la fitxa."
        return "Busca una fitxa que participi en dues línies i mantingui espai per moure's."
    if k=="go":
        nb,cap=ac.A["go_play"](g.board,m,g.cur)
        group,libs=ac.A["go_group"](nb,m)
        if cap:return "Captures "+str(cap)+" pedres i redueixes la força rival."
        if threat(k,flip(k,g))>threat(k,h):return "Redueixes el risc de captura dels teus grups."
        return "El grup queda amb "+str(len(libs))+" llibertats. "+("Evita quedar en atari." if len(libs)==1 else "Les connexions donen seguretat i influència.")
    f,d,pr=m[:3]
    if g.board[d]:return "Captures "+piece_name(k,g.board[d])+"; comprova si el rival pot recapturar."
    if pr:return "Promociones la peça per ampliar les seves opcions."
    if k=="shogi" and f<0:return "Reintrodueixes una peça de la mà per augmentar la pressió."
    if threat(k,flip(k,g))>threat(k,h):return "Redueixes una amenaça de captura del rival."
    if k=="chess" and h.in_check():return "Dones escac i obligues el rival a respondre."
    if k=="shogi" and h.checked(h.side):return "Dones escac i forces una resposta del rival."
    if k=="chess" and f>=0 and abs(g.board[f]) in (2,3) and f//8 in (0,7):
        return "Desenvolupes una peça menor i augmentes la seva activitat."
    if k=="chess" and d in (27,28,35,36):return "Ocupes el centre, des d'on pots controlar més caselles."
    return "Millores l'activitat de les peces segons el motor; vigila la resposta rival."

def lesson(k,g,m,ranked):
    scores=dict(ranked);best,top=ranked[0]
    own=copy.deepcopy(g);alternative=copy.deepcopy(g)
    ac.play(k,own,m);ac.play(k,alternative,best)
    gap=max(0,top-scores[m]);good=gap<=1e-6
    reply,risk=immediate_reply(k,own)
    other_reply,other_risk=immediate_reply(k,alternative)
    attack,pressure=features(k,g,m)
    better_attack,better_pressure=features(k,g,best)
    if k in ("morris","c4") and risk>=12 and other_risk<12:
        title="Error de defensa"
        detail="El rival pot guanyar amb "+ac.notation(k,reply)+"."
    elif k in ("morris","c4") and better_attack>=12 and attack<12:
        title="Oportunitat d'atac"
        detail="Hi havia una jugada que guanyava o creava una amenaça decisiva."
    elif risk>other_risk and reply is not None:
        title="Vigila la defensa"
        if k in ("chess","shogi") and own.board[reply[1]]:
            detail="El rival pot capturar "+piece_name(k,own.board[reply[1]])+" amb "+ac.notation(k,reply)+"."
        elif k=="go":
            detail="El rival té una captura disponible a "+ac.notation(k,reply)+"."
        else:detail="El rival té una resposta forta: "+ac.notation(k,reply)+"."
    elif better_attack>attack and not good:
        title="Millora l'atac"
        detail="L'alternativa crea més pressió o guanya més material immediat."
    elif good:
        title="Bona jugada"
        detail=why_move(k,g,m,own)
    else:
        title="Jugada millorable" if gap>=ac.SCORE_SCALE[k]*.5 else "Jugada acceptable"
        detail="El motor prefereix una altra opció. Compara les dues posicions."
    advice=why_move(k,g,best,alternative)
    return {"before":g,"own":own,"best_board":alternative,"move":m,"best":best,
            "title":title,"detail":detail,"advice":advice,"reply":reply,"good":good,
            "number":own.move_count}

def adaptive_move(k,g,ranked,p):
    if not ranked:return None
    best,top=ranked[0]
    if top>=9000 and k!="go":return best
    focus=coach_focus(k,p)
    if focus=="balanced":return best
    # Stay near the engine's best result while choosing a style that tests
    # the weaker skill, rather than deliberately gifting a win.
    scale=ac.SCORE_SCALE[k]
    options=[(m,v) for m,v in ranked[:5] if top-v<=scale*.75]
    own=threat(k,g)
    def value(item):
        m,v=item
        attack,risk=features(k,g,m,own)
        style=attack if focus=="defense" else -risk
        return v/scale+style*.18
    return max(options,key=value)[0]

def start(app):
    if not ac.progress()["coach"]:return
    k=app._ac_kind
    app._ac_board=ac.fresh(k)
    app._ac_answer=None;app._ac_selected=None;app._ac_pending=[];app._ac_notice=""
    app._ac_rank=[];app._tr_notes=[]
    app._tr_lesson=None;app._tr_review=False;app._tr_review_best=False;app._tr_resume=False
    app._tr_before=copy.deepcopy(profile(k))
    app._tr_stage=adaptive_stage(app._tr_before)
    app._tr_challenge_notice=""
    app._tr_human=app._ac_board.turn
    # Alternate which side the player controls across completed sessions.
    if profile(k)["games"]%2:app._tr_human=flip(k,app._ac_board).turn
    app._tr_finished=False;app._tr_ready=time.monotonic()+.35
    app._tr_last=None;app.state="academy_training"
    if app._ac_board.turn==app._tr_human:prepare(app)

def prepare(app):
    g=app._ac_board
    app._ac_rank=[(m,0) for m in ac.legal(app._ac_kind,g)]
    app._ac_selected=None;app._ac_pending=[];app._ac_notice=""

def finish(app):
    if app._tr_finished:return
    g=app._ac_board;k=app._ac_kind;p=profile(k)
    if p["moves"]>app._tr_before["moves"]:
        from ratlla_replay import archive_game
        archive_game(k,g,app._tr_human,"coach","hard",persist=False)
        p["games"]+=1
        if g.winner:p["wins" if g.winner==app._tr_human else "losses"]+=1
        elif g.draw:p["draws"]+=1
        ac.A["write_save"]()
    app._tr_finished=True;app.state="academy_report"

def submit(app,m):
    g=app._ac_board;k=app._ac_kind
    if app.state!="academy_training" or g.winner or g.draw or g.turn!=app._tr_human:return
    if m not in ac.legal(k,g):return
    ranked=ac.rank(k,g,False,False,2)
    if ranked:
        review=lesson(k,copy.deepcopy(g),m,ranked)
        app._tr_lesson=review
        app._tr_review=True;app._tr_review_best=False;app._tr_resume=True
        profile(k)["last_lesson"]=(review["detail"]+" "+review["advice"])[:360]
    notes=observe(k,g,m,ranked,profile(k))
    app._tr_notes=[n for n in notes if n]
    if ranked:
        title=review["title"].lower()
        msg=(review["detail"]+" Prova "+ac.notation(k,review["best"])+".")[:180]
        if "defensa" in title:profile(k)["last_defense"]=msg
        elif "atac" in title:profile(k)["last_attack"]=msg
    ac.play(k,g,m);app._tr_last=m
    app._ac_selected=None;app._ac_pending=[];app._ac_rank=[];app._ac_notice=""
    ac.A["write_save"]()
    app._tr_ready=time.monotonic()+.4
    if (g.winner or g.draw) and not app._tr_review:finish(app)

def pass_turn(app):
    g=app._ac_board
    if app._ac_kind!="go" or g.turn!=app._tr_human or g.winner or g.draw:return
    p=profile("go");p["moves"]+=1
    if threat("go",flip("go",g)):
        p["defenses"]+=1;p["last_defense"]="Has passat amb grups amenaçats; revisa les llibertats."
    g.pass_move(g.turn)
    app._ac_rank=[];app._ac_selected=None;app._ac_pending=[]
    app._tr_last=None;app._tr_ready=time.monotonic()+.4
    ac.A["write_save"]()
    if g.winner or g.draw:finish(app)

def update_training(app):
    if app.state!="academy_training" or getattr(app,"_tr_review",False):return
    g=app._ac_board;k=app._ac_kind
    if g.winner or g.draw:finish(app);return
    if g.turn==app._tr_human:return
    if time.monotonic()<app._tr_ready:return
    ranked=ac.rank(k,g,True,False,getattr(app,"_tr_stage",2))
    m=adaptive_move(k,g,ranked,profile(k))
    if m is None:
        if k=="go":g.pass_move(g.turn);app._tr_last=None
        else:finish(app);return
    else:
        ac.play(k,g,m);app._tr_last=m
    if g.winner or g.draw:finish(app)
    else:prepare(app)

def wrapped(p,text,x,y,maxw=620,size=18,color=IVORY):
    # Use the painter font metrics so advice does not silently shrink.
    font=p.pg.font.SysFont("inter,arial,liberationsans,dejavusans",size)
    rows=[];line=""
    for word in text.split():
        trial=(line+" "+word).strip()
        if line and font.size(trial)[0]>maxw:rows.append(line);line=word
        else:line=trial
    if line:rows.append(line)
    for i,line in enumerate(rows[:3]):p.text(line,x,y+i*(size+5),size,color,maxw=maxw)
    return y+min(3,len(rows))*(size+5)

def meter(p,label,rec,success,total,x,y):
    val=percent(rec,success,total)
    ac.panel(p,(x,y,318,86),SIDE,GOLD)
    p.text(label,x+12,y+9,20,GOLD,"bold")
    p.text("Sense dades" if val is None else str(val)+"%",x+305,y+9,22,IVORY,"bold",align="right")
    p.rect((x+12,y+41,294,9),LINE)
    if val is not None:p.rect((x+12,y+41,round(294*val/100),9),ac.GREEN)
    p.text(str(rec[success])+" / "+str(rec[total])+" oportunitats",x+12,y+58,16,MUTED)

def draw_report(app,p,mouse,session=False):
    k=app._ac_kind;rec=profile(k);focus=coach_focus(k,rec)
    ac.base(p,"Informe de partida" if session else "Entrenador personal",LABELS[k]+" · Anàlisi de les teves decisions")
    if session:
        g=app._ac_board
        result="Victòria" if g.winner==app._tr_human else "Derrota" if g.winner else "Taules" if g.draw else "Entrenament finalitzat"
        p.text(result+" · "+str(rec["moves"]-app._tr_before["moves"])+" jugades analitzades",24,119,22,GOLD,"bold",maxw=652)
    else:
        for i,(game,r) in enumerate(zip(GAMES,TABS)):
            ac.btn(p,r,{"chess":"Escacs","c4":"4 en ratlla","morris":"3 en ratlla","go":"Go","shogi":"Shogi"}[game],mouse,True,game==k)
    p.text(str(rec["games"])+" partides · "+str(rec["moves"])+" jugades · "+str(rec["best"])+" òptimes · Nivell "+str(adaptive_stage(rec))+"/5",24,168,18,MUTED,maxw=652)
    meter(p,"ATAC",rec,"attack_good","attacks",24,204)
    meter(p,"DEFENSA",rec,"defense_good","defenses",358,204)
    advice=ADVICE[k]
    ac.panel(p,(24,307,652,155),SIDE,LINE)
    p.text("COM MILLORAR L'ATAC",36,317,20,GOLD,"bold")
    y=wrapped(p,advice[0][0]+" "+advice[0][1],36,347,624,18)
    if rec["last_attack"]:wrapped(p,rec["last_attack"],36,max(y+6,398),624,16,MUTED)
    ac.panel(p,(24,474,652,155),SIDE,LINE)
    p.text("COM MILLORAR LA DEFENSA",36,484,20,GOLD,"bold")
    y=wrapped(p,advice[1][0]+" "+advice[1][1],36,514,624,18)
    if rec["last_defense"]:wrapped(p,rec["last_defense"],36,max(y+6,565),624,16,MUTED)
    msg={"attack":"L'entrenador reforçarà la teva capacitat d'atac.","defense":"L'entrenador crearà més amenaces per entrenar la defensa.","balanced":"L'entrenador equilibrarà atac i defensa mentre aprèn."}[focus]
    if session:
        last=rec.get("last_lesson","")
        if last:p.text("Últim consell: "+last,24,641,17,MUTED,maxw=652)
        else:wrapped(p,msg,24,641,652,17,MUTED)
        ac.btn(p,REPORT_BACK,"Torna a l'entrenador",mouse)
        ac.btn(p,REPORT_PLAY,"Una altra partida",mouse,True,True)
    else:
        ac.btn(p,(24,646,210,42),"Entrenament",mouse,True,True)
        ac.btn(p,(245,646,210,42),"Repta els teus errors",mouse,True,True)
        ac.btn(p,(466,646,210,42),"Revisa partides",mouse,True,True)
        if getattr(app,"_tr_challenge_notice",""):
            p.text(app._tr_challenge_notice,24,630,13,MUTED,maxw=652)
        ac.btn(p,BACK,"Acadèmia",mouse)
        p.text({"attack":"Prioritat: atac","defense":"Prioritat: defensa","balanced":"Perfil en aprenentatge"}[focus],670,704,18,MUTED,align="right")

def draw_lesson(app,p,mouse):
    k=app._ac_kind;L=app._tr_lesson
    best=app._tr_review_best
    ac.base(p,"Consell de l'entrenador",LABELS[k]+" · Jugada "+str(L["number"])+" · Revisa abans de continuar")
    ac.board(p,k,L["best_board"] if best else L["own"],*ac.ROUND_BOARD)
    move=L["best"] if best else L["move"]
    dest=move if k in ("c4","go") else move[1]
    color=GOLD if best else ac.GREEN if L["good"] else ac.RED
    if k not in ("c4","go") and move[0] is not None and move[0]>=0:
        ac.mark_point(p,k,move[0],color)
        p.line(ac.board_point(k,move[0]),ac.board_point(k,dest),color,3)
    ac.mark_point(p,k,dest,color)
    if not best and L["reply"] is not None:
        reply=L["reply"];d=reply if k in ("go","c4") else reply[1]
        ac.mark_point(p,k,d,ac.RED)
    ac.panel(p,(458,133,218,429),SIDE,GOLD)
    p.text("ANÀLISI",467,148,21,GOLD,"bold")
    p.text("La teva jugada",467,198,19,MUTED)
    p.text(ac.notation(k,L["move"]),467,226,22,IVORY,"bold",maxw=200)
    p.text("Recomanada",467,269,19,MUTED)
    p.text(ac.notation(k,L["best"]),467,297,22,GOLD,"bold",maxw=200)
    if L["reply"] is not None:
        p.text("Possible resposta",467,342,17,MUTED,maxw=200)
        p.text(ac.notation(k,L["reply"]),467,368,20,ac.RED,maxw=200)
    p.text("Alternativa" if best else "La teva posició",467,494,19,GOLD if best else IVORY,"bold",maxw=200)
    ac.panel(p,(24,571,652,112),SIDE,LINE)
    p.text(L["title"],36,577,23,ac.GREEN if L["good"] else GOLD,"bold",maxw=624)
    wrapped(p,L["advice"] if best else L["detail"],36,610,624,20)
    if not best:p.text("Prem Millor jugada per veure com millorar.",36,660,16,MUTED,maxw=624)
    ac.btn(p,REVIEW_OWN,"La teva jugada",mouse,True,not best)
    ac.btn(p,REVIEW_BEST,"Millor jugada",mouse,True,best)
    ac.btn(p,REVIEW_END,"Informe",mouse)
    ac.btn(p,REVIEW_NEXT,"Continua",mouse,True,True)

def close_lesson(app):
    app._tr_review=False
    app._tr_resume=False
    app._tr_ready=time.monotonic()+.3
    if app._ac_board.winner or app._ac_board.draw:finish(app)

def draw_training(app):
    p=ac.painter();mouse=ac.A["mouse_pos"]()
    if app.state!="academy_training":
        draw_report(app,p,mouse,app.state=="academy_report");return
    if getattr(app,"_tr_review",False) and app._tr_lesson:
        draw_lesson(app,p,mouse);return
    k=app._ac_kind;g=app._ac_board
    human=g.turn==app._tr_human
    ac.base(p,LABELS[k]+" · Entrenador","Partida d'entrenament · aprèn dels teus moviments")
    ac.board(p,k,g,*ac.ROUND_BOARD)
    ac.panel(p,(458,133,218,429),SIDE,GOLD)
    # Display the player's actual color even during the opponent's turn.
    if k=="c4":name,color=("Vermelles",(195,94,71)) if app._tr_human==1 else ("Daurades",GOLD)
    elif app._tr_human=="W":name,color="Blanques",IVORY
    else:name,color="Negres",(51,85,96) if k=="morris" else (25,32,36) if k=="go" else (41,52,55)
    p.text("EL TEU COLOR",567,147,19,GOLD,"bold",align="center")
    p.circle((567,207),22,color,GOLD,2)
    p.text(name.upper(),567,239,28,IVORY,"bold",align="center",maxw=200)
    p.text("El teu torn" if human else "Torn de l'entrenador",567,270,18,ac.GREEN if human else GOLD,"bold",align="center",maxw=200)
    pending=getattr(app,"_ac_pending",[])
    if human:
        lines=("Tria la promoció","de la peça.") if pending else ac.instruction(app)
        for i,line in enumerate(lines):p.text(line,467,300+i*25,19,IVORY,maxw=200)
        if pending:
            for m,r in ac.promotion_rows(app):
                label=("Promociona" if m[2] else "No promocionis") if k=="shogi" else {2:"Cavall",3:"Alfil",4:"Torre",5:"Reina"}.get(m[2],str(m[2]))
                ac.btn(p,r,label,mouse)
        else:
            hands=ac.hand_rows(app)
            if hands:p.text("Peces a la mà",467,350,18,GOLD,"bold")
            for source,r in hands:
                ac.btn(p,r,ac.A["SH_NAMES"][-source]+" ×"+str(g.hands[g.side][-source]),mouse,True,source==app._ac_selected)
            if app._ac_selected is not None:ac.mark_point(p,k,app._ac_selected,GOLD)
            if app._ac_notice:p.text(app._ac_notice,467,350,16,ac.RED,maxw=200)
    else:p.text("Analitza la posició...",467,307,18,MUTED,maxw=200)
    m=app._tr_last
    if m is not None:
        dest=m if k in ("go","c4") else m[1]
        ac.mark_point(p,k,dest,MUTED)
    ac.panel(p,(24,571,652,112),SIDE,LINE)
    p.text("OBSERVACIONS DE L'ENTRENADOR",36,582,19,GOLD,"bold")
    p.text(str(g.move_count)+" jugades",664,582,17,MUTED,align="right")
    if app._tr_lesson:
        wrapped(p,app._tr_lesson["advice"],36,614,624,19)
    else:
        wrapped(p,ADVICE[k][0][0]+" "+ADVICE[k][1][0],36,614,624,19)
    ac.btn(p,BACK,"Acaba i analitza",mouse)
    if k=="go":ac.btn(p,PASS,"Passa",mouse,human and not pending)
    ac.btn(p,REVIEW_LAST,"Revisa l'última jugada",mouse,bool(app._tr_lesson),True)

def process_training(app,events):
    pg=ac.A["pygame"]
    for e in events:
        if e.type==pg.QUIT:app.running=False;return
        if e.type==pg.KEYDOWN and e.key in (pg.K_ESCAPE,pg.K_m):
            if app.state=="academy_training":finish(app)
            elif app.state=="academy_report":app.state="academy_coach"
            else:app.state="academy"
            return
        if e.type!=pg.MOUSEBUTTONDOWN or e.button!=1:continue
        pos=e.pos
        if app.state=="academy_coach":
            if contains(BACK,pos):app.state="academy";return
            for k,r in zip(GAMES,TABS):
                if contains(r,pos):app._ac_kind=k;app._tr_challenge_notice="";return
            if contains((24,646,210,42),pos):start(app);return
            if contains((245,646,210,42),pos):personal_challenge(app);return
            if contains((466,646,210,42),pos):
                from ratlla_replay import open_library
                open_library(app);return
        elif app.state=="academy_report":
            if contains(REPORT_BACK,pos):app.state="academy_coach";return
            if contains(REPORT_PLAY,pos):start(app);return
        elif app.state=="academy_training":
            if getattr(app,"_tr_review",False):
                if contains(REVIEW_OWN,pos):app._tr_review_best=False;return
                if contains(REVIEW_BEST,pos):app._tr_review_best=True;return
                if contains(REVIEW_END,pos):finish(app);return
                if contains(REVIEW_NEXT,pos):close_lesson(app);return
                continue
            if contains(BACK,pos):finish(app);return
            if contains(REVIEW_LAST,pos):
                if app._tr_lesson:app._tr_review=True;app._tr_review_best=False
                return
            if app._ac_board.turn!=app._tr_human:continue
            if contains(PASS,pos) and app._ac_kind=="go" and not app._ac_pending:pass_turn(app);return
            if app._ac_pending:
                for m,r in ac.promotion_rows(app):
                    if contains(r,pos):submit(app,m);return
                continue
            for source,r in ac.hand_rows(app):
                if contains(r,pos):ac.select_source(app,source);return
            ac.choose_point(app,ac.board_hit(app._ac_kind,pos),submit);return
