"""Private tournaments and read-only spectators. Uses RATLLA's existing transport."""
import json,time
import ratlla_home as home
import ratlla_academy as ac
from ratlla_ui import screen,button,section,code_panel,status,shade
STATES=("ratlla_tournament","ratlla_spectator")
BACK=(24,695,205,40)
TOUR=(24,520,318,66)
WATCH=(358,520,318,66)
INPUT=(24,167,652,48)
JOIN=(24,225,318,44)
CREATE=(358,225,318,44)
FORMAT=(24,288,318,42)
COUNT=(358,288,318,42)
CLOCK=(24,510,652,40)
BOTS=(24,558,652,40)
GAME_ROWS=tuple((24+i%2*330,350+i//2*50,318,43) for i in range(6))
READY=(24,610,318,42)
START=(358,610,318,42)
PREV=(24,555,100,36)
NEXT=(576,555,100,36)
ROWS=tuple((24,265+i*46,652,42) for i in range(6))
KEYS=tuple((118+i%8*58,340+i//8*52,52,45) for i in range(16))
EDIT_CANCEL=(118,496,222,42)
EDIT_OK=(360,496,222,42)
EDIT_DEL=(430,444,152,38)
def bracket_slots(t):
    rounds={2:1,4:2,8:3}[t["count"]]
    gap=24;w=(652-(rounds-1)*gap)//rounds
    slots=[]
    for j in range(rounds):
        n=t["count"]//(2**(j+1))
        actual=[m for m in t["matches"] if m["round"]==j+1]
        for i in range(n):
            x=24+j*(w+gap);y=255+int((i+.5)*320/n)-38
            slots.append((j,i,(x,y,w,76),actual[i] if i<len(actual) else None))
    return slots
def bracket(p,t,mouse,enabled):
    slots=bracket_slots(t)
    for j,i,r,m in slots:
        if j==0:continue
        x,y,w,h=r
        for parent in (2*i,2*i+1):
            before=next(q[2] for q in slots if q[0]==j-1 and q[1]==parent)
            xx,yy,ww,hh=before;mid=x-12
            p.line((xx+ww,yy+hh//2),(mid,yy+hh//2),home.GOLD,1)
            p.line((mid,yy+hh//2),(mid,y+h//2),home.GOLD,1)
            p.line((mid,y+h//2),(x,y+h//2),home.GOLD,1)
    for j,i,r,m in slots:
        x,y,w,h=r
        if i==0:p.text("FINAL" if j==({2:1,4:2,8:3}[t["count"]]-1) else "RONDA "+str(j+1),x+w//2,228,13,home.GOLD,"bold",align="center",maxw=w)
        mine=bool(m and t["seat"] in (m["a"],m["b"]));result=m["result"] if m else None
        active=bool(m and mine and not result and enabled)
        p.rect(r,home.ACTIVE if active and home.contains(r,mouse) else home.SIDE,home.GOLD if active else home.LINE)
        names=[t["players"][m[k]]["name"] for k in ("a","b")] if m else ["Per decidir","Per decidir"]
        for q,name in enumerate(names):
            win=bool(result and result["winner"]==m[("a","b")[q]])
            p.text(name,x+8,y+5+q*23,16,home.GOLD if win else home.IVORY if m else home.MUTED,"bold" if win else "sans",maxw=w-16)
        p.line((x+7,y+49),(x+w-7,y+49),home.LINE)
        label=home.TITLES[m["kind"]]+(" · Juga" if active else " · Acabada" if result else " · Pendent") if m else "Pròxima ronda"
        p.text(label,x+8,y+55,12,home.GOLD if active else home.MUTED,maxw=w-16)
def edit_overlay(app,p,mouse):
    shade(online().N["pygame"],p);section(p,(98,230,504,330),"Introdueix el codi")
    p.text(app._tour_input or "—",350,274,31,home.IVORY,"bold",align="center",maxw=450)
    for ch,r in zip("0123456789ABCDEF",KEYS):button(p,r,ch,mouse)
    button(p,EDIT_DEL,"Esborra",mouse);button(p,EDIT_CANCEL,"Cancel·la",mouse);button(p,EDIT_OK,"D'acord",mouse,True,True)
def input_key(app,ch):
    cap=12 if app.state=="ratlla_spectator" else 8
    app._tour_input=(app._tour_input+''.join(c for c in ch.upper() if c in "0123456789ABCDEF"))[:cap]
def online():
    import ratlla_online
    return ratlla_online
def init(app,mode="ratlla_tournament",resume=False):
    o=online();o.bridge()
    app.state=mode;app._tour_pending="";app._tour_error="";app._tour_next=0;app._tour_input="";app._tour_edit=False
    app._tour_format="knockout";app._tour_count=4;app._tour_clock=10;app._tour_bots=0;app._tour_games=["c4","chess"];app._tour_page=0
    if not resume:
        app._tour_state=None;app._tour_token="";app._tour_code="";app._tour_watch=None;app._tour_board=None;app._tour_signature=None;app._tour_request_id=None
        if mode=="ratlla_tournament":
            try:
                saved=json.loads(str(o.N["js"].window.ratllaCompetitionStorage(None)))
                if isinstance(saved.get("code"),str) and isinstance(saved.get("token"),str):
                    app._tour_code=saved["code"];app._tour_token=saved["token"]
            except Exception:pass
    if app._tour_token and mode=="ratlla_tournament":request(app,"tournament_state")
def request(app,action,extra=None):
    if app._tour_pending:return
    o=online();data={"tournament":app._tour_code,"tournamentToken":app._tour_token,"name":getattr(app,"_on_name","")}
    data.update(extra or {})
    if action in ("tournament_create","tournament_join"):
        signature=(action,json.dumps(data,sort_keys=True))
        if app._tour_signature!=signature:app._tour_signature=signature;app._tour_request_id=str(o.N["js"].window.ratllaRequestId())
        data["requestId"]=app._tour_request_id
    app._tour_pending=action;app._tour_error=""
    o.N["js"].window.ratllaNetReply=""
    o.N["js"].window.ratllaNetRequest(o.URL+action,json.dumps(data,ensure_ascii=True))
def save(app):
    try:online().N["js"].window.ratllaCompetitionStorage(json.dumps({"code":app._tour_code,"token":app._tour_token}) if app._tour_token else "")
    except Exception:pass
def receive(app,data):
    if data.get("error"):
        app._tour_error=data["error"]
        if app.state=="ratlla_spectator":app._tour_watch=None;app._tour_board=None
        if data.get("http") in (403,404) and app.state=="ratlla_tournament":app._tour_state=None;app._tour_token="";save(app)
        return
    if data.get("left"):
        app._tour_state=None;app._tour_token="";app._tour_code="";app._tour_signature=None;save(app);return
    if data.get("token"):app._tour_token=data["token"];app._tour_signature=None
    if data.get("tournament"):
        app._tour_state=data["tournament"];app._tour_code=app._tour_state["code"];save(app)
    if data.get("match"):
        o=online();m=data["match"];o.open_lobby(app,m["kind"]);app._on_pending="";app._on_code=m["code"];app._on_token=m["token"]
        app._on_health="ready";app._on_features=["rules","spectators_v1"];app._tour_active=True;o.request(app,"state");return
    if data.get("state"):
        s=data["state"];previous=app._tour_watch;app._tour_watch=s
        if s["kind"]!="stratego" and (previous is None or s["revision"]!=previous["revision"] or s["epoch"]!=previous["epoch"]):
            k=s["kind"];g=ac.fresh(k)
            if k=="morris":g.track=True
            for raw in s["moves"]:
                m=tuple(raw) if isinstance(raw,list) else raw
                if k=="go" and m is None:g.pass_move(g.turn)
                elif m in ac.legal(k,g):ac.play(k,g,m)
            app._tour_board=g
def update(app):
    o=online()
    if app._tour_pending:
        raw=str(o.N["js"].window.ratllaNetReply)
        if raw:
            o.N["js"].window.ratllaNetReply="";app._tour_pending=""
            try:receive(app,json.loads(raw))
            except (ValueError,TypeError,KeyError):app._tour_error="Resposta incorrecta."
            app._tour_next=time.monotonic()+2
    elif time.monotonic()>=app._tour_next:
        if app.state=="ratlla_tournament" and app._tour_token:request(app,"tournament_state")
        elif app.state=="ratlla_spectator" and app._tour_watch:request(app,"spectator_state",{"spectatorCode":app._tour_input})
def draw(app):
    o=online();o.N["select_screen"](False);p=ac.painter();mouse=o.N["mouse_pos"]();enabled=not app._tour_pending
    if app.state=="ratlla_spectator":
        screen(p,"Mode espectador","Accés privat · Només lectura","COMPETICIÓ")
        s=app._tour_watch
        if not s:
            section(p,INPUT,"Codi d’espectador");p.text(app._tour_input or "Introdueix el codi",36,190,17,home.IVORY)
            button(p,JOIN,"Veure partida",mouse,enabled and len(app._tour_input)==12,True)
            p.text("Cal el consentiment dels dos participants.",24,305,18,home.MUTED,maxw=652)
        else:
            k=s["kind"]
            p.text(home.TITLES[k]+" · "+str(s["revision"])+" jugades",24,124,20,home.GOLD,"bold",maxw=652)
            if k=="stratego":
                x,y,c=25,165,40
                for i,v in enumerate(s["board"]):
                    row,col=divmod(i,10);xx=x+col*c;yy=y+row*c
                    p.rect((xx,yy,c,c),(61,91,97) if row in (4,5) and col in (2,3,6,7) else home.PANEL,home.LINE)
                    if v:
                        p.circle((xx+20,yy+20),15,(155,76,68) if v[0]==0 else (64,113,151),home.GOLD)
                        p.text("?" if v[1]<0 else str(v[1]),xx+20,yy+9,16,home.IVORY,"bold",align="center")
            elif app._tour_board is not None:ac.board(p,k,app._tour_board,25,165,420)
            section(p,(465,165,211,240),"Participants")
            for i,name in enumerate(s["names"]):p.text(name,477,210+i*45,17,home.IVORY,maxw=185)
            p.text("Taules" if s["draw"] else "Guanya "+s["names"][s["winner"]] if s["winner"] is not None else "Torn: "+s["names"][s["turn"]],477,333,15,home.GOLD,maxw=185)
            p.text("Vista de només lectura",24,603,18,home.MUTED)
        status(p,app._tour_error or ("Connectant…" if app._tour_pending else ""),24,654);button(p,BACK,"Vestíbul",mouse)
        if app._tour_edit:edit_overlay(app,p,mouse)
        return
    screen(p,"Tornejos privats","Lligues i eliminatòries · Resultats validats","COMPETICIÓ")
    t=app._tour_state
    if not t:
        section(p,INPUT,"Codi de torneig");p.text(app._tour_input or "Clica per escriure",36,189,17,home.IVORY)
        button(p,JOIN,"Entra amb codi",mouse,enabled and len(app._tour_input)==8)
        button(p,CREATE,"Crea torneig",mouse,enabled and bool(app._tour_games),True)
        button(p,FORMAT,"Eliminatòria" if app._tour_format=="knockout" else "Lliga",mouse,enabled)
        button(p,COUNT,str(app._tour_count)+" participants",mouse,enabled)
        for k,r in zip(o.KINDS,GAME_ROWS):button(p,r,("✓ " if k in app._tour_games else "")+home.TITLES[k],mouse,enabled,k in app._tour_games)
        button(p,CLOCK,"Rellotge: "+(str(app._tour_clock)+" min per jugador" if app._tour_clock else "Sense límit"),mouse,enabled)
        button(p,BOTS,"Bots: "+str(app._tour_bots)+(" · No disponibles a Stratego" if "stratego" in app._tour_games else " · Places amb IA"),mouse,enabled and bool(app._tour_games) and "stratego" not in app._tour_games)
        p.text("Lliga: 3 punts per victòria, 1 per empat.",24,610,15,home.MUTED)
        p.text("Eliminatòria: les taules es repeteixen.",24,634,15,home.MUTED)
    elif t["status"]=="lobby":
        code_panel(p,(24,120,652,96),t["code"])
        p.text(str(len(t["players"]))+"/"+str(t["count"])+" participants · "+(str(t["clockMinutes"])+" min/jugador" if t.get("clockMinutes") else "Sense rellotge"),24,230,18,home.GOLD,"bold")
        for i,v in enumerate(t["players"]):
            y=265+i*38;p.rect((24,y,652,32),home.PANEL,home.LINE);p.text(v["name"]+(" · IA" if v.get("bot") else " · Tu" if i==t["seat"] else ""),36,y+6,16,home.IVORY,maxw=420);p.text("Preparat" if v["ready"] else "Pendent",664,y+6,15,home.GOLD if v["ready"] else home.MUTED,align="right")
        button(p,READY,"No estic preparat" if t["players"][t["seat"]]["ready"] else "Estic preparat",mouse,enabled)
        button(p,START,"Comença",mouse,enabled and t["seat"]==0 and len(t["players"])==t["count"] and all(v["ready"] for v in t["players"]),True)
    else:
        p.text("LLIGA" if t["format"]=="league" else "ELIMINATÒRIA · RONDA "+str(t["round"]),24,122,16,home.GOLD,"bold")
        if t["status"]=="finished":
            champion=t["champion"] if isinstance(t["champion"],list) else [t["champion"]]
            p.text("Campió: "+", ".join(t["players"][i]["name"] for i in champion),24,150,22,home.IVORY,"bold",maxw=652)
        else:p.text("Selecciona una de les teves partides",24,150,19,home.IVORY)
        if t["format"]=="league":
            p.text("Classificació",24,190,16,home.GOLD,"bold")
            for i,row in enumerate(t["ranking"]):
                x=24+(i%2)*330;y=205+(i//2)*15;p.text(row["name"]+" · "+str(row["points"])+" pts",x,y,13,home.IVORY,maxw=315)
            page=app._tour_page;matches=t["matches"][page*6:page*6+6]
            for m,r in zip(matches,ROWS):
                names=t["players"];result=m["result"];mine=t["seat"] in (m["a"],m["b"])
                suffix=" · Taules" if result and result["draw"] else " · "+names[result["winner"]]["name"] if result else " · Juga" if mine else " · Pendent"
                button(p,r,names[m["a"]]["name"]+" — "+names[m["b"]]["name"]+" | "+home.TITLES[m["kind"]]+suffix,mouse,enabled and mine and not result,not result and mine)
            button(p,PREV,"Anterior",mouse,page>0);button(p,NEXT,"Següent",mouse,(page+1)*6<len(t["matches"]))
            p.text(str(page+1)+" / "+str(max(1,(len(t["matches"])+5)//6)),350,562,16,home.MUTED,align="center")
        else:bracket(p,t,mouse,enabled)
    status(p,app._tour_error or ("Connectant…" if app._tour_pending else ""),24,665);button(p,BACK,"Vestíbul",mouse)
    if t and t["status"]!="playing":button(p,(430,695,246,40),"Surt del torneig",mouse,enabled)
    if app._tour_edit:edit_overlay(app,p,mouse)
def process(app,events):
    o=online();pg=o.N["pygame"];t=app._tour_state
    for e in events:
        if e.type==pg.QUIT:app.running=False;return
        if e.type==pg.KEYDOWN:
            if app._tour_edit:
                if e.key==pg.K_ESCAPE or e.key==pg.K_RETURN:app._tour_edit=False
                elif e.key==pg.K_BACKSPACE:app._tour_input=app._tour_input[:-1]
                else:input_key(app,getattr(e,"unicode",""))
            elif e.key==pg.K_ESCAPE:o.open_hub(app);return
        if e.type!=pg.MOUSEBUTTONDOWN or e.button!=1:continue
        pos=e.pos
        if app._tour_edit:
            if home.contains(EDIT_CANCEL,pos) or home.contains(EDIT_OK,pos):app._tour_edit=False
            elif home.contains(EDIT_DEL,pos):app._tour_input=app._tour_input[:-1]
            else:
                for ch,r in zip("0123456789ABCDEF",KEYS):
                    if home.contains(r,pos):input_key(app,ch);break
            continue
        if home.contains(BACK,pos):o.open_hub(app);return
        if app._tour_pending:continue
        if app.state=="ratlla_tournament" and t and t["status"]!="playing" and home.contains((430,695,246,40),pos):request(app,"tournament_leave");return
        if app.state=="ratlla_spectator":
            if not app._tour_watch and home.contains(INPUT,pos):app._tour_edit=True
            elif not app._tour_watch and home.contains(JOIN,pos) and len(app._tour_input)==12:request(app,"spectator_state",{"spectatorCode":app._tour_input})
            continue
        if not t:
            if home.contains(INPUT,pos):app._tour_edit=True
            elif home.contains(JOIN,pos) and len(app._tour_input)==8:request(app,"tournament_join",{"tournament":app._tour_input})
            elif home.contains(CREATE,pos) and app._tour_games:request(app,"tournament_create",{"format":app._tour_format,"count":app._tour_count,"games":app._tour_games,"clockMinutes":app._tour_clock,"botCount":app._tour_bots})
            elif home.contains(CLOCK,pos):
                opts=[0,5,10,20];app._tour_clock=opts[(opts.index(app._tour_clock)+1)%len(opts)]
            elif home.contains(BOTS,pos) and app._tour_games and "stratego" not in app._tour_games:app._tour_bots=(app._tour_bots+1)%app._tour_count
            elif home.contains(FORMAT,pos):app._tour_format="league" if app._tour_format=="knockout" else "knockout";app._tour_count=4;app._tour_bots=min(app._tour_bots,3)
            elif home.contains(COUNT,pos):
                opts=[2,4,8] if app._tour_format=="knockout" else list(range(2,9));app._tour_count=opts[(opts.index(app._tour_count)+1)%len(opts)];app._tour_bots=min(app._tour_bots,app._tour_count-1)
            else:
                for k,r in zip(o.KINDS,GAME_ROWS):
                    if home.contains(r,pos):
                        if k in app._tour_games:app._tour_games.remove(k)
                        else:app._tour_games.append(k)
                        if not app._tour_games or "stratego" in app._tour_games:app._tour_bots=0
        elif t["status"]=="lobby":
            if home.contains(READY,pos):request(app,"tournament_ready",{"ready":not t["players"][t["seat"]]["ready"]})
            elif home.contains(START,pos) and t["seat"]==0:request(app,"tournament_start")
        else:
            if t["format"]=="knockout":
                for j,i,r,m in bracket_slots(t):
                    if m and home.contains(r,pos) and t["seat"] in (m["a"],m["b"]) and not m["result"]:request(app,"tournament_match",{"match":m["id"]});return
                continue
            if home.contains(PREV,pos):app._tour_page=max(0,app._tour_page-1)
            elif home.contains(NEXT,pos) and (app._tour_page+1)*6<len(t["matches"]):app._tour_page+=1
            else:
                for m,r in zip(t["matches"][app._tour_page*6:app._tour_page*6+6],ROWS):
                    if home.contains(r,pos) and t["seat"] in (m["a"],m["b"]) and not m["result"]:request(app,"tournament_match",{"match":m["id"]});return
