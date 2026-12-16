"""Casual private online rooms, isolated from scored bot games."""
import json
import time
import ratlla_home as home
from ratlla_ui import screen, game_card, participant, code_panel
import ratlla_competitions as competitions
import ratlla_secondary as secondary
import ratlla_academy as ac
import ratlla_stratego as st
N=None
STATES=("ratlla_hub","ratlla_lobby","ratlla_online","ratlla_st_setup","ratlla_st_online")+competitions.STATES
HUB_GAMES=tuple((24+(i%2)*330,150+(i//2)*68,322,60) for i in range(6))
HUB_NAME=(24,375,652,44)
HUB_JOIN=(24,437,318,47)
HUB_RESUME=(358,437,318,47)
ROOM_READY=(24,446,318,43)
ROOM_START=(358,446,318,43)
ROOM_CHANGE=(24,506,652,40)
ROOM_ACCEPT=(24,506,318,40)
ROOM_REJECT=(358,506,318,40)
ROOM_COPY=(24,390,652,42)
URL="https://corona-cega.onrender.com/ratlla/"
CREATE=(24,230,652,62)
JOIN=(24,388,652,52)
INPUT=(24,315,652,55)
BACK=(24,695,205,40)
PASS=(270,695,150,40)
LEAVE=(430,695,246,40)
CHECK=(205,620,290,38)
COPY=(120,450,460,42)
RESUME=(24,454,652,44)
REMATCH=(430,695,246,40)
CONFIRM=(365,405,240,45)
CANCEL=(95,405,240,45)
SESSION_KEY="ratlla_room_v2"
KINDS=(*ac.GAMES,"stratego")
CODE_CANCEL=(123,516,212,44)
CODE_CONFIRM=(365,516,212,44)
CODE_DELETE=(420,454,156,40)
HEX="0123456789ABCDEF"
CODE_KEYS=[(124+(i%8)*57,338+(i//8)*53,51,46) for i in range(16)]
def bridge():
    script="""
window.ratllaNetReply="";
window.ratllaAlias=function(value){try{if(value===null)return sessionStorage.getItem("ratlla_alias")||"";sessionStorage.setItem("ratlla_alias",value)}catch(e){}return ""};
window.ratllaCompetitionStorage=function(value){try{if(value===null)return sessionStorage.getItem("ratlla_competition")||"";if(value==="")sessionStorage.removeItem("ratlla_competition");else sessionStorage.setItem("ratlla_competition",value)}catch(e){}return ""};
window.ratllaRoomStorage=function(value){try{if(value===null)return sessionStorage.getItem("ratlla_room_v2")||"";if(value==="")sessionStorage.removeItem("ratlla_room_v2");else sessionStorage.setItem("ratlla_room_v2",value)}catch(e){}return ""};
window.ratllaInvite=function(){const u=new URL(location.href);return JSON.stringify({kind:u.searchParams.get("joc"),code:u.searchParams.get("sala")})};
window.ratllaCopyInvite=async function(kind,code){const u=new URL(location.href);u.search="";u.hash="";u.searchParams.set("joc",kind);u.searchParams.set("sala",code);try{await navigator.clipboard.writeText(u.href);window.ratllaCopyResult="Enllaç copiat."}catch(e){window.ratllaCopyResult="No s’ha pogut copiar; comparteix el codi."}};
window.ratllaRequestId=function(){return Array.from(crypto.getRandomValues(new Uint8Array(24)),x=>x.toString(16).padStart(2,"0")).join("")};
window.ratllaNetGeneration=(window.ratllaNetGeneration||0)+1;
window.ratllaNetRequest=async function(url,payload){
 const id=++window.ratllaNetGeneration;
 const health=url.endsWith("/health");
 const safeRetry=health||((url.endsWith("/create")||url.endsWith("/join"))&&JSON.parse(payload).lobby===true)||url.endsWith("/tournament_create")||url.endsWith("/tournament_join");
 const deadline=Date.now()+100000;
 let result;
 do{
 const ctl=new AbortController();const timeout=setTimeout(()=>ctl.abort(),health?18000:15000);
 try{
 // text/plain JSON is a CORS-simple request: cold Render instances can
 // fail OPTIONS preflight before the application has started.
 const options=url.endsWith("/health")?{method:"GET",cache:"no-store",signal:ctl.signal}:{method:"POST",headers:{"Content-Type":"text/plain;charset=UTF-8"},body:payload,signal:ctl.signal};
 const res=await fetch(url,options);
 const raw=await res.text();
 try{result=JSON.parse(raw);if(!res.ok)result.http=res.status}catch(e){
   result={retryable:res.status===502||res.status===503||res.status===504||res.status===200,error:res.status===404?"Render encara no té activa la ruta de RATLLA. Revisa el desplegament de Corona Cega.":res.status===502||res.status===503?"El servidor s'està iniciant. Torna a provar.":"El servidor ha retornat una resposta incorrecta (HTTP "+res.status+")."};
 }
 if(!res.ok&&!result.error)result={error:"Error del servidor (HTTP "+res.status+")."};
 }catch(e){result={retryable:true,error:e.name==="AbortError"?"El servidor no ha respost. Torna a provar la connexió.":"No hi ha connexió amb Render. Comprova la xarxa o el desplegament."}}
 finally{clearTimeout(timeout)}
 if(!safeRetry||!result.retryable||Date.now()>=deadline||id!==window.ratllaNetGeneration)break;
 await new Promise(resolve=>setTimeout(resolve,3000));
 }while(Date.now()<deadline&&id===window.ratllaNetGeneration);
 if(id===window.ratllaNetGeneration)window.ratllaNetReply=JSON.stringify(result).replace(/[^ -~]/g,c=>String.fromCharCode(92)+"u"+c.charCodeAt(0).toString(16).padStart(4,"0"));
};
"""
    # The browser bridge can misinterpret UTF-8; keep transport ASCII.
    N["js"].window.eval(script.encode("ascii","backslashreplace").decode("ascii"))
def request(app,action,extra=None):
    if app._on_pending:return
    data={"kind":app._on_kind,"code":app._on_code,"token":app._on_token}
    data.update(extra or {})
    if action in ("move","setup","rematch") and getattr(app,"_on_epoch",None) is not None:data["epoch"]=app._on_epoch
    if action in ("create","join"):
        data["lobby"]=("lobby_v2" in getattr(app,"_on_features",[]));data["name"]=getattr(app,"_on_name","")
        signature=(action,data.get("code",""),app._on_kind,data["name"])
        if getattr(app,"_on_request_signature",None)!=signature:
            app._on_request_signature=signature;app._on_request_id=str(N["js"].window.ratllaRequestId())
        data["requestId"]=app._on_request_id
    app._on_pending=action
    app._on_started=time.monotonic()
    if action!="state":app._on_error=""
    N["js"].window.ratllaNetReply=""
    # The health endpoint is a GET, unlike room operations.
    N["js"].window.ratllaNetRequest(URL+action,"" if action=="health" else json.dumps(data,ensure_ascii=True))
def saved_room():
    try:
        raw=str(N["js"].window.ratllaRoomStorage(None));data=json.loads(raw)
        if data.get("kind") in KINDS and valid_code(data.get("code")) and isinstance(data.get("token"),str) and len(data["token"])==48:return data
    except (ValueError,TypeError,AttributeError):pass
    return None

def valid_code(code):return isinstance(code,str) and len(code)==6 and all(c in HEX for c in code.upper())
def store_room(app):
    try:N["js"].window.ratllaRoomStorage(json.dumps({"kind":app._on_kind,"code":app._on_code,"token":app._on_token}))
    except Exception:pass

def forget_room():
    try:N["js"].window.ratllaRoomStorage("")
    except Exception:pass

def resume_room(app):
    data=saved_room()
    if not data or data["kind"]!=app._on_kind:return
    app._on_code=data["code"];app._on_token=data["token"];app._on_state=None;app._on_epoch=None;app._on_applied=0
    request(app,"state")

def open_hub(app):
    app.state="ratlla_hub";app._on_name_edit=False;app._on_choose_game=False
    if N["HAS_JS"]:
        bridge()
        try:app._on_name=str(N["js"].window.ratllaAlias(None))[:20]
        except Exception:app._on_name=""
        app._on_resume=saved_room()
    else:app._on_name="";app._on_resume=None

def open_lobby(app,k,code=""):
    if not N["HAS_JS"]:return
    bridge()
    if not hasattr(app,"_on_name"):
        try:app._on_name=str(N["js"].window.ratllaAlias(None))[:20]
        except Exception:app._on_name=""
    app._on_invalid=False;app._on_kind=k;app._on_code="";app._on_token="";app._on_pending="";app._on_side=0
    app._on_input=code.upper() if valid_code(code) else "";app._on_error="";app._on_state=None;app._on_next=0;app._on_applied=0
    app._on_epoch=None;app._on_features=[];app._on_retry=0;app._on_confirm=False;app._on_request_signature=None;app._on_copy="";app._on_resume=saved_room();app._on_choose_game=False
    app._on_code_open=False;app._on_code_draft="";app._on_health="checking"
    app.state="ratlla_lobby"
    request(app,"health")
def leave(app):
    tournament=bool((getattr(app,"_on_state",None) or {}).get("competition") or getattr(app,"_tour_active",False))
    if getattr(app,"_on_token",""):
        try:N["js"].window.ratllaNetRequest(URL+"leave",json.dumps({"code":app._on_code,"token":app._on_token}))
        except Exception:pass
    if getattr(app,"_on_token",""):forget_room()
    app._on_token="";app._on_pending="";app._on_code_open=False;app._on_confirm=False
    try:N["js"].window.ratllaNetGeneration=int(N["js"].window.ratllaNetGeneration)+1
    except Exception:pass
    if tournament:
        app._tour_active=False;competitions.init(app,resume=False)
    else:open_hub(app)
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
    if not all(data["ready"]) and data["winner"] is None and not data["draw"]:
        if app.state!="ratlla_st_setup":st.setup(app);app.state="ratlla_st_setup"
        if data["ready"][side]:
            app._st_game.board={point(divmod(i,10),side):(1,v[1]) for i,v in enumerate(data["board"]) if v is not None and v[0]==side}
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
        app._on_error=data["error"]
        if data.get("http") in (403,404) and app._on_token:
            if getattr(app,"_tour_active",False):
                forget_room();app._on_token="";app._on_pending="";app._tour_active=False;competitions.init(app);return
            forget_room();app._on_token="";app._on_state=None;app._on_resume=None;app.state="ratlla_lobby"
            app._on_error="La sala ja no existeix o la sessió ha caducat. Crea una sala nova."
        return
    if data.get("token"):app._on_token=data["token"]
    state=data.get("state")
    if not state:return
    app._on_kind=state["kind"];app.kind=state["kind"]
    epoch=state.get("epoch")
    reset=(getattr(app,"_on_epoch",None)!=epoch and app._on_state is not None) or state["revision"]<app._on_applied
    if reset:
        app._on_applied=0;app._on_invalid=False;app._on_confirm=False;app.state="ratlla_lobby"
    app._on_epoch=epoch
    app._on_state=state;app._on_code=state["code"];app._on_side=state["side"];app._on_clock_at=time.monotonic()
    app._tour_active=bool(state.get("competition"))
    if app._on_token:store_room(app)
    if state.get("proposal") or state.get("started"):app._on_choose_game=False
    app._on_retry=0
    app._on_error=""
    if state["closed"] and not state.get("competition"):app._on_error="El rival ha sortit de la sala.";return
    if not state["joined"] or state.get("started") is False:return
    k=app._on_kind
    if k=="stratego":st_state(app,state);return
    if app.state=="ratlla_lobby":
        app._ac_kind=k;app._ac_board=ac.fresh(k);app._on_applied=0;app.state="ratlla_online"
        if k=="morris":app._ac_board.track=True
        prepare(app)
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
    if state.get("winner") is not None:g.winner=my_side(k,state["winner"])
    if state.get("draw"):g.draw=True
    if changed:prepare(app)
def update(app):
    if app.state in competitions.STATES:return competitions.update(app)
    if app.state=="ratlla_hub":return
    if app._on_pending:
        reply=str(N["js"].window.ratllaNetReply)
        if reply:
            N["js"].window.ratllaNetReply="";action=app._on_pending;app._on_pending=""
            try:
                data=json.loads(reply)
                if action=="health":
                    if data.get("ok") is True and data.get("protocol")==1:
                        app._on_health="ready";app._on_error="";app._on_features=data.get("features",[])
                    else:
                        app._on_health="error";app._on_error=data.get("error","La ruta de RATLLA no està disponible.")
                else:
                    receive(app,data)
                    if data.get("error") and data.get("retryable"):
                        app._on_retry=min(5,getattr(app,"_on_retry",0)+1)
                    if data.get("token"):app._on_health="ready";app._on_request_signature=None
            except (ValueError,TypeError,KeyError,AttributeError,IndexError):
                app._on_error="Resposta del servidor incorrecta."
                if action=="health":app._on_health="error"
            app._on_next=time.monotonic()+min(12,.8*2**getattr(app,"_on_retry",0))
    elif app._on_token and not getattr(app,"_on_invalid",False) and time.monotonic()>=app._on_next and not (app._on_state or {}).get("closed"):
        request(app,"state")
def submit(app,m):
    if app._on_pending or app._on_error or not rival_online(app) or app._ac_board.turn!=my_side(app._on_kind,app._on_side):return
    if m not in ac.legal(app._on_kind,app._ac_board):return
    request(app,"move",{"move":m,"revision":app._on_applied})
    app._ac_selected=None;app._ac_pending=[]
def open_code(app):
    app._on_code_draft=app._on_input;app._on_code_open=True

def code_key(app,ch):
    ch=ch.upper()
    if ch and len(ch)==1 and ch in HEX and len(app._on_code_draft)<6:
        app._on_code_draft+=ch

def confirm_code(app):
    if len(app._on_code_draft)==6:
        app._on_input=app._on_code_draft;app._on_code_open=False

def draw_code(app,p,mouse):
    # Draw on the game surface; no browser dialogs, native keyboard or
    # external text fields are necessary (also usable by touch).
    pg=N["pygame"]
    shade=pg.Surface(p.surface.get_size(),pg.SRCALPHA);shade.fill((7,16,19,180));p.surface.blit(shade,(0,0))
    ac.panel(p,(103,193,494,376),home.SIDE,home.GOLD)
    p.text("ENTRA A UNA SALA",350,215,25,home.IVORY,"bold",align="center")
    p.text("Introdueix el codi de 6 caràcters.",350,252,18,home.MUTED,align="center")
    for i in range(6):
        x=151+i*67
        p.rect((x,284,58,43),home.PANEL,home.GOLD if i==len(app._on_code_draft) else home.LINE)
        p.text(app._on_code_draft[i] if i<len(app._on_code_draft) else "·",x+29,289,27,home.IVORY,"bold",align="center")
    for ch,r in zip(HEX,CODE_KEYS):ac.btn(p,r,ch,mouse,len(app._on_code_draft)<6)
    p.text("També pots escriure amb el teclat.",124,461,15,home.MUTED,maxw=282)
    ac.btn(p,CODE_DELETE,"Esborra",mouse,bool(app._on_code_draft))
    ac.btn(p,CODE_CANCEL,"Cancel·la",mouse)
    ac.btn(p,CODE_CONFIRM,"Confirma",mouse,len(app._on_code_draft)==6,True)

def confirm_leave(app):
    if getattr(app,"_on_token",""):app._on_confirm=True
    else:leave(app)

def rival_online(app):
    state=app._on_state or {}
    clock=state.get("clock")
    if clock:return clock["phase"]=="play"
    return not state.get("lobby") or bool(state.get("online",[False,False])[1-app._on_side])

def clock_text(state,elapsed=0):
    c=state.get("clock")
    if not c:return ""
    def fmt(ms):
        seconds=max(0,(int(ms)+999)//1000)
        return f"{seconds//60:02d}:{seconds%60:02d}"
    if c["phase"] in ("arrival","setup"):
        return ("Espera rival" if c["phase"]=="arrival" else "Formació")+ " · "+fmt(max(0,(c.get("waitingMs") or 0)-elapsed))
    remaining=list(c["remaining"]);active=c.get("active")
    if active in (0,1):remaining[active]=max(0,remaining[active]-elapsed)
    reason={"temps":"Temps esgotat","absencia":"Absència","absencia_formacio":"Formació no confirmada"}.get(state.get("finishReason"))
    if reason:return reason+" · "+fmt(remaining[0])+" / "+fmt(remaining[1])
    return "Rellotge: "+fmt(remaining[0])+" / "+fmt(remaining[1])+" · "+("Torn "+str(active+1) if active in (0,1) else "Final")

def room_status(app):
    state=app._on_state or {}
    if state.get("closed"):return "El rival ha sortit de la sala."
    if app._on_error:return app._on_error
    if getattr(app,"_on_retry",0):return "Connexió interrompuda. Reconnectant..."
    online=state.get("online")
    if online and state.get("joined") and not online[1-app._on_side]:return "Rival desconnectat temporalment. Esperant reconnexió."
    if state.get("spectatorCode"):return "Codi espectador: "+state["spectatorCode"]+" · Comparteix-lo amb qui vulguis"
    return "Connexió activa" if state else ""

def rematch_available(app):
    state=app._on_state or {}
    return ("rematch" in getattr(app,"_on_features",[]) and not state.get("closed") and (state.get("winner") is not None or state.get("draw")))

def rematch_button(app,p,mouse,rect=REMATCH):
    state=app._on_state or {}
    if state.get("competition") and (state.get("winner") is not None or state.get("draw")):
        ac.btn(p,rect,"Torna al torneig",mouse,not app._on_pending,True);return
    if not rematch_available(app) and "spectators_v1" in getattr(app,"_on_features",[]) and state.get("joined") and not state.get("closed"):
        consent=state.get("spectatorConsent",[False,False]);code=state.get("spectatorCode")
        ac.btn(p,rect,"Retira permís" if consent[app._on_side] else "Permet espectadors",mouse,not app._on_pending);return
    if rematch_available(app):
        votes=app._on_state.get("rematch",[False,False]);ac.btn(p,rect,"Esperant rival" if votes[app._on_side] else "Revenja · canvia color",mouse,not votes[app._on_side] and not app._on_pending,True)

def draw_leave(app,p,mouse):
    if not getattr(app,"_on_confirm",False):return
    pg=N["pygame"];shade=pg.Surface(p.surface.get_size(),pg.SRCALPHA);shade.fill((7,16,19,190));p.surface.blit(shade,(0,0))
    ac.panel(p,(70,275,560,190),home.SIDE,home.GOLD)
    p.text("Vols sortir de la sala?",350,298,25,home.IVORY,"bold",align="center")
    p.text("Abandonar dona la victòria al rival." if (app._on_state or {}).get("competition") and (app._on_state or {}).get("winner") is None and not (app._on_state or {}).get("draw") else "El rival perdrà la sala si confirmes.",350,354,18,home.MUTED,align="center",maxw=530)
    ac.btn(p,CANCEL,"Continua jugant",mouse);ac.btn(p,CONFIRM,"Surt",mouse,True,True)

def draw(app):
    if app.state in competitions.STATES:return competitions.draw(app)
    N["select_screen"](False);p=ac.painter();mouse=N["mouse_pos"]()
    if app.state=="ratlla_hub":draw_hub(app,p,mouse);return
    k=app._on_kind
    if app.state=="ratlla_lobby":
        screen(p,"Juga en línia",home.TITLES[k]+" · Sala privada")
        state=app._on_state or {}
        if app._on_token and state.get("lobby") and not state.get("started"):
            draw_room(app,p,mouse,state);return
        if app._on_token:
            p.text("CODI DE LA SALA",350,225,20,home.GOLD,"bold",align="center")
            p.text(app._on_code,350,270,54,home.IVORY,"bold",align="center")
            p.text("Comparteix el codi amb l'altre jugador.",350,360,22,home.IVORY,align="center")
            p.text("Esperant que entri el rival…",350,413,19,home.MUTED,align="center")
            ac.btn(p,COPY,"Copia enllaç d’invitació",mouse,True,True)
            try:
                msg=str(N["js"].window.ratllaCopyResult)
                if msg not in ("undefined","None",""):p.text(msg,350,499,14,home.MUTED,align="center",maxw=652)
            except Exception:pass
        else:
            ac.btn(p,CREATE,"Crea una sala privada",mouse,not app._on_pending and app._on_health=="ready",True)
            ac.panel(p,INPUT,home.SIDE,home.GOLD)
            p.text(app._on_input or "Clica per introduir el codi",350,330,23,home.IVORY,align="center")
            ac.btn(p,JOIN,"Entra a la sala",mouse,len(app._on_input)==6 and not app._on_pending and app._on_health=="ready",True)
            if getattr(app,"_on_resume",None) and app._on_resume["kind"]==k:ac.btn(p,RESUME,"Recupera la sala "+app._on_resume["code"],mouse,not app._on_pending and app._on_health=="ready",True)
        p.text("Partides amistoses · no donen punts",350,520,18,home.MUTED,align="center")
        p.text("Les sales es poden perdre si Render es reinicia.",350,542,13,home.MUTED,align="center")
        pending=app._on_pending
        status=app._on_error or ("Iniciant el servidor de Render…" if pending=="health" else "Connectant amb el servidor…" if pending else "Servei disponible · crea o recupera una sala" if app._on_health=="ready" else "")
        import ratlla_training as tr
        p.circle((34,565),5,ac.RED if app._on_error else ac.GREEN if app._on_health=="ready" and not pending else home.GOLD)
        tr.wrapped(p,status,48,553,620,18,ac.RED if app._on_error else home.IVORY)
        if pending and time.monotonic()-app._on_started>5:p.text("Reintentant la connexió mentre Render s’inicia…",350,600,15,home.MUTED,align="center",maxw=652)
        if app._on_health=="error" and not pending and not app._on_token:ac.btn(p,CHECK,"Torna a comprovar",mouse,True,True)
        ac.btn(p,BACK,"Enrere",mouse)
        if app._on_code_open:draw_code(app,p,mouse)
        draw_leave(app,p,mouse)
        return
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
        else:rematch_button(app,p,mouse)
        p.text(clock_text(app._on_state,max(0,int((time.monotonic()-getattr(app,"_on_clock_at",time.monotonic()))*1000))) or room_status(app),36,664,13,home.MUTED,maxw=624)
        draw_leave(app,p,mouse)
        return
    g=app._ac_board
    screen(p,home.TITLES[k]+" · En línia","Sala "+app._on_code+(" · Torneig privat" if (app._on_state or {}).get("competition") else " · Partida amistosa"))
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
    p.text(clock_text(app._on_state,max(0,int((time.monotonic()-getattr(app,"_on_clock_at",time.monotonic()))*1000))) or room_status(app) or "No afecta la puntuació ni les classificacions.",36,640,17,home.MUTED,maxw=624)
    ac.btn(p,BACK,"Surt de la sala",mouse)
    if k=="go":ac.btn(p,PASS,"Passa",mouse,human and not g.winner and not g.draw and not app._on_pending)
    rematch_button(app,p,mouse);draw_leave(app,p,mouse)
def process(app,events):
    if app.state in competitions.STATES:return competitions.process(app,events)
    if app.state=="ratlla_hub":return process_hub(app,events)
    pg=N["pygame"]
    for e in events:
        if e.type==pg.QUIT:app.running=False;return
        if getattr(app,"_on_confirm",False):
            if e.type==pg.KEYDOWN and e.key==pg.K_ESCAPE:app._on_confirm=False;return
            if e.type==pg.MOUSEBUTTONDOWN and e.button==1:
                if home.contains(CANCEL,e.pos):app._on_confirm=False;return
                if home.contains(CONFIRM,e.pos):leave(app);return
            continue
        if app.state=="ratlla_lobby" and getattr(app,"_on_code_open",False):
            if e.type==pg.KEYDOWN:
                if e.key==pg.K_ESCAPE:app._on_code_open=False
                elif e.key==pg.K_BACKSPACE:app._on_code_draft=app._on_code_draft[:-1]
                elif e.key in (pg.K_RETURN,pg.K_KP_ENTER):confirm_code(app)
                else:code_key(app,getattr(e,"unicode",""))
            elif e.type==pg.MOUSEBUTTONDOWN and e.button==1:
                if home.contains(CODE_CANCEL,e.pos):app._on_code_open=False
                elif home.contains(CODE_CONFIRM,e.pos):confirm_code(app)
                elif home.contains(CODE_DELETE,e.pos):app._on_code_draft=app._on_code_draft[:-1]
                else:
                    for ch,r in zip(HEX,CODE_KEYS):
                        if home.contains(r,e.pos):code_key(app,ch);break
            continue
        if e.type==pg.KEYDOWN and e.key in (pg.K_ESCAPE,pg.K_m):
            if getattr(app,"_on_choose_game",False):app._on_choose_game=False;return
            confirm_leave(app);return
        if e.type!=pg.MOUSEBUTTONDOWN or e.button!=1:continue
        pos=e.pos
        if getattr(app,"_on_choose_game",False):room_click(app,pos,app._on_state or {});return
        if home.contains(BACK,pos):confirm_leave(app);return
        state=app._on_state or {}
        if home.contains(REMATCH,pos) and not app._on_pending and app.state in ("ratlla_online","ratlla_st_online"):
            if state.get("competition") and (state.get("winner") is not None or state.get("draw")):leave(app);return
            if not rematch_available(app) and "spectators_v1" in getattr(app,"_on_features",[]) and state.get("joined") and not state.get("closed"):
                request(app,"spectator_consent",{"allow":not state.get("spectatorConsent",[False,False])[app._on_side]});return
        if rematch_available(app) and home.contains(REMATCH,pos) and not app._on_pending:
            if not app._on_state.get("rematch",[False,False])[app._on_side]:request(app,"rematch")
            return
        if app.state=="ratlla_lobby":
            if app._on_token:
                state=app._on_state or {}
                if state.get("lobby") and not state.get("started"):
                    room_click(app,pos,state);return
                if home.contains(COPY,pos):N["js"].window.ratllaCopyInvite(app._on_kind,app._on_code);return
                continue
            if home.contains(RESUME,pos) and not app._on_pending and app._on_health=="ready" and getattr(app,"_on_resume",None) and app._on_resume["kind"]==app._on_kind:resume_room(app);return
            if home.contains(INPUT,pos):open_code(app);return
            if app._on_pending:continue
            if home.contains(CHECK,pos) and app._on_health=="error":
                app._on_health="checking";request(app,"health");return
            if app._on_health!="ready":continue
            if home.contains(CREATE,pos):request(app,"create");return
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
            if g.turn!=1 or g.winner or g.draw or app._on_pending or app._on_error or not rival_online(app):continue
            q=st.hit(pos)
            if q is None:continue
            if app._st_selected is not None and q in g.legal_from(app._st_selected,1):
                request(app,"move",{"move":[point(app._st_selected,app._on_side),point(q,app._on_side)],"revision":g.moves});app._st_selected=None;return
            if q in g.board and g.board[q][0]==1 and g.board[q][1] not in (0,11):app._st_selected=q
        elif app.state=="ratlla_online":
            k=app._on_kind;g=app._ac_board
            if app._on_pending or app._on_error or not rival_online(app) or g.winner or g.draw or g.turn!=my_side(k,app._on_side):continue
            if k=="go" and home.contains(PASS,pos):
                request(app,"move",{"move":None,"revision":app._on_applied});return
            if app._ac_pending:
                for m,r in ac.promotion_rows(app):
                    if home.contains(r,pos):submit(app,m);return
                continue
            for source,r in ac.hand_rows(app):
                if home.contains(r,pos):ac.select_source(app,source);return
            ac.choose_point(app,ac.board_hit(k,pos),submit);return

def draw_hub(app,p,mouse):
    from ratlla_ui import section, button, status
    screen(p,"Jugar en línia","Vestíbul privat · Tria un joc o entra amb un codi")
    p.text("CREA UNA PARTIDA",24,119,13,home.GOLD,"bold")
    p.text("6 jocs disponibles",676,119,13,home.MUTED,align="right")
    for k,r in zip(KINDS,HUB_GAMES):
        game_card(p,r,k,mouse,N["HAS_JS"])
    section(p,(24,365,652,60),"Àlies de jugador")
    p.text(app._on_name or "Clica per escriure",36,391,18,home.IVORY,maxw=625)
    if app._on_name_edit:p.text("Escriu i prem Retorn",660,390,12,home.GOLD,align="right")
    button(p,HUB_JOIN,"Entrar amb codi",mouse,N["HAS_JS"],True)
    button(p,HUB_RESUME,"Recuperar sala",mouse,bool(app._on_resume) and N["HAS_JS"])
    section(p,(24,500,652,139),"Competicions i invitacions")
    button(p,competitions.TOUR,"Tornejos privats",mouse,N["HAS_JS"],True)
    button(p,competitions.WATCH,"Mode espectador",mouse,N["HAS_JS"])
    p.text("Invitació: obre l'enllaç privat o introdueix el codi.",36,606,15,home.IVORY,maxw=620)
    status(p,"Disponible al navegador" if N["HAS_JS"] else "El multijugador necessita la versió web.",36,653)
    button(p,BACK,"Biblioteca",mouse)

def process_hub(app,events):
    pg=N["pygame"]
    for e in events:
        if e.type==pg.QUIT:app.running=False;return
        if e.type==pg.KEYDOWN:
            if app._on_name_edit:
                if e.key in (pg.K_RETURN,pg.K_ESCAPE):app._on_name_edit=False
                elif e.key==pg.K_BACKSPACE:app._on_name=app._on_name[:-1]
                else:app._on_name=(app._on_name+''.join(c for c in getattr(e,"unicode","") if c.isprintable()))[:20]
                if N["HAS_JS"]:N["js"].window.ratllaAlias(app._on_name)
                continue
            if e.key==pg.K_ESCAPE:app.state="main";return
        if e.type!=pg.MOUSEBUTTONDOWN or e.button!=1:continue
        pos=e.pos
        if home.contains(BACK,pos):app.state="main";return
        if home.contains(HUB_NAME,pos):app._on_name_edit=True;continue
        if not N["HAS_JS"]:continue
        if home.contains(competitions.TOUR,pos):competitions.init(app);return
        if home.contains(competitions.WATCH,pos):competitions.init(app,"ratlla_spectator");return
        for k,r in zip(KINDS,HUB_GAMES):
            if home.contains(r,pos):open_lobby(app,k);return
        if home.contains(HUB_JOIN,pos):
            open_lobby(app,"c4");open_code(app);return
        if home.contains(HUB_RESUME,pos) and app._on_resume:
            open_lobby(app,app._on_resume["kind"]);return

def draw_room(app,p,mouse,state):
    from ratlla_ui import section, button, status
    code_panel(p,(24,123,652,97),state["code"])
    for i in range(2):
        occupied=i==0 or state["joined"]
        participant(p,(24+i*330,235,322,138),state["names"][i] if occupied else "Plaça lliure",state["online"][i],state["consent"][i],mine=i==app._on_side,occupied=occupied)
    enabled=not app._on_pending and not state.get("closed")
    button(p,ROOM_COPY,"Copia enllaç d’invitació",mouse,enabled,True)
    button(p,ROOM_READY,"No estic preparat" if state["consent"][app._on_side] else "Estic preparat",mouse,enabled and not state["proposal"])
    button(p,ROOM_START,"Comença la partida",mouse,enabled and app._on_side==0 and state["joined"] and all(state["consent"]) and all(state["online"]) and not state["proposal"],True)
    if state["proposal"]:
        p.text("Canvi proposat: "+home.TITLES[state["proposal"]],350,554,17,home.GOLD,align="center")
        if app._on_side==1:
            button(p,ROOM_ACCEPT,"Accepta",mouse,enabled,True);button(p,ROOM_REJECT,"Rebutja",mouse,enabled)
    elif app._on_side==0 and state["joined"]:button(p,ROOM_CHANGE,"Canvia el joc",mouse,enabled)
    p.text("Regles estàndard · amistosa · sense punts",350,594,15,home.MUTED,align="center")
    status(p,app._on_error or "Confirmeu tots dos per començar.",36,630)
    button(p,BACK,"Surt de la sala",mouse)
    if getattr(app,"_on_choose_game",False) and not state["proposal"]:
        from ratlla_ui import shade
        shade(N["pygame"],p);section(p,(12,116,676,410),"Tria el nou joc")
        for k,r in zip(KINDS,HUB_GAMES):game_card(p,r,k,mouse,k!=app._on_kind)
        button(p,(24,399,652,42),"Cancel·la",mouse)
    draw_leave(app,p,mouse)

def room_click(app,pos,state):
    if app._on_pending or state.get("closed"):return
    if getattr(app,"_on_choose_game",False):
        if home.contains((24,399,652,42),pos):app._on_choose_game=False;return
        for k,r in zip(KINDS,HUB_GAMES):
            if home.contains(r,pos) and k!=app._on_kind:
                app._on_choose_game=False;request(app,"propose",{"kind":k});return
        return
    if home.contains(ROOM_COPY,pos):N["js"].window.ratllaCopyInvite(app._on_kind,app._on_code);return
    if home.contains(ROOM_READY,pos) and not state["proposal"]:request(app,"ready",{"ready":not state["consent"][app._on_side]});return
    if home.contains(ROOM_START,pos) and app._on_side==0 and state["joined"] and all(state["consent"]) and all(state["online"]) and not state["proposal"]:request(app,"start");return
    if state["proposal"] and app._on_side==1:
        if home.contains(ROOM_ACCEPT,pos):request(app,"accept",{"accept":True,"proposal":state["proposal"]});return
        if home.contains(ROOM_REJECT,pos):request(app,"accept",{"accept":False,"proposal":state["proposal"]});return
    if not state["proposal"] and app._on_side==0 and state["joined"] and home.contains(ROOM_CHANGE,pos):
        app._on_choose_game=True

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
        if N["HAS_JS"] and not getattr(app,"_on_invite_checked",False):
            app._on_invite_checked=True
            try:
                bridge();invite=json.loads(str(N["js"].window.ratllaInvite()))
                if invite.get("kind") in KINDS and valid_code(invite.get("code")):
                    app.kind=invite["kind"];open_lobby(app,invite["kind"],invite["code"]);return
            except (ValueError,TypeError,AttributeError):pass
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
