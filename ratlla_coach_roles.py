"""FASE 4: four local training roles with evidence-based focus and follow-up."""
import time
from datetime import datetime

ROLES=("observer","instructor","coach","advanced")
LABELS={"observer":"Observador","instructor":"Instructor","coach":"Entrenador","advanced":"Rival avançat"}
DESC={
 "observer":"Partida sense interrupcions ni consells. Informe quan acabis.",
 "instructor":"Explicació i comparació de jugades després de cada moviment analitzat.",
 "coach":"Prioritza el concepte pendent i planteja reptes ajustats al teu perfil.",
 "advanced":"Rival amb cerca més profunda, sense pistes ni revisió durant la partida."
}
N=None
SELECT="academy_coach_roles"
REVIEW="academy_coach_followup"
ROLE_RECTS=[(24,153+i*103,652,93) for i in range(4)]
BACK=(24,695,205,40)
START=(350,695,326,40)
REPORT=(24,641,652,42)
PREV=(24,646,180,39)
NEXT=(496,646,180,39)
SWAP=(222,646,256,39)

def count(v):return max(0,min(10000000,v)) if type(v) is int else 0
def normalize(raw):
    raw=raw if isinstance(raw,dict) else {}
    selected=raw.get("selected")
    out={"selected":selected if selected in ROLES else "instructor","games":{}}
    games=raw.get("games",{})
    if isinstance(games,dict):
        import ratlla_strategy_profile as sp
        for k,concepts in sp.CONCEPTS.items():
            entry=games.get(k,{})
            if not isinstance(entry,dict):continue
            recs=[]
            history=entry.get("history",[])
            if isinstance(history,list):
                for r in history[-30:]:
                    if not isinstance(r,dict) or r.get("role") not in ROLES:continue
                    focus=r.get("focus")
                    recs.append({"role":r["role"],"focus":focus if focus in concepts else None,"date":str(r.get("date",""))[:32],"moves":count(r.get("moves")),"good":count(r.get("good")),"issue":count(r.get("issue")),"observed":count(r.get("observed"))})
            out["games"][k]={"history":recs}
    return out

def store():
    import ratlla_academy as ac
    p=ac.progress()
    if "coach_roles" not in p:p["coach_roles"]=normalize({})
    return p["coach_roles"]

def select_focus(k,data,training):
    import ratlla_strategy_profile as sp
    # Prefer demonstrated recurring mistakes, not speculative metrics.
    r=sp.report(k,data)
    if r["frequent"]:return r["frequent"][0]
    # The existing training engine has heuristic attack/defence measures.
    # Require at least two opportunities before using that source.
    from ratlla_training import weak
    f=weak(training)
    if f=="defense":
        return {"morris":"block","c4":"block","chess":"king","go":"liberties","shogi":"king"}.get(k)
    if f=="attack":
        return {"morris":"win","c4":"fork","chess":"tactic","go":"capture","shogi":"drop"}.get(k)
    return None

def current_data(k):
    import ratlla_strategy_profile as sp
    return sp.data_for(k)
def begin(app,k):
    import ratlla_training as tr
    role=getattr(app,"_tr_selected_role","instructor")
    app._tr_role=role if role in ROLES else "instructor"
    app._tr_focus=select_focus(k,current_data(k),tr.profile(k))
    app._tr_role_reviews=[]
    app._tr_role_events={"good":0,"issue":0,"observed":0}
    app._tr_role_moves=0
    app._tr_role_recorded=False
def role(app):return getattr(app,"_tr_role","instructor")
def title(app):return LABELS[role(app)]
def subtitle(app):
    return {"observer":"Sense ajuda durant la partida · informe final","instructor":"Explicacions després de les jugades","coach":"Reptes adaptats a les teves necessitats","advanced":"Cerca més profunda · sense ajuda en directe"}[role(app)]
def live_review(app):
    return role(app) in ("instructor","coach") and bool(getattr(app,"_tr_lesson",None))
def review_now(app,review):
    if role(app)=="instructor":return True
    if role(app)=="coach":return not review["good"]
    return False
def live_note(app,k):
    import ratlla_training as tr
    import ratlla_strategy_profile as sp
    if role(app) in ("observer","advanced"):return "Sense consells en directe. Les decisions es revisen a l'informe final."
    if role(app)=="coach" and getattr(app,"_tr_focus",None):
        return sp.PRACTICE[app._tr_focus]
    if getattr(app,"_tr_lesson",None):return app._tr_lesson["advice"]
    return tr.ADVICE[k][0][0]+" "+tr.ADVICE[k][1][0]
def snapshot(g):
    import ratlla_observer as obs
    return obs.lean(g)
def track(app,k,b,g,m):
    import ratlla_observer as obs
    app._tr_role_moves+=1
    try:
        for concept,status,note in obs.board_events(k,b,g,m):
            if concept==app._tr_focus:app._tr_role_events[status]+=1
    except (ValueError,TypeError,KeyError,AttributeError,IndexError) as exc:
        print("Perfil del rol:",type(exc).__name__)
def remember(app,review):
    # Limit memory to a few meaningful real decisions; never store the live board.
    rows=app._tr_role_reviews
    if len(rows)<12:rows.append(review)
    elif not review["good"]:
        idx=next((i for i,r in enumerate(rows) if r["good"]),0)
        rows.pop(idx);rows.append(review)
def finish(app):
    if getattr(app,"_tr_role_recorded",False):return
    app._tr_role_recorded=True
    if not getattr(app,"_tr_role_moves",0):return
    rec=store()["games"].setdefault(app._ac_kind,{"history":[]})
    entry={"role":role(app),"focus":app._tr_focus,"date":datetime.now().isoformat(timespec="seconds"),"moves":app._tr_role_moves,**app._tr_role_events}
    rec["history"].append(entry);rec["history"][:]=rec["history"][-30:]
    N["write_save"]()
def prior_result(k,focus,exclude_latest=False):
    if not focus:return None
    h=store()["games"].get(k,{}).get("history",[])
    if exclude_latest:h=h[:-1]
    matches=[r for r in h if r["focus"]==focus and r["good"]+r["issue"]>0]
    return matches[-1] if matches else None
def rank_opponent(app,k,g):
    import ratlla_academy as ac
    r=role(app)
    return ac.rank(k,g,True,r=="advanced",3 if r=="advanced" else 2)
def choose(app,k,g,ranked,p):
    import ratlla_academy as ac
    import ratlla_training as tr
    if not ranked:return None
    best,top=ranked[0]
    if role(app)!="coach":return best
    focus=getattr(app,"_tr_focus",None)
    if not focus:return tr.adaptive_move(k,g,ranked,p)
    if k!="go" and top>=9000:return best
    scale=ac.SCORE_SCALE[k]
    # Same completed search depth, preserve forced wins; do not allow a
    # demonstrably immediate loss if the best option is safe.
    candidates=[(m,v) for m,v in ranked[:5] if top-v<=scale*.50]
    base_gain,base_risk=tr.features(k,g,best)
    defensive=focus in ("block","king","liberties","flag")
    def score(item):
        m,v=item
        gain,risk=tr.features(k,g,m)
        if k in ("morris","c4") and base_risk<6 and risk>=6:return -float("inf")
        # Present threats for defensive training; preserve safe pressure for attack.
        style=gain if defensive else -risk
        return v/scale+style*.22
    return max(candidates,key=score)[0] if candidates else best
def open_roles(app):
    app._tr_selected_role=store()["selected"];app.state=SELECT
def start_role(app):
    import ratlla_training as tr
    store()["selected"]=app._tr_selected_role;N["write_save"]();tr.start(app)
def open_review(app):
    app._cr_index=0;app._cr_alt=False;app.state=REVIEW
def report_controls(app,p,mouse):
    import ratlla_academy as ac
    ac.btn(p,REPORT,"Revisa decisions i consells anteriors",mouse,bool(getattr(app,"_tr_role_reviews",[])) or bool(getattr(app,"_tr_role_moves",0)),True)
def draw_roles(app):
    import ratlla_academy as ac
    import ratlla_observer as obs
    import ratlla_training as tr
    N["select_screen"](False);p=ac.painter();mouse=N["mouse_pos"]()
    k=app._ac_kind;focus=select_focus(k,current_data(k),tr.profile(k))
    ac.base(p,"Tria l'entrenador",ac.LABELS[k]+" · Quatre maneres d'aprendre")
    p.text("Prioritat suggerida: "+(obs.LABELS[focus] if focus else "Sense dades suficients · equilibrada"),24,117,18,ac.GOLD,maxw=650)
    for r,rect in zip(ROLES,ROLE_RECTS):
        x,y,w,h=rect;active=app._tr_selected_role==r
        ac.panel(p,rect,ac.ACTIVE if active else ac.SIDE,ac.GOLD if active else ac.LINE)
        p.text(LABELS[r],x+13,y+10,23,ac.GOLD if active else ac.IVORY,"bold")
        tr.wrapped(p,DESC[r],x+13,y+42,w-30,16,ac.MUTED)
        p.text("Seleccionat" if active else "",x+w-15,y+13,14,ac.GOLD,align="right")
    p.text("Només entrenaments locals. Les recomanacions no són una garantia.",24,590,15,ac.MUTED,maxw=652)
    ac.btn(p,BACK,"Entrenador",mouse)
    ac.btn(p,START,"Comença",mouse,True,True)
def draw_review(app):
    import ratlla_academy as ac
    import ratlla_observer as obs
    import ratlla_training as tr
    N["select_screen"](False);p=ac.painter();mouse=N["mouse_pos"]()
    k=app._ac_kind;focus=getattr(app,"_tr_focus",None);rows=app._tr_role_reviews
    ac.base(p,"Revisió de l'entrenament",LABELS[role(app)]+" · "+(obs.LABELS[focus] if focus else "Sense prioritat demostrada"))
    cur=app._tr_role_events;old=prior_result(k,focus,True)
    p.text("Prioritat d'aquesta sessió: "+f'{cur["good"]} encerts / {cur["good"]+cur["issue"]} casos demostrats',24,116,16,ac.GOLD,maxw=652)
    if old:p.text(f'Sessió anterior del mateix concepte: {old["good"]}/{old["good"]+old["issue"]}. No garanteix una tendència.',24,142,14,ac.MUTED,maxw=652)
    else:p.text("Encara no hi ha una sessió anterior comparable.",24,142,14,ac.MUTED,maxw=652)
    if rows:
        L=rows[app._cr_index];alt=app._cr_alt;board=L["best_board"] if alt else L["own"]
        ac.board(p,k,board,28,180,375)
        ac.panel(p,(422,180,254,375),ac.SIDE,ac.LINE)
        p.text("Jugada "+str(L["number"]),435,193,20,ac.GOLD)
        p.text("Teva: "+ac.notation(k,L["move"]),435,227,17,ac.IVORY,maxw=227)
        p.text("Alternativa: "+ac.notation(k,L["best"]),435,252,16,ac.GOLD,maxw=227)
        tr.wrapped(p,L["advice"] if alt else L["detail"],435,286,225,17,ac.IVORY)
        p.text("Valoració aproximada del motor.",435,520,13,ac.MUTED,maxw=227)
        p.text(f'{app._cr_index+1}/{len(rows)} decisions revisables',24,595,17,ac.MUTED)
        ac.btn(p,PREV,"Anterior",mouse,app._cr_index>0)
        ac.btn(p,SWAP,"La meva jugada" if alt else "Veure alternativa",mouse,True,True)
        ac.btn(p,NEXT,"Següent",mouse,app._cr_index+1<len(rows))
    else:p.text("No hi ha jugades recuperables per comparar.",24,310,20,ac.MUTED,maxw=652)
    ac.btn(p,BACK,"Informe",mouse)
def install(namespace):
    global N
    N=namespace
    from ratlla_home import contains
    import ratlla_academy as ac
    App=N["App"];pg=N["pygame"]
    oldp,oldd,oldu=App.process,App.draw,App.update
    def process(app,events):
        if app.state not in (SELECT,REVIEW):
            if app.state=="academy_report":
                for e in events:
                    if e.type==pg.MOUSEBUTTONDOWN and e.button==1 and contains(REPORT,e.pos) and (getattr(app,"_tr_role_reviews",[]) or getattr(app,"_tr_role_moves",0)):
                        open_review(app);return
            return oldp(app,events)
        for e in events:
            if e.type==pg.QUIT:app.running=False;return
            if e.type==pg.KEYDOWN and e.key in (pg.K_ESCAPE,pg.K_m):
                app.state="academy_coach" if app.state==SELECT else "academy_report";return
            if e.type!=pg.MOUSEBUTTONDOWN or e.button!=1:continue
            pos=e.pos
            if contains(BACK,pos):app.state="academy_coach" if app.state==SELECT else "academy_report";return
            if app.state==SELECT:
                for r,rect in zip(ROLES,ROLE_RECTS):
                    if contains(rect,pos):app._tr_selected_role=r;return
                if contains(START,pos) and ac.progress()["coach"]:start_role(app);return
            else:
                if contains(PREV,pos):app._cr_index=max(0,app._cr_index-1);app._cr_alt=False;return
                if contains(NEXT,pos):app._cr_index=min(max(0,len(app._tr_role_reviews)-1),app._cr_index+1);app._cr_alt=False;return
                if contains(SWAP,pos):app._cr_alt=not app._cr_alt;return
    def draw(app):
        if app.state==SELECT:return draw_roles(app)
        if app.state==REVIEW:return draw_review(app)
        return oldd(app)
    def update(app):
        if app.state in (SELECT,REVIEW):return
        return oldu(app)
    App.process=process;App.draw=draw;App.update=update
