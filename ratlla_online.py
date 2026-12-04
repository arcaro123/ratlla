"""Casual private online rooms, isolated from scored bot games."""
import json
import time
import ratlla_home as home
import ratlla_secondary as secondary
import ratlla_academy as ac
import ratlla_stratego as st
N=None
STATES=("ratlla_lobby","ratlla_online","ratlla_st_setup","ratlla_st_online")
URL="https://corona-cega.onrender.com/ratlla/"
CREATE=(24,230,652,62)
JOIN=(24,388,652,52)
INPUT=(24,315,652,55)
BACK=(24,695,205,40)
PASS=(270,695,150,40)
LEAVE=(430,695,246,40)
def bridge():
    N["js"].window.eval("""
window.ratllaNetReply="";
window.ratllaNetGeneration=0;
window.ratllaNetRequest=async function(url,payload){
 const id=++window.ratllaNetGeneration;
 const ctl=new AbortController();const timeout=setTimeout(()=>ctl.abort(),90000);
 try{
 const res=await fetch(url,{method:"POST",headers:{"Content-Type":"application/json"},body:payload,signal:ctl.signal});
 const data=await res.json();
 if(id===window.ratllaNetGeneration)window.ratllaNetReply=JSON.stringify(data);
 }catch(e){if(id===window.ratllaNetGeneration)window.ratllaNetReply=JSON.stringify({error:"No s'ha pogut connectar amb el servidor."})}
 finally{clearTimeout(timeout)}
};
""")
def request(app,action,extra=None):
    if app._on_pending:return
    data={"kind":app._on_kind,"code":app._on_code,"token":app._on_token}
    data.update(extra or {})
    app._on_pending=action
    N["js"].window.ratllaNetReply=""
    N["js"].window.ratllaNetRequest(URL+action,json.dumps(data))
def open_lobby(app,k):
    if not N["HAS_JS"]:return
    bridge()
    app._on_invalid=False;app._on_kind=k;app._on_code="";app._on_token="";app._on_pending="";app._on_side=0
    app._on_input="";app._on_error="";app._on_state=None;app._on_next=0;app._on_applied=0
    app.state="ratlla_lobby"
def leave(app):
    if getattr(app,"_on_token",""):
        try:N["js"].window.ratllaNetRequest(URL+"leave",json.dumps({"code":app._on_code,"token":app._on_token}))
        except Exception:pass
    app._on_token="";app._on_pending=""
    app.state="stratego_menu" if app._on_kind=="stratego" else "modes"
def my_side(k,side):return N["FIRST" if side==0 else "SECOND"][k]
def prepare(app):
    app._ac_answer=None;app._ac_selected=None;app._ac_pending=[];app._ac_notice=""
    app._ac_rank=[(m,0) for m in ac.legal(app._on_kind,app._ac_board)]
def point(p,side):return tuple(p) if side==0 else (9-p[0],9-p[1])
def st_state(app,data):
    if app.state=="ratlla_lobby" and data["joined"]:
        st.menu(app);st.setup(app);app.state="ratlla_st_setup"
    if not data["joined"]:return
    side=app._on_side
    if not all(data["ready"]):
        if app.state!="ratlla_st_setup":st.setup(app);app.state="ratlla_st_setup"
        return
    g=app._st_game
    g.board={point(divmod(i,10),side):(1 if v[0]==side else 2,v[1]) for i,v in enumerate(data["board"]) if v is not None}
    g.revealed={p for p,(s,r) in g.board.items() if s==2 and r>=0}
    g.captured={1:{i:v for i,v in enumerate(data["captured"][side])},2:{i:v for i,v in enumerate(data["captured"][1-side])}}
    g.turn=1 if data["turn"]==side else 2;g.moves=data["revision"]
    g.winner=None if data["winner"] is None else 1 if data["winner"]==side else 2
    g.draw=data["draw"]
    if data["last"]:g.last=tuple(point(p,side) for p in data["last"])
    event=data.get("event")
    if event:g.last_event=st.NAMES[event["attacker"]]+" contra "+st.NAMES[event["defender"]]+": "+("guanya l'atacant" if event["result"]>0 else "guanya el defensor" if event["result"]<0 else "empat")
    else:g.last_event=""
    app.state="ratlla_st_online"
def receive(app,data):
    if data.get("error"):
        app._on_error=data["error"];return
    if data.get("token"):app._on_token=data["token"]
    state=data.get("state")
    if not state:return
    app._on_state=state;app._on_code=state["code"];app._on_side=state["side"]
    app._on_error=""
    if state["closed"]:app._on_error="El rival ha sortit de la sala.";return
    if not state["joined"]:return
    k=app._on_kind
    if k=="stratego":st_state(app,state);return
    if app.state=="ratlla_lobby":
        app._ac_kind=k;app._ac_board=ac.fresh(k);app._on_applied=0;app.state="ratlla_online";prepare(app)
    g=app._ac_board
    changed=False
    for raw in state["moves"][app._on_applied:]:
        m=tuple(raw) if isinstance(raw,list) else raw
        if k=="go" and m is None:g.pass_move(g.turn)
        elif m in ac.legal(k,g):ac.play(k,g,m)
        else:
            app._on_error="Jugada del rival no vàlida. S'ha aturat la partida."
            app._on_invalid=True;return
        app._on_applied+=1;changed=True
    if changed:prepare(app)
def update(app):
    if app._on_pending:
        reply=str(N["js"].window.ratllaNetReply)
        if reply:
            N["js"].window.ratllaNetReply="";app._on_pending=""
            try:receive(app,json.loads(reply))
            except (ValueError,TypeError,KeyError,AttributeError,IndexError):app._on_error="Resposta del servidor incorrecta."
            app._on_next=time.monotonic()+.8
    elif app._on_token and not getattr(app,"_on_invalid",False) and time.monotonic()>=app._on_next and not (app._on_state or {}).get("closed"):
        request(app,"state")
def submit(app,m):
    if app._on_pending or app._on_error or app._ac_board.turn!=my_side(app._on_kind,app._on_side):return
    if m not in ac.legal(app._on_kind,app._ac_board):return
    request(app,"move",{"move":m,"revision":app._on_applied})
    app._ac_selected=None;app._ac_pending=[]
def prompt_code(app):
    try:
        v=N["js"].window.prompt("Codi de sala (6 caràcters)",app._on_input)
        if v is not None:app._on_input=str(v).strip().upper()[:6]
    except Exception:pass
def draw(app):
    N["select_screen"](False);p=ac.painter();mouse=N["mouse_pos"]();k=app._on_kind
    if app.state=="ratlla_lobby":
        ac.base(p,"Juga en línia",home.TITLES[k]+" · Sala privada")
        if app._on_token:
            p.text("CODI DE LA SALA",350,225,20,home.GOLD,"bold",align="center")
            p.text(app._on_code,350,270,54,home.IVORY,"bold",align="center")
            p.text("Comparteix el codi amb l'altre jugador.",350,360,22,home.IVORY,align="center")
            p.text("Esperant que entri el rival…",350,413,19,home.MUTED,align="center")
        else:
            ac.btn(p,CREATE,"Crea una sala privada",mouse,not app._on_pending,True)
            ac.panel(p,INPUT,home.SIDE,home.GOLD)
            p.text(app._on_input or "Clica per introduir el codi",350,330,23,home.IVORY,align="center")
            ac.btn(p,JOIN,"Entra a la sala",mouse,len(app._on_input)==6 and not app._on_pending,True)
        p.text("Partides amistoses · no donen punts",350,520,18,home.MUTED,align="center")
        p.text(app._on_error or ("Connectant amb el servidor…" if app._on_pending else ""),350,575,18,ac.RED if app._on_error else home.GOLD,align="center",maxw=652)
        ac.btn(p,BACK,"Enrere",mouse);return
    if app.state in ("ratlla_st_setup","ratlla_st_online"):
        original=app.state;g=app._st_game
        app.state="stratego_setup" if original=="ratlla_st_setup" else "stratego_result" if g.winner or g.draw else "stratego_play"
        st.draw(app);app.state=original
        p=ac.painter()
        p.rect((24,588,652,95),home.SIDE,home.GOLD)
        ready=(app._on_state or {}).get("ready",[False,False])[app._on_side]
        status=app._on_error or ("Esperant la formació del rival…" if ready and original=="ratlla_st_setup" else "Prepara les teves fitxes" if original=="ratlla_st_setup" else "Victòria" if g.winner==1 else "Derrota" if g.winner==2 else "Taules" if g.draw else "El teu torn" if g.turn==1 else "Torn del rival")
        p.text(status,36,599,22,home.GOLD,"bold",maxw=624)
        p.text(g.last_event or "Sala "+app._on_code,36,640,17,home.IVORY,maxw=624)
        p.rect((24,690,652,55),home.SIDE)
        ac.btn(p,BACK,"Surt de la sala",mouse)
        if original=="ratlla_st_setup":
            ac.btn(p,st.AUTO,"Formació nova",mouse,not ready and not app._on_pending)
            ac.btn(p,st.START,"Confirma",mouse,not ready and not app._on_pending,True)
        return
    g=app._ac_board
    ac.base(p,home.TITLES[k]+" · En línia","Sala "+app._on_code+" · Partida amistosa")
    ac.board(p,k,g,*ac.ROUND_BOARD)
    ac.panel(p,(458,133,218,429),home.SIDE,home.GOLD)
    human=g.turn==my_side(k,app._on_side)
    name=("Vermelles" if app._on_side==0 else "Daurades") if k=="c4" else ("Blanques" if my_side(k,app._on_side)=="W" else "Negres")
    p.text("EL TEU COLOR",567,150,18,home.GOLD,"bold",align="center")
    p.text(name,567,192,25,home.IVORY,"bold",align="center")
    p.text("Taules" if g.draw else "Victòria" if g.winner==my_side(k,app._on_side) else "Derrota" if g.winner else "El teu torn" if human else "Torn del rival",567,254,21,ac.GREEN if human else home.GOLD,"bold",align="center",maxw=200)
    if human and not g.winner and not g.draw:
        for i,line in enumerate(ac.instruction(app)):p.text(line,467,295+i*24,18,home.IVORY,maxw=200)
        if app._ac_pending:
            for m,r in ac.promotion_rows(app):
                name=("Promociona" if m[2] else "No promocionis") if k=="shogi" else {2:"Cavall",3:"Alfil",4:"Torre",5:"Reina"}.get(m[2],str(m[2]))
                ac.btn(p,r,name,mouse)
        else:
            for source,r in ac.hand_rows(app):ac.btn(p,r,N["SH_NAMES"][-source]+" ×"+str(g.hands[g.side][-source]),mouse,True,source==app._ac_selected)
            if app._ac_selected is not None:ac.mark_point(p,k,app._ac_selected,home.GOLD)
    ac.panel(p,(24,571,652,112),home.SIDE,home.LINE)
    p.text(app._on_error or app._ac_notice or "Juga amb les regles normals.",36,590,21,ac.RED if app._on_error else home.IVORY,maxw=624)
    p.text("No afecta la puntuació ni les classificacions.",36,640,17,home.MUTED)
    ac.btn(p,BACK,"Surt de la sala",mouse)
    if k=="go":ac.btn(p,PASS,"Passa",mouse,human and not g.winner and not g.draw and not app._on_pending)
def process(app,events):
    pg=N["pygame"]
    for e in events:
        if e.type==pg.QUIT:leave(app);app.running=False;return
        if e.type==pg.KEYDOWN and e.key in (pg.K_ESCAPE,pg.K_m):leave(app);return
        if e.type!=pg.MOUSEBUTTONDOWN or e.button!=1:continue
        pos=e.pos
        if home.contains(BACK,pos):leave(app);return
        if app.state=="ratlla_lobby":
            if app._on_token or app._on_pending:continue
            if home.contains(CREATE,pos):request(app,"create");return
            if home.contains(INPUT,pos):prompt_code(app);return
            if home.contains(JOIN,pos) and len(app._on_input)==6:request(app,"join",{"code":app._on_input});return
        elif app.state=="ratlla_st_setup":
            if app._on_pending or (app._on_state or {}).get("ready",[False,False])[app._on_side]:continue
            if home.contains(st.AUTO,pos):app._st_game.reset_army(1);app._st_selected=None;return
            if home.contains(st.START,pos):
                items=[[*point(p,app._on_side),rank] for p,(side,rank) in app._st_game.board.items() if side==1]
                request(app,"setup",{"items":items});app._st_selected=None;return
            q=st.hit(pos)
            if q in app._st_game.board and app._st_game.board[q][0]==1:
                if app._st_selected is None:app._st_selected=q
                else:app._st_game.swap(app._st_selected,q);app._st_selected=None
        elif app.state=="ratlla_st_online":
            g=app._st_game
            if g.turn!=1 or g.winner or g.draw or app._on_pending or app._on_error:continue
            q=st.hit(pos)
            if q is None:continue
            if app._st_selected is not None and q in g.legal_from(app._st_selected,1):
                request(app,"move",{"move":[point(app._st_selected,app._on_side),point(q,app._on_side)],"revision":g.moves});app._st_selected=None;return
            if q in g.board and g.board[q][0]==1 and g.board[q][1] not in (0,11):app._st_selected=q
        elif app.state=="ratlla_online":
            k=app._on_kind;g=app._ac_board
            if app._on_pending or app._on_error or g.winner or g.draw or g.turn!=my_side(k,app._on_side):continue
            if k=="go" and home.contains(PASS,pos):
                request(app,"move",{"move":None,"revision":app._on_applied});return
            if app._ac_pending:
                for m,r in ac.promotion_rows(app):
                    if home.contains(r,pos):submit(app,m);return
                continue
            for source,r in ac.hand_rows(app):
                if home.contains(r,pos):ac.select_source(app,source);return
            ac.choose_point(app,ac.board_hit(k,pos),submit);return
def install(namespace):
    global N
    N=namespace;App=N["App"];pg=N["pygame"]
    old_menu=App.menu_def;old_process_menu=App.process_menu
    def menu_def(app):
        title,sub,opts,hint=old_menu(app)
        if app.state=="modes" and app.kind in ac.GAMES:
            opts=[(o[0],o[1],"Crea una sala privada o entra amb un codi",bool(N["HAS_JS"])) if o[0]=="online" else o for o in opts]
        return title,sub,opts,hint
    def process_menu(app,events):
        if app.state=="modes" and app.kind in ac.GAMES and N["HAS_JS"]:
            _,_,opts,_=menu_def(app)
            if N["menu_pick"](opts,events)=="online":
                app._on_invalid=False;open_lobby(app,app.kind);return
        return old_process_menu(app,events)
    App.menu_def=menu_def;App.process_menu=process_menu
    oldp,oldd,oldu,oldb=App.process,App.draw,App.update,App.bot_step
    def p(app,events):
        if app.state in STATES:return process(app,events)
        if getattr(app,"_on_token",""):leave_state=app.state;leave(app);app.state=leave_state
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
