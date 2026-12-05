"""FASE 2: perfil estratègic local, derivat exclusivament de partides observades."""
from datetime import datetime

# Limits keep the existing localStorage format manageable. Totals remain lifetime totals.
MAX_HISTORY=40
MAX_EXAMPLES=8
MIN_GAMES=5
MIN_PROOFS=10
CONCEPTS={
 "morris":("win","block","fork","plan"),
 "c4":("win","block","fork","centre","direction"),
 "chess":("mate","tactic","develop","king","centre","endgame"),
 "go":("connect","liberties","capture","territory"),
 "shogi":("mate","king","coord","drop","promotion","tactic"),
 "stratego":("info","flag","scout","exchange","unknown"),
 "dino":("jump","anticipation","collision"),
 "mines":("deduction","risk","mark")
}
PRACTICE={
 "win":"Busca una victòria en una jugada abans de moure.",
 "block":"Enumera les victòries immediates del rival i prova defenses legals.",
 "fork":"Practica posicions amb dues amenaces i comprova les respostes rivals.",
 "plan":"Prepara línies sense perdre opcions defensives.",
 "centre":"Compara opcions centrals amb alternatives de la mateixa posició.",
 "direction":"Identifica amenaces verticals, horitzontals i diagonals.",
 "tactic":"Revisa captures, rèpliques i intercanvis abans de decidir.",
 "develop":"Practica obertures i activa les peces sense perdre material.",
 "king":"Comprova la seguretat del rei abans de cada jugada.",
 "mate":"Resol posicions de mat en una jugada.",
 "endgame":"Practica finals amb poc material i compara plans.",
 "connect":"Busca connexions entre grups febles.",
 "liberties":"Compta llibertats i practica el rescat de grups en atari.",
 "capture":"Compara les captures amb la defensa dels grups propis.",
 "territory":"Compara àrea provisional i grups que encara no estan segurs.",
 "drop":"Explora opcions de reintroducció de peces.",
 "promotion":"Compara una promoció amb la variant sense promocionar.",
 "coord":"Revisa la proximitat i la cobertura real de les peces.",
 "info":"Recorda quines peces s'han mogut o revelat.",
 "flag":"Revisa les vies d'accés a la bandera pròpia.",
 "scout":"Practica l'obtenció d'informació amb exploradors.",
 "exchange":"Compara intercanvis amb rangs coneguts.",
 "unknown":"Valora alternatives sense suposar identitats amagades.",
 "jump":"Practica salts quan el personatge pot executar-los.",
 "anticipation":"Observa la distància i velocitat abans de saltar.",
 "collision":"Revisa quin obstacle es repeteix al final de les curses.",
 "deduction":"Resol caselles segures usant només números oberts.",
 "risk":"Separa deduccions segures de decisions sense certesa.",
 "mark":"Marca mines deduïdes; no confonguis sospites amb proves."
}
def number(value):
    return min(10000000,max(0,value)) if type(value) is int else 0

def clean_counts(raw):
    raw=raw if isinstance(raw,dict) else {}
    return {s:number(raw.get(s)) for s in ("good","issue","observed")}

def normalize_history(k,raw):
    if not isinstance(raw,list):return []
    out=[]
    for r in raw[-MAX_HISTORY:]:
        if not isinstance(r,dict):continue
        date=r.get("date","")
        if not isinstance(date,str) or not date:continue
        counts=r.get("counts",{})
        if not isinstance(counts,dict):continue
        counts={n:clean_counts(v) for n,v in counts.items() if n in CONCEPTS.get(k,()) and isinstance(v,dict)}
        examples=[]
        source=r.get("examples",[])
        if isinstance(source,list):
            for e in source[:MAX_EXAMPLES]:
                if not isinstance(e,dict) or e.get("concept") not in CONCEPTS.get(k,()) or e.get("status") not in ("good","issue","observed"):continue
                note=e.get("note","");move=e.get("move","")
                examples.append({"concept":e["concept"],"status":e["status"],"number":number(e.get("number")) if e.get("number") is not None else None,"note":note[:180] if isinstance(note,str) else "","move":move[:80] if isinstance(move,str) else ""})
        out.append({"date":date[:32],"counts":counts,"examples":examples,"decisions":number(r.get("decisions"))})
    return out

def record_session(data,k,rows,date=None):
    counts={};examples=[];decisions=0
    for row in rows:
        if not isinstance(row,(list,tuple)) or len(row)<2:continue
        if not row[1]:continue
        decisions+=1
        for n,status,note in row[1]:
            if n not in CONCEPTS[k] or status not in ("good","issue","observed"):continue
            c=counts.setdefault(n,clean_counts({}));c[status]+=1
            examples.append({"concept":n,"status":status,"number":row[0],"note":note,"move":row[2] if len(row)>2 else ""})
    # Prioritize proven mistakes, then successful decisions, with one example per concept first.
    examples.sort(key=lambda e:{"issue":0,"good":1,"observed":2}[e["status"]])
    selected=[];seen=set()
    for e in examples:
        if e["concept"] not in seen:selected.append(e);seen.add(e["concept"])
    selected=(selected+[e for e in examples if e not in selected])[:MAX_EXAMPLES]
    history=data.setdefault("history",[])
    entry={"date":date or datetime.now().isoformat(timespec="seconds"),"counts":counts,"examples":selected,"decisions":decisions}
    history[:]=normalize_history(k,history+[entry])

def evidence(metric):
    m=clean_counts(metric);return m["good"]+m["issue"]

def rate(metric):
    m=clean_counts(metric);n=m["good"]+m["issue"]
    return m["good"]/n if n else None

def concept_state(data,name):
    m=data.get("metrics",{}).get(name,{})
    n=evidence(m);r=rate(m);games=number(data.get("games"))
    if n>=MIN_PROOFS and games>=MIN_GAMES:
        return "consolidat" if r>=.8 else "practicar" if r<.6 else "en progres"
    if n and number(m.get("issue"))>=2:return "practicar"
    if n or number(m.get("observed")):return "provisional"
    return "sense dades"

def report(k,data):
    metrics=data.get("metrics",{})
    concepts=CONCEPTS[k]
    strength=sorted((n for n in concepts if concept_state(data,n)=="consolidat"),key=lambda n:(-rate(metrics[n]),-evidence(metrics[n]),n))
    weakness=sorted((n for n in concepts if concept_state(data,n)=="practicar"),key=lambda n:(-number(metrics[n].get("issue")),rate(metrics[n]),n))
    frequent=sorted((n for n in concepts if number(metrics.get(n,{}).get("issue"))),key=lambda n:(-number(metrics[n]["issue"]),n))
    pending=[n for n in concepts if concept_state(data,n)!="consolidat"]
    recommendations=(weakness+[n for n in frequent if n not in weakness]+[n for n in pending if n not in weakness and n not in frequent])[:3]
    return {"strength":strength,"weakness":weakness,"frequent":frequent,"pending":pending,"recommendations":recommendations,
            "provisional":number(data.get("games"))<MIN_GAMES or not any(evidence(metrics.get(n,{}))>=MIN_PROOFS for n in concepts)}

def evolution(data):
    # Compare consecutive non-overlapping windows of up to five sessions.
    # Older totals without dated evidence cannot be assigned invented dates.
    h=data.get("history",[])
    def aggregate(rows):
        totals=clean_counts({})
        for r in rows:
            for v in r["counts"].values():
                for s in totals:totals[s]+=v[s]
        return totals
    recent=h[-5:];previous=h[-10:-5]
    return [(len(previous),aggregate(previous)),(len(recent),aggregate(recent))]

N=None
BACK=(24,695,205,40)
DETAIL=(235,695,441,40)
NAV=[(24+i*165,207,155,38) for i in range(4)]
VIEWS=("Resum","Conceptes","Evolució","Exemples")
PREV=(24,647,150,38);NEXT=(526,647,150,38)

def data_for(k):
    import ratlla_academy as ac
    from ratlla_observer import normalize
    progress=ac.progress()
    if "observations" not in progress:progress["observations"]=normalize({})
    return progress["observations"][k]

def open_profile(app,k):
    app._sp_kind=k;app._sp_view=0;app._sp_page=0;app.state="academy_strategy_profile"

def draw(app):
    import ratlla_academy as ac
    import ratlla_observer as obs
    from ratlla_training import wrapped
    N["select_screen"](False);p=ac.painter();mouse=N["mouse_pos"]()
    k=app._sp_kind;data=data_for(k);r=report(k,data)
    ac.base(p,"Perfil estratègic","Les teves decisions · "+obs.TITLES[obs.KINDS.index(k)])
    for key,title,rect in zip(obs.KINDS,obs.TITLES,obs.TABS):ac.btn(p,rect,title,mouse,True,key==k)
    for i,rect in enumerate(NAV):ac.btn(p,rect,VIEWS[i],mouse,True,app._sp_view==i)
    p.text(f'{data["games"]} partides observades · '+("Perfil provisional" if r["provisional"] else "Evidència disponible"),24,257,17,ac.GOLD,maxw=650)
    view=app._sp_view;page=app._sp_page;pages=1
    if view==0:
        sections=[("FORTALESES CONSOLIDADES",r["strength"],"Encara no hi ha prou evidència."),
                  ("DEBILITATS / ERRORS FREQÜENTS",r["frequent"],"No hi ha errors demostrats registrats.")]
        for i,(title,items,empty) in enumerate(sections):
            y=291+i*85;ac.panel(p,(24,y,652,77),ac.SIDE,ac.LINE)
            p.text(title,36,y+8,15,ac.GOLD,"bold")
            msg=" · ".join(obs.LABELS[n]+(f' ({data["metrics"][n]["issue"]})' if i else "") for n in items[:3]) if items else empty
            wrapped(p,msg,36,y+30,625,16,ac.IVORY)
        ac.panel(p,(24,461,652,179),ac.SIDE,ac.LINE)
        p.text("PRÀCTICA RECOMANADA",36,471,17,ac.GOLD,"bold")
        if not data["games"]:p.text("Propostes inicials, encara no personalitzades.",36,496,14,ac.MUTED,maxw=625)
        else:p.text("Prioritza errors demostrats; la resta són conceptes pendents.",36,496,14,ac.MUTED,maxw=625)
        for i,n in enumerate(r["recommendations"]):
            p.text(PRACTICE[n],36,523+i*32,15,ac.IVORY,maxw=625)
    elif view==1:
        items=CONCEPTS[k];pages=max(1,(len(items)+3)//4);page=min(page,pages-1)
        for i,n in enumerate(items[page*4:page*4+4]):
            y=289+i*85;m=clean_counts(data["metrics"].get(n));state=concept_state(data,n)
            ac.panel(p,(24,y,652,77),ac.SIDE,ac.LINE)
            p.text(obs.LABELS[n],36,y+7,18,ac.IVORY,"bold",maxw=410)
            p.text(state.replace("en progres","en progrés").replace("consolidat","consolidat*"),663,y+9,14,ac.GREEN if state=="consolidat" else ac.GOLD,align="right")
            ratio=rate(m);v=f"{m['good']}/{evidence(m)} encerts demostrats" if ratio is not None else "Sense avaluació demostrable"
            p.text(v+f" · {m['observed']} observacions",36,y+35,15,ac.MUTED,maxw=625)
            if ratio is not None:
                p.rect((36,y+58,625,6),ac.LINE);p.rect((36,y+58,round(625*ratio),6),ac.GREEN)
        p.text("* Criteri local: 5 partides, 10 casos demostrats i 80% d'encerts.",24,631,12,ac.MUTED,maxw=652)
    elif view==2:
        windows=evolution(data)
        for i,(count,m) in enumerate(windows):
            y=290+i*116
            ac.panel(p,(24,y,652,106),ac.SIDE,ac.LINE)
            p.text(("Finestra anterior" if i==0 else "Finestra recent")+f" · {count} partides",36,y+10,19,ac.GOLD)
            n=evidence(m);ratio=rate(m)
            p.text(f"{m['good']} encerts · {m['issue']} errors · {m['observed']} observacions",36,y+39,15,ac.IVORY,maxw=620)
            if n:
                p.rect((36,y+67,625,12),ac.LINE);p.rect((36,y+67,round(625*ratio),12),ac.GREEN)
                p.text(f"{m['good']}/{n} casos demostrats",36,y+82,13,ac.MUTED)
            else:p.text("Sense casos demostrats per comparar.",36,y+68,15,ac.MUTED)
        p.text("Finestres de fins a cinc partides, sense solapament.",24,535,16,ac.IVORY,maxw=652)
        p.text("La dificultat i les oportunitats poden variar entre partides.",24,562,14,ac.MUTED,maxw=652)
        p.text(f"{len(data.get('history',[]))} partides amb registre cronològic.",24,595,15,ac.GOLD,maxw=652)
    else:
        entries=[(row["date"],e) for row in reversed(data.get("history",[])) for e in row["examples"]]
        pages=max(1,(len(entries)+2)//3);page=min(page,pages-1)
        if not entries:p.text("Completa partides per veure exemples reals.",24,309,20,ac.MUTED,maxw=650)
        for i,(date,e) in enumerate(entries[page*3:page*3+3]):
            y=289+i*113;ac.panel(p,(24,y,652,105),ac.SIDE,ac.LINE)
            label={"good":"Encert","issue":"Error","observed":"Observació"}[e["status"]]
            p.text(obs.LABELS[e["concept"]]+" · "+label,36,y+7,18,ac.GOLD,maxw=625)
            extra=(f" · Jugada {e['number']}" if e["number"] is not None else "")+(" · "+e["move"] if e["move"] else "")
            p.text(date[:16].replace("T"," ")+extra,36,y+30,13,ac.MUTED,maxw=625)
            wrapped(p,e["note"],36,y+52,625,16,ac.IVORY)
    app._sp_page=page;app._sp_pages=pages
    if pages>1:
        ac.btn(p,PREV,"Anterior",mouse,page>0);ac.btn(p,NEXT,"Següent",mouse,page+1<pages)
        p.text(f"{page+1}/{pages}",350,654,16,ac.MUTED,align="center")
    ac.btn(p,BACK,"Observador",mouse)
    p.text("Dades locals · sense puntuacions inventades",670,708,13,ac.MUTED,align="right")

def install(namespace):
    global N
    N=namespace
    import ratlla_academy as ac
    import ratlla_observer as obs
    from ratlla_home import contains
    App=N["App"];pg=N["pygame"]
    oldp,oldd,oldu=App.process,App.draw,App.update
    def process(app,events):
        if app.state=="academy_strategy_profile":
            for e in events:
                if e.type==pg.QUIT:app.running=False;return
                if e.type==pg.KEYDOWN and e.key in (pg.K_ESCAPE,pg.K_m):
                    app._obs_kind=app._sp_kind;app.state="academy_observer";return
                if e.type!=pg.MOUSEBUTTONDOWN or e.button!=1:continue
                if contains(BACK,e.pos):app._obs_kind=app._sp_kind;app.state="academy_observer";return
                for k,rect in zip(obs.KINDS,obs.TABS):
                    if contains(rect,e.pos):app._sp_kind=k;app._sp_page=0;return
                for i,rect in enumerate(NAV):
                    if contains(rect,e.pos):app._sp_view=i;app._sp_page=0;return
                if contains(PREV,e.pos):app._sp_page=max(0,app._sp_page-1)
                if contains(NEXT,e.pos):app._sp_page=min(max(0,getattr(app,"_sp_pages",1)-1),app._sp_page+1)
            return
        if app.state=="academy_observer" and ac.progress()["coach"]:
            for e in events:
                if e.type==pg.MOUSEBUTTONDOWN and e.button==1 and contains(DETAIL,e.pos):
                    open_profile(app,getattr(app,"_obs_kind","morris"));return
        return oldp(app,events)
    def draw_app(app):
        if app.state=="academy_strategy_profile":return draw(app)
        oldd(app)
        if app.state=="academy_observer" and ac.progress()["coach"]:
            ac.btn(ac.painter(),DETAIL,"Perfil estratègic",N["mouse_pos"](),True,True)
    def update(app):
        if app.state=="academy_strategy_profile":return
        return oldu(app)
    App.process=process;App.draw=draw_app;App.update=update
    from ratlla_real_exercises import install as install_exercises
    install_exercises(namespace)
