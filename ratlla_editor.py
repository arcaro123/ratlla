"""RATLLA position editor and exact tactical challenges; practice only."""
import copy,json,time
import ratlla_academy as ac
import ratlla_positions as pos
import ratlla_stratego as st
from ratlla_home import contains,IVORY,GOLD,MUTED,SIDE,PANEL,LINE,ACTIVE,TITLES
from ratlla_ui import screen,button,section,status,shade
STATES=("academy_editor","academy_custom","academy_verified")
ENTRY=(260,695,116,40)
GAMES=tuple((24+i*110,109,106,23) for i in range(6))
BACK=(24,695,148,40)
PLAY=(464,695,212,40)
UNDO=(24,580,105,38);REDO=(137,580,105,38);RESET=(250,580,98,38);EMPTY=(356,580,98,38)
SAVE=(24,625,148,42);LOAD=(180,625,148,42);EXPORT=(336,625,165,42);IMPORT=(509,625,167,42)
TURN=(464,158,212,38);PALETTE_SIDE=(464,202,212,36)
PIECES=tuple((464+i%3*72,245+i//3*33,68,30) for i in range(15))
ERASE=(464,414,212,34)
EXAMPLE=(180,695,276,40)
ARCHIVE=(464,580,212,38)
RETURN=(180,695,140,40)
PASS=(328,695,128,40)
FEN=(464,539,212,34)
MODE_LOCAL=(98,280,504,44)
MODE_BOT=(98,334,504,44)
MODE_GOAL=(98,388,504,44)
MODE_ANALYSIS=(98,442,504,44)
MODE_CANCEL=(98,542,504,42)
MODE_DIFF=(98,496,504,38)
HINT=(464,590,212,40)
EX_BASIC=(98,300,504,48)
EX_ADVANCED=(98,360,504,48)
EX_DEFEND=(98,420,504,48)
EX_CANCEL=(98,510,504,42)
GOAL_KEYS=("win","capture","defend","win2","capture2")
GOALS={"win":"Guanya amb una jugada","capture":"Captura almenys una peça","defend":"Evita una victòria rival immediata","win2":"Guanya en un màxim de 2 torns","capture2":"Captura en un màxim de 2 torns"}
LABELS={"chess":["P","C","A","T","D","R"],"shogi":["P","L","C","S","O","A","T","R","+P","+L","+C","+S","+A","+T"],"stratego":[st.NAMES[i] for i in range(12)]}
def storage(value=None):
    if ac.A.get("HAS_JS"):
        try:
            w=ac.A["js"].window
            if value is None:return json.loads(str(w.eval("localStorage.getItem('ratlla_positions_v1')||'[]'")))
            w.eval("localStorage.setItem('ratlla_positions_v1',"+json.dumps(json.dumps(value))+")");return True
        except Exception:return [] if value is None else False
    from pathlib import Path
    p=Path.home()/".ratlla_positions_v1.json"
    try:
        if value is None:return json.loads(p.read_text()) if p.exists() else []
        tmp=p.with_suffix(".tmp");tmp.write_text(json.dumps(value));tmp.replace(p);return True
    except Exception:return [] if value is None else False
def clipboard(text):
    if not ac.A.get("HAS_JS"):return False
    try:
        # ASCII transport; use a selectable prompt as a fallback for clipboard.
        ac.A["js"].window.eval("navigator.clipboard.writeText("+json.dumps(text)+").catch(()=>window.prompt('Copia el codi',"+json.dumps(text)+"))");return True
    except Exception:return False
def prompt(label):
    if not ac.A.get("HAS_JS"):return ""
    try:return str(ac.A["js"].window.prompt(label,"") or "")
    except Exception:return ""
def open_editor(app,k=None):
    k=k or getattr(app,"_ac_kind","chess")
    if k not in pos.KINDS:k="chess"
    app._ed_draft=pos.fresh(k);app._ed_undo=[];app._ed_redo=[];app._ed_color=1;app._ed_piece=1;app._ed_msg="";app._ed_aux=0
    app._ed_origin=None;app._ed_solution=[];app._ed_options=False;app._ed_examples=False;app._ed_bot_mode=False;app._ed_level="medium";app._ed_hint=0;app.state="academy_editor"
def change(app,d):
    if d==app._ed_draft:return
    app._ed_undo.append(copy.deepcopy(app._ed_draft));del app._ed_undo[:-60];app._ed_redo=[];app._ed_draft=d;app._ed_msg=""
def undo(app,redo=False):
    a=app._ed_redo if redo else app._ed_undo;b=app._ed_undo if redo else app._ed_redo
    if a:b.append(app._ed_draft);app._ed_draft=a.pop();app._ed_msg=""
def edit_cell(app,i):
    d=copy.deepcopy(app._ed_draft);k=d["kind"]
    if i is None or k=="stratego" and divmod(i,10) in st.LAKES:return
    v=app._ed_piece
    if v:v=app._ed_color if k in ("morris","go","c4") else v*(1 if app._ed_color==1 else -1)
    if k=="morris":
        old=d["board"][i]
        if old!=v:
            if old:d["reserves"][old-1]=min(7,d["reserves"][old-1]+1)
            if v:d["reserves"][v-1]=max(0,d["reserves"][v-1]-1)
    if k=="chess":d["castle"]=0;d["ep"]=-1
    d["board"][i]=v;change(app,d)
def edit_hit(k,p):
    x,y= p
    if k=="stratego":
        if 28<=x<448 and 137<=y<557:return ((y-137)//42)*10+(x-28)//42
        return None
    if k=="c4":
        if 28<=x<448 and 165<=y<525:return (5-(y-165)//60)*7+(x-28)//60
        return None
    return ac.board_hit(k,p)
def draw_st(p,g,show=True,selected=None,view_side=1):
    for i in range(100):
        r,c=divmod(i,10);x=28+c*42;y=137+r*42
        p.rect((x,y,42,42),(54,93,105) if (r,c) in st.LAKES else (70,91,70) if (r+c)%2 else (86,105,79),LINE)
        v=g.board.get((r,c))
        if v:
            p.circle((x+21,y+21),17,st.BLUE if v[0]==1 else st.RED,GOLD)
            p.text(st.SYMBOLS.get(v[1],str(v[1])) if show or v[0]==view_side or (r,c) in g.revealed else "?",x+21,y+9,18,IVORY,"bold",align="center")
        if selected==(r,c):p.rect((x+1,y+1,40,40),None,GOLD,3)
def refresh(app):
    app._ac_selected=None;app._ac_pending=[];app._ac_answer=None;app._ac_notice=""
    app._ed_origin=None
    app._ac_rank=[(m,0) for m in pos.moves(app._ac_kind,app._ac_board)]
def start_practice(app,challenge=False):
    try:g=pos.build(app._ed_draft)
    except ValueError as e:app._ed_msg=str(e);return
    app._ac_kind=app._ed_draft["kind"];app._ac_board=g;app._ed_initial=copy.deepcopy(app._ed_draft)
    app._ed_msg="";app._ed_result=None;app._ed_history=[];app._ed_options=False;app._ed_hint=0;app._ed_bot_mode=False;app.state="academy_verified" if challenge else "academy_custom";refresh(app)
    app._ed_step=1
    if challenge and app._ed_goal in pos.MULTI_GOALS:
        if getattr(app,"_ed_proof_position",None)!=app._ed_initial:
            app._ed_proof_position=copy.deepcopy(app._ed_initial);app._ed_first_solutions=list(app._ed_solution)
        app._ed_solution=list(app._ed_first_solutions)
def start_bot(app):
    start_practice(app)
    if app.state!="academy_custom":return
    k=app._ac_kind;g=app._ac_board
    app._ed_bot_mode=True
    app._ed_human=1 if k=="stratego" else g.turn
    if k!="stratego":app._ed_bot=ac.A["make_bot"](k,ac.A["BOT_PARAMS"][k][app._ed_level])
    app._ed_due=time.monotonic()+.35
def update(app):
    if app.state!="academy_custom" or not getattr(app,"_ed_bot_mode",False):return
    g=app._ac_board;k=app._ac_kind
    if g.winner or g.draw or g.turn==app._ed_human or time.monotonic()<app._ed_due:return
    m=st.choose(g,app._ed_level) if k=="stratego" else app._ed_bot.choose(g,g.turn)
    moves=pos.moves(k,g)
    if m not in moves:
        if k=="go" and m is None:
            app._ed_history.append(copy.deepcopy(g));g.pass_move(g.turn);refresh(app);return
        if not moves:return
        m=moves[0]
    submit(app,m,bot=True)
def own_challenge(app):
    try:
        d=pos.clean(app._ed_draft);g=pos.build(d);k=d["kind"]
        for goal in GOAL_KEYS:
            if goal=="capture" and k not in ("go","chess","shogi","stratego"):continue
            if goal=="defend" and k!="c4":continue
            if goal=="win2" and k not in pos.MULTI_KINDS:continue
            if goal=="capture2" and k!="go":continue
            if goal=="defend":
                enemy=copy.deepcopy(g);enemy.turn=3-enemy.turn
                if not pos.solutions(k,enemy,"win"):continue
            sol=pos.solutions(k,g,goal)
            if sol and len(sol)<len(pos.moves(k,g)):
                app._ed_goal=goal;app._ed_solution=sol;app._ed_source="Posició personalitzada";start_practice(app,True);return
        raise ValueError("No s’ha trobat cap objectiu tàctic verificable.")
    except ValueError as e:app._ed_options=False;app._ed_msg=str(e)
def coach_access():
    raw=ac.A["SAVE"].get("academy")
    return isinstance(raw,dict) and raw.get("coach") is True

def practice_progress():
    """Read academy access without initializing or persisting the normal save."""
    save=ac.A["SAVE"]
    return ac.normalize(save.get("academy"),save.get("points",0))

def analyse(app):
    if not practice_progress()["coach"]:app._ed_options=False;app._ed_msg="Necessites desbloquejar l’entrenador.";return
    if app._ed_draft["kind"]=="stratego":app._ed_options=False;app._ed_msg="Anàlisi amb informació oculta encara no disponible.";return
    try:
        k=app._ed_draft["kind"];g=pos.build(app._ed_draft)
        ranked=ac.rank(k,g,True,False,2)
        if not ranked:raise ValueError("No hi ha jugades disponibles.")
        app._ed_options=False;app._ed_msg="Suggeriment: "+ac.notation(k,ranked[0][0])+" · "+ac.reason(k,g,*ranked[0])
    except ValueError as e:app._ed_options=False;app._ed_msg=str(e)
def example(app,archive=False,requested=None):
    try:
        k=app._ed_draft["kind"]
        if archive:
            items=[r for r in practice_progress()["archive"] if r.get("kind")==k]
            if not items:raise ValueError("Encara no tens partides d’aquest joc a l’historial.")
            d,goal,solutions=pos.archive_challenge(items[-1])
        else:
            index=getattr(app,"_ed_example_index",0)
            goals=("win","defend","win2") if k=="c4" else ("capture","capture2") if k=="go" else ("win","win2")
            d,goal,solutions=pos.example(k,requested or goals[index%len(goals)])
            app._ed_example_index=index+1
        app._ed_draft=d;app._ed_goal=goal;app._ed_solution=solutions;app._ed_source="Partida de l’historial" if archive else "Repte verificat"
        start_practice(app,True)
    except (ValueError,TypeError,KeyError,AttributeError,IndexError) as e:app._ed_msg=str(e)
    finally:app._ed_examples=False
def submit(app,m,bot=False):
    g=app._ac_board;k=app._ac_kind
    if getattr(app,"_ed_bot_mode",False) and not bot and g.turn!=app._ed_human:return
    if m not in pos.moves(k,g):return
    if app.state=="academy_verified":
        if app._ed_result is not None:return
        good=m in app._ed_solution;app._ed_result=good
        app._ed_msg="Correcte: compleix l’objectiu!" if good else "No compleix l’objectiu. Torna-ho a provar."
    immediate_capture=app.state=="academy_verified" and app._ed_goal=="capture2" and m in pos.go_captures(g)
    app._ed_history.append(copy.deepcopy(g));del app._ed_history[:-60];pos.play(k,g,m);refresh(app);app._ed_due=time.monotonic()+.35
    if app.state=="academy_verified" and app._ed_goal in pos.MULTI_GOALS and good and app._ed_step==1 and not g.winner and not immediate_capture:
        try:replies=pos.forced_replies(k,g,goal=app._ed_goal)
        except ValueError:replies=None
        if not replies:
            app._ed_result=False;app._ed_msg="No s’ha pogut verificar la continuació.";return
        reply,wins=min(replies,key=lambda item:(len(item[1]),abs(item[0]-3) if k=="c4" else 0))
        if k=="go" and reply is None:g.pass_move(g.turn)
        else:pos.play(k,g,reply)
        refresh(app)
        app._ed_step=2;app._ed_solution=wins;app._ed_result=None;app._ed_hint=0
        app._ed_msg="El rival ha respost. Troba ara la captura!" if k=="go" else "El rival ha respost. Troba ara la victòria!"
def restart(app):
    app._ed_draft=copy.deepcopy(app._ed_initial)
    if getattr(app,"_ed_bot_mode",False):start_bot(app)
    else:start_practice(app,app.state=="academy_verified")
def save_position(app):
    try:
        code=pos.encode(app._ed_draft);items=storage()
        if not isinstance(items,list):items=[]
        items=[x for x in items if isinstance(x,str) and x!=code][-11:]+[code]
        app._ed_msg="Posició desada (12 espais independents)." if storage(items) else "No s'ha pogut desar."
    except ValueError as e:app._ed_msg=str(e)
def load_position(app):
    items=storage()
    if not isinstance(items,list) or not items:app._ed_msg="No hi ha posicions desades.";return
    index=getattr(app,"_ed_load_index",0)%len(items)
    try:change(app,pos.decode(items[-1-index]));app._ed_load_index=index+1;app._ed_msg="Posició "+str(index+1)+"/"+str(len(items))+" recuperada."
    except (TypeError,ValueError) as e:app._ed_msg=str(e)
def export_position(app,as_fen=False):
    try:
        code=pos.fen(app._ed_draft) if as_fen else pos.encode(app._ed_draft)
        app._ed_msg="Codi copiat." if clipboard(code) else "Exportació disponible a la versió web."
    except ValueError as e:app._ed_msg=str(e)
def import_position(app):
    raw=prompt("Enganxa el codi RATLLA R1 o un FEN d’escacs")
    if not raw:return
    try:change(app,pos.decode(raw.strip()) if raw.startswith("R1-") else pos.from_fen(raw.strip()));app._ed_piece=1;app._ed_color=1;app._ed_msg="Posició importada."
    except ValueError as e:app._ed_msg=str(e)
def side_name(k,i):
    if k=="c4":return ("Vermelles","Daurades")[i-1]
    if k=="go":return ("Negres","Blanques")[i-1]
    if k=="stratego":return ("Blaus","Vermells")[i-1]
    return ("Blanques","Negres")[i-1]
def aux_rects(k):
    if k=="morris":return [(0,0,(464,460,100,34)),(1,0,(576,460,100,34))]
    if k=="shogi":return [(i//7,i%7,(464+i%7*30,464+i//7*32,28,30)) for i in range(14)]
    return []
def draw(app):
    ac.A["select_screen"](False);p=ac.painter();mouse=ac.A["mouse_pos"]();d=app._ed_draft;k=d["kind"]
    if app.state=="academy_editor":
        screen(p,"Editor de taulers","Crea, valida i practica posicions pròpies","ACADÈMIA")
        for game,r in zip(pos.KINDS,GAMES):button(p,r,{"chess":"Escacs","c4":"4 ratlla","morris":"3 ratlla","go":"Go","shogi":"Shogi","stratego":"Stratego"}[game],mouse,True,game==k)
        # Game selector is above the board.
        try:g=pos.build(d,False)
        except ValueError:return
        if k=="stratego":draw_st(p,g)
        else:ac.board(p,k,g,*ac.ROUND_BOARD)
        p.rect((460,154,220,418),PANEL,LINE)
        button(p,TURN,"Torn: "+side_name(k,d["turn"]),mouse,True,True)
        button(p,PALETTE_SIDE,"Color: "+side_name(k,app._ed_color),mouse)
        labels=LABELS.get(k,["Fitxa"])
        for i,label in enumerate(labels):button(p,PIECES[i],label,mouse,True,app._ed_piece==i+1)
        button(p,ERASE,"Esborrador",mouse,True,app._ed_piece==0)
        if k=="morris":
            p.text("Reserves · clica per variar",464,448,12,MUTED)
            for s,i,r in aux_rects(k):button(p,r,str(d["reserves"][s]),mouse)
        elif k=="shogi":
            p.text("Mans: W / B · P L C S O A T",464,450,12,MUTED)
            for s,i,r in aux_rects(k):button(p,r,str(d["hands"][s][i]),mouse)
        elif k=="chess":button(p,FEN,"Copia FEN",mouse)
        button(p,UNDO,"Desfés",mouse,bool(app._ed_undo));button(p,REDO,"Refés",mouse,bool(app._ed_redo));button(p,RESET,"Inicial",mouse);button(p,EMPTY,"Buit",mouse)
        button(p,ARCHIVE,"Repte d’historial",mouse,k!="stratego")
        for r,label in ((SAVE,"Desa"),(LOAD,"Recupera"),(EXPORT,"Copia codi"),(IMPORT,"Importa")):button(p,r,label,mouse,ac.A.get("HAS_JS") or r in (SAVE,LOAD))
        status(p,app._ed_msg or "Les pràctiques no donen punts ni alteren estadístiques.",24,674)
        button(p,BACK,"Acadèmia",mouse);button(p,EXAMPLE,"Repte estratègic",mouse);button(p,PLAY,"Valida i juga",mouse,True,True)
        if app._ed_options:
            shade(ac.A["pygame"],p);section(p,(78,204,544,400),"QUÈ VOLS FER AMB LA POSICIÓ?")
            p.text("Posició compatible amb el motor.",100,243,18,IVORY)
            button(p,MODE_LOCAL,"Partida local",mouse,True,True)
            button(p,MODE_BOT,"Juga contra la IA",mouse)
            button(p,MODE_GOAL,"Converteix-la en repte",mouse)
            button(p,MODE_ANALYSIS,"Analitza amb l’entrenador",mouse,k!="stratego" and coach_access())
            button(p,MODE_DIFF,"Dificultat IA: "+ac.DIFF_LABELS[app._ed_level],mouse)
            button(p,MODE_CANCEL,"Cancel·la",mouse)
        if getattr(app,"_ed_examples",False):
            shade(ac.A["pygame"],p);section(p,(78,204,544,378),"TRIA EL REPTE")
            p.text("Objectius verificats pel motor · sense punts",100,254,17,MUTED,maxw=500)
            button(p,EX_BASIC,"Bàsic · Una jugada",mouse,True,True)
            button(p,EX_ADVANCED,"Avançat · Dues jugades",mouse)
            if k=="c4":button(p,EX_DEFEND,"Defensa · Bloqueja el rival",mouse)
            button(p,EX_CANCEL,"Cancel·la",mouse)
        return
    g=app._ac_board;k=app._ac_kind;challenge=app.state=="academy_verified"
    screen(p,"Repte estratègic" if challenge else "Partida personalitzada",TITLES[k]+" · Sense puntuació","ACADÈMIA")
    if k=="stratego":draw_st(p,g,not getattr(app,"_ed_bot_mode",False),app._ed_origin,getattr(app,"_ed_human",1))
    else:
        ac.board(p,k,g,*ac.ROUND_BOARD)
        if app._ac_selected is not None:ac.mark_point(p,k,app._ac_selected,GOLD)
    section(p,(460,137,216,420),"OBJECTIU" if challenge else "Torn")
    if challenge:
        p.text(GOALS[app._ed_goal],471,175,18,GOLD,"bold",maxw=193)
        p.text(app._ed_source,471,225,14,MUTED,maxw=193)
        p.text("Jugues amb "+side_name(k,app._ed_initial["turn"]),471,242,13,MUTED,maxw=193)
        p.text(str(len(app._ed_solution))+" solucions vàlides",471,269,16,IVORY,maxw=193)
        if app._ed_goal in pos.MULTI_GOALS:p.text("Pas "+str(app._ed_step)+" / 2",471,351,17,GOLD,maxw=193)
        if app._ed_result is not None:p.text("Correcte" if app._ed_result else "Torna a intentar",471,300,19,ac.GREEN if app._ed_result else ac.RED,maxw=193)
        else:
            if app._ed_hint:p.text("Busca: "+GOALS[app._ed_goal],471,292,15,MUTED,maxw=193)
            if app._ed_hint>=2:
                if k=="stratego":
                    for row,col in app._ed_solution[0]:p.rect((29+col*42,138+row*42,40,40),None,GOLD,3)
                else:ac.mark_point(p,k,app._ed_solution[0] if k in ("go","c4") else app._ed_solution[0][1],GOLD)
            button(p,HINT,"Pista "+str(min(2,app._ed_hint+1))+"/2",mouse,app._ed_hint<2)
    else:
        p.text(ac.turn_info(k,g)[0] if k!="stratego" else side_name(k,g.turn),471,175,22,IVORY,maxw=193)
        if getattr(app,"_ed_bot_mode",False):p.text("El teu torn" if g.turn==app._ed_human else "Torn de la IA",471,220,17,GOLD,maxw=193)
    if g.winner or g.draw:p.text("Partida acabada" if g.winner else "Taules",471,330,16,GOLD,maxw=193)
    if app._ed_result is None and not g.winner and not g.draw:
        if app._ac_pending:
            for m,r in ac.promotion_rows(app):button(p,r,"Promoció "+str(m[2]),mouse)
        else:
            for source,r in ac.hand_rows(app):button(p,r,ac.A["SH_NAMES"][-source],mouse,True,source==app._ac_selected)
    status(p,app._ed_msg or app._ac_notice or "Tria una jugada legal.",24,650)
    button(p,BACK,"Editor",mouse);button(p,RETURN,"Torna a provar" if challenge else "Reinicia",mouse)
    if challenge:button(p,PLAY,"Resoldre",mouse,app._ed_result is None or not app._ed_result)
    else:
        button(p,PLAY,"Desfés jugada",mouse,bool(app._ed_history))
        if k=="go":button(p,PASS,"Passa",mouse,not g.winner and not g.draw)
def process(app,events):
    pg=ac.A["pygame"]
    for e in events:
        if e.type==pg.QUIT:app.running=False;return
        if e.type==pg.KEYDOWN and e.key==pg.K_ESCAPE:
            if getattr(app,"_ed_examples",False):app._ed_examples=False;return
            if getattr(app,"_ed_options",False):app._ed_options=False;return
            app.state="academy" if app.state=="academy_editor" else "academy_editor";return
        if e.type!=pg.MOUSEBUTTONDOWN or e.button not in (1,3):continue
        p=e.pos;d=app._ed_draft;k=d["kind"]
        if app.state=="academy_editor" and getattr(app,"_ed_examples",False):
            if contains(EX_CANCEL,p):app._ed_examples=False
            elif contains(EX_BASIC,p):example(app,requested="capture" if k in ("go","shogi") else "win")
            elif contains(EX_ADVANCED,p):example(app,requested="capture2" if k=="go" else "win2")
            elif k=="c4" and contains(EX_DEFEND,p):example(app,requested="defend")
            return
        if app.state=="academy_editor" and app._ed_options:
            if contains(MODE_CANCEL,p):app._ed_options=False
            elif contains(MODE_LOCAL,p):start_practice(app)
            elif contains(MODE_BOT,p):start_bot(app)
            elif contains(MODE_GOAL,p):own_challenge(app)
            elif contains(MODE_ANALYSIS,p) and k!="stratego":analyse(app)
            elif contains(MODE_DIFF,p):app._ed_level=ac.DIFFICULTIES[(ac.DIFFICULTIES.index(app._ed_level)+1)%4]
            return
        if contains(BACK,p):app.state="academy" if app.state=="academy_editor" else "academy_editor";return
        if app.state=="academy_editor":
            if e.button==3:
                i=edit_hit(k,p);old=app._ed_piece;app._ed_piece=0;edit_cell(app,i);app._ed_piece=old;return
            for game,r in zip(pos.KINDS,GAMES):
                if contains(r,p):open_editor(app,game);return
            if contains(TURN,p):q=copy.deepcopy(d);q["turn"]=3-q["turn"];change(app,q);return
            if contains(PALETTE_SIDE,p):app._ed_color=3-app._ed_color;return
            for i,label in enumerate(LABELS.get(k,["Fitxa"])):
                if contains(PIECES[i],p):app._ed_piece=i+1;return
            if contains(ERASE,p):app._ed_piece=0;return
            for s,i,r in aux_rects(k):
                if contains(r,p):
                    q=copy.deepcopy(d)
                    if k=="morris":q["reserves"][s]=(q["reserves"][s]+1)%8
                    else:q["hands"][s][i]=(q["hands"][s][i]+1)%19
                    change(app,q);return
            if k=="chess" and contains(FEN,p):export_position(app,True);return
            if contains(UNDO,p):undo(app);return
            if contains(REDO,p):undo(app,True);return
            if contains(RESET,p):change(app,pos.fresh(k));return
            if contains(EMPTY,p):change(app,pos.fresh(k,True));return
            if contains(SAVE,p):save_position(app);return
            if contains(LOAD,p):load_position(app);return
            if contains(EXPORT,p):export_position(app);return
            if contains(IMPORT,p):import_position(app);return
            if contains(EXAMPLE,p):app._ed_examples=True;return
            if contains(ARCHIVE,p) and k!="stratego":example(app,True);return
            if contains(PLAY,p):
                try:pos.build(d);app._ed_options=True;app._ed_msg=""
                except ValueError as e:app._ed_msg=str(e)
                return
            edit_cell(app,edit_hit(k,p));return
        if e.button!=1:continue
        g=app._ac_board;k=app._ac_kind;challenge=app.state=="academy_verified"
        if challenge and contains(HINT,p) and app._ed_result is None:app._ed_hint=min(2,app._ed_hint+1);return
        if contains(RETURN,p):restart(app);return
        if contains(PLAY,p):
            if challenge and app._ed_solution and not app._ed_result:
                restart(app);submit(app,app._ed_solution[0])
                if app._ed_goal in pos.MULTI_GOALS and app._ed_result is None:submit(app,app._ed_solution[0])
                app._ed_msg="Solució mostrada. No puntua."
            elif not challenge and app._ed_history:
                app._ac_board=app._ed_history.pop()
                if getattr(app,"_ed_bot_mode",False) and app._ac_board.turn!=app._ed_human and app._ed_history:app._ac_board=app._ed_history.pop()
                refresh(app)
            return
        if g.winner or g.draw or challenge and app._ed_result is not None or getattr(app,"_ed_bot_mode",False) and g.turn!=app._ed_human:continue
        if k=="go" and not challenge and contains(PASS,p):
            app._ed_history.append(copy.deepcopy(g));g.pass_move(g.turn);refresh(app);return
        if k=="stratego":
            i=edit_hit(k,p)
            if i is None:return
            q=divmod(i,10)
            if app._ed_origin is not None and (app._ed_origin,q) in pos.moves(k,g):submit(app,(app._ed_origin,q))
            elif g.board.get(q,(0,0))[0]==g.turn:app._ed_origin=q
            return
        if app._ac_pending:
            for m,r in ac.promotion_rows(app):
                if contains(r,p):submit(app,m);return
            continue
        for source,r in ac.hand_rows(app):
            if contains(r,p):ac.select_source(app,source);return
        ac.choose_point(app,ac.board_hit(k,p),submit);return
