"""Validated portable practice positions. No generic object deserialization or rewards."""
import base64, json, copy, time
from collections import Counter
import ratlla_academy as ac
import ratlla_stratego as st
KINDS=(*ac.GAMES,"stratego")
VERSION=1
SIZES={"chess":64,"c4":42,"morris":24,"go":81,"shogi":81,"stratego":100}
def require(test,msg):
    if not test:raise ValueError(msg)
def ints(v,n,lo,hi):
    return isinstance(v,list) and len(v)==n and all(type(x) is int and lo<=x<=hi for x in v)
def fresh(k,empty=False):
    if k=="stratego":
        g=st.Game(37);b=[0]*100
        if not empty:
            for (r,c),(side,rank) in g.board.items():b[r*10+c]=(rank+1)*(1 if side==1 else -1)
        return {"v":1,"kind":k,"board":b,"turn":1}
    g=ac.fresh(k)
    if k=="c4":b=[g.grid[c][r] for r in range(6) for c in range(7)]
    elif k=="morris":b=[0 if not g.board[p] else 1 if g.board[p]=="W" else 2 for p in ac.A["POINTS_CONFIG"]]
    else:b=list(g.board)
    d={"v":1,"kind":k,"board":[0]*len(b) if empty else b,"turn":1}
    if k=="morris":d["reserves"]=[7,7]
    if k=="shogi":d["hands"]=[[0]*7,[0]*7]
    if k=="chess":d["castle"]=0 if empty else 15;d["ep"]=-1
    return d
def build(d,strict=True):
    require(isinstance(d,dict) and type(d.get("v")) is int and d["v"]==VERSION and d.get("kind") in KINDS,"Format de posició desconegut.")
    k=d["kind"];b=d.get("board");turn=d.get("turn")
    require(type(turn) is int and turn in (1,2),"Torn incorrecte.")
    limit={"c4":(0,2),"morris":(0,2),"go":(0,2),"chess":(-6,6),"shogi":(-14,14),"stratego":(-12,12)}[k]
    require(ints(b,SIZES[k],*limit),"Tauler o peces incorrectes.")
    side=1 if turn==1 else -1
    g=st.Game(0) if k=="stratego" else ac.fresh(k)
    if k=="c4":
        g.grid=[[b[r*7+c] for r in range(6)] for c in range(7)];g.turn=turn
        if strict:
            require(all(not col[r] or all(col[:r]) for col in g.grid for r in range(6)),"Hi ha fitxes que floten.")
            require(not any(g.find_four(c,r,v) for c,col in enumerate(g.grid) for r,v in enumerate(col) if v),"Ja hi ha una línia guanyadora.")
            require(0 in b,"El tauler és ple.")
    elif k=="morris":
        u=d.get("reserves");require(ints(u,2,0,7),"Reserva incorrecta.")
        g.board=dict(zip(ac.A["POINTS_CONFIG"],[None if v==0 else "W" if v==1 else "B" for v in b]))
        g.unplaced={"W":u[0],"B":u[1]};g.turn="W" if turn==1 else "B";g.track=True
        if strict:
            require(all(b.count(i)+u[i-1]<=7 for i in (1,2)),"Màxim de 7 fitxes per color, inclosa la reserva.")
            require(not any(g.check_win(x) for x in ("W","B")),"Ja hi ha una línia guanyadora.")
            require(bool(ac.legal(k,g)),"El color del torn no té jugades.")
    elif k=="go":
        g.board=b[:];g.cur=turn;g.history={tuple(b)}
        if strict:require(all(ac.A["go_group"](b,i)[1] for i,v in enumerate(b) if v),"Hi ha grups sense llibertats.")
    elif k=="chess":
        g.board=b[:];g.side=side
        castle=d.get("castle",0);ep=d.get("ep",-1)
        require(type(castle) is int and 0<=castle<=15 and type(ep) is int and -1<=ep<64,"Enroc o captura al pas incorrectes.")
        g.castle=castle;g.ep=ep
        if strict:
            require(b.count(6)==b.count(-6)==1,"Cal un rei de cada color.")
            require(all(abs(v)!=1 for v in b[:8]+b[-8:]),"Un peó no pot quedar a l’última fila.")
            require(all(sum(v*s>0 for v in b)<=16 and b.count(s)<=8 for s in (1,-1)),"Massa peces o peons.")
        if 6 in b and -6 in b:g.kpos=[b.index(6),b.index(-6)]
        if strict:
            require(not g.attacked(g.kpos[1 if side==1 else 0],side),"El rei del color que no juga està en escac.")
            for bit,king,rook,v in [(1,60,63,1),(2,60,56,1),(4,4,7,-1),(8,4,0,-1)]:
                require(not castle&bit or b[king]==6*v and b[rook]==4*v,"Dret d’enroc incompatible amb el tauler.")
            if ep!=-1:
                require(ep//8==(2 if side==1 else 5) and b[ep]==0 and b[ep+8*side]==-side and b[ep-8*side]==0,"Captura al pas incompatible.")
            require(bool(g.legal_moves()),"La posició ja està acabada.")
        g.history={}
        if 6 in b and -6 in b:g.register_position()
    elif k=="shogi":
        hands=d.get("hands");require(isinstance(hands,list) and len(hands)==2 and all(ints(x,7,0,18) for x in hands),"Peces en mà incorrectes.")
        g.board=b[:];g.side=side;g.hands={s:dict(enumerate(hands[i],1)) for i,s in enumerate((1,-1))}
        if strict:
            require(b.count(8)==b.count(-8)==1,"Cal un rei de cada color.")
            counts=Counter(ac.A["SH_BASE"].get(abs(v),abs(v)) for v in b if v)
            for h in hands:
                for i,n in enumerate(h,1):counts[i]+=n
            require(all(counts[i]<=n for i,n in enumerate((0,18,4,4,4,4,2,2,2)) if i),"Massa peces del mateix tipus.")
            for s in (1,-1):
                require(all(sum(b[r*9+c]==s for r in range(9))<=1 for c in range(9)),"Dos peons sense promocionar a la mateixa columna.")
                require(not any(v*s>0 and (abs(v) in (1,2) and (i//9 if s==1 else 8-i//9)==0 or abs(v)==3 and (i//9 if s==1 else 8-i//9)<2) for i,v in enumerate(b)),"Peça sense moviment a l’última fila.")
            require(not g.checked(-side),"El rei del color que no juga està en escac.")
            require(bool(g.legal_moves()),"La posició ja està acabada.")
        g.history={g.key():1}
    else:
        g.board={divmod(i,10):(1 if v>0 else 2,abs(v)-1) for i,v in enumerate(b) if v};g.turn=turn
        if strict:
            require(not any(p in st.LAKES for p in g.board),"No es poden posar peces als llacs.")
            for s in (1,2):
                counts=Counter(rank for owner,rank in g.board.values() if owner==s)
                require(counts[0]==1 and all(counts[i]<=n for i,n in st.COUNTS.items()),"Cal una bandera i un màxim reglamentari de peces per equip.")
            require(bool(g.legal(turn)),"El color del torn no té moviments.")
        g.history.clear()
    return g
def clean(d):
    g=build(d);k=d["kind"]
    out={key:copy.deepcopy(d[key]) for key in ("v","kind","board","turn")}
    for key in {"morris":("reserves",),"chess":("castle","ep"),"shogi":("hands",)}.get(k,()):out[key]=copy.deepcopy(d.get(key,0 if key=="castle" else -1))
    return out
def encode(d):
    return "R1-"+base64.urlsafe_b64encode(json.dumps(clean(d),separators=(",",":")).encode()).decode().rstrip("=")
def decode(code):
    require(isinstance(code,str) and code.startswith("R1-") and len(code)<=4096,"Codi de posició incorrecte.")
    try:
        raw=base64.b64decode(code[3:]+"="*(-len(code[3:])%4),altchars=b"-_",validate=True)
        return clean(json.loads(raw))
    except (ValueError,TypeError,KeyError,UnicodeError,IndexError) as e:raise ValueError("Codi o posició no vàlids: "+str(e)) from None
def fen(d):
    require(d["kind"]=="chess","Només escacs.");g=build(d);rows=[]
    for r in range(8):
        out="";n=0
        for v in g.board[r*8:r*8+8]:
            if not v:n+=1;continue
            if n:out+=str(n);n=0
            c="pnbrqk"[abs(v)-1];out+=c.upper() if v>0 else c
        if n:out+=str(n)
        rows.append(out)
    return "/".join(rows)+" "+("w" if g.side==1 else "b")+" "+("".join(c for i,c in enumerate("KQkq") if g.castle&(1<<i)) or "-")+" "+("-" if g.ep<0 else ac.sq(g.ep,8))+" 0 1"
def from_fen(s):
    require(isinstance(s,str) and len(s)<=160,"FEN massa llarg.")
    parts=s.split();require(len(parts) in (4,6),"FEN incorrecte.")
    rows=parts[0].split("/");require(len(rows)==8 and parts[1] in ("w","b"),"FEN incorrecte.")
    board=[]
    for row in rows:
        a=[]
        for c in row:
            require(c in "12345678pnbrqkPNBRQK","FEN incorrecte.")
            if c.isdigit():a.extend([0]*int(c))
            else:a.append(("pnbrqk".index(c.lower())+1)*(1 if c.isupper() else -1))
        require(len(a)==8,"Fila FEN incorrecta.");board+=a
    cs=parts[2];ep=parts[3]
    require(cs=="-" or bool(cs) and len(set(cs))==len(cs) and all(c in "KQkq" for c in cs),"Enroc incorrecte.")
    require(ep=="-" or len(ep)==2 and ep[0] in "abcdefgh" and ep[1] in "36","Captura al pas incorrecta.")
    return clean({"v":1,"kind":"chess","board":board,"turn":1 if parts[1]=="w" else 2,"castle":sum(1<<i for i,c in enumerate("KQkq") if c in cs),"ep":-1 if ep=="-" else (8-int(ep[1]))*8+"abcdefgh".index(ep[0])})
def from_game(k,g):
    d=fresh(k,True)
    if k=="c4":d["board"]=[g.grid[c][r] for r in range(6) for c in range(7)];d["turn"]=g.turn
    elif k=="morris":
        d["board"]=[0 if g.board[p] is None else 1 if g.board[p]=="W" else 2 for p in ac.A["POINTS_CONFIG"]];d["reserves"]=[g.unplaced[s] for s in ("W","B")];d["turn"]=1 if g.turn=="W" else 2
    elif k=="go":d["board"]=g.board[:];d["turn"]=g.cur
    elif k in ("chess","shogi"):
        d["board"]=g.board[:];d["turn"]=1 if g.side==1 else 2
        if k=="chess":d["castle"]=g.castle;d["ep"]=g.ep
        else:d["hands"]=[[g.hands[s][i] for i in range(1,8)] for s in (1,-1)]
    else:
        for (r,c),(s,v) in g.board.items():d["board"][r*10+c]=(v+1)*(1 if s==1 else -1)
        d["turn"]=g.turn
    return clean(d)
def moves(k,g):
    if k=="stratego":return g.legal(g.turn) if not g.winner and not g.draw else []
    return ac.legal(k,g)
def play(k,g,m):
    if k=="stratego":return g.play(*m)
    ac.play(k,g,m)
def c4_winning_moves(g):
    if g.winner or g.draw:return []
    side=g.turn;out=[]
    for c in moves("c4",g):
        row=g.grid[c].index(0);g.grid[c][row]=side
        try:
            if g.find_four(c,row,side):out.append(c)
        finally:g.grid[c][row]=0
    return out

def c4_forced_replies(g):
    """After the first move, enumerate every legal defense.
    Return None if any defense prevents a win on the next player turn.
    """
    if g.winner or g.draw:return None
    replies=[]
    for reply in moves("c4",g):
        h=copy.deepcopy(g);play("c4",h,reply)
        wins=c4_winning_moves(h)
        if not wins:return None
        replies.append((reply,wins))
    return replies or None

MULTI_KINDS=("c4","morris","chess","shogi","stratego")
MULTI_GOALS=("win2","capture2")
def winning_moves(k,g,deadline):
    if time.monotonic()>deadline:raise ValueError("Anàlisi massa complexa; prova una posició més curta.")
    if g.winner or g.draw:return []
    if k=="c4":return c4_winning_moves(g)
    if k=="morris":
        b=ac.morris_bot(g);side=1 if g.turn=="W" else 2;out=[]
        for m in b.moves(side):
            won=b.apply(side,m);b.undo(side,m)
            if won:out.append(m)
        return out
    side=g.turn;out=[]
    for m in moves(k,g):
        if time.monotonic()>deadline:raise ValueError("Anàlisi massa complexa; prova una posició més curta.")
        if k in ("chess","shogi"):
            rec=g.make(m)
            try:
                if (k=="shogi" or g.in_check()) and not g.legal_moves():out.append(m)
            finally:g.unmake(rec)
        else:
            h=copy.deepcopy(g);play(k,h,m)
            if h.winner==side:out.append(m)
    return out

def go_captures(g):
    if g.winner or g.draw:return []
    seen=set();candidates=set()
    for i,v in enumerate(g.board):
        if v!=3-g.cur or i in seen:continue
        group,libs=ac.A["go_group"](g.board,i);seen.update(group)
        if len(libs)==1:candidates.update(libs)
    return [i for i in sorted(candidates) if g.is_legal(i)]

def forced_replies(k,g,deadline=None,goal="win2"):
    if goal=="capture2":
        if k!="go" or g.winner or g.draw:return None
        deadline=time.monotonic()+1.25 if deadline is None else deadline
        # Passing is a legal reply; checking it first cheaply rejects most non-threats.
        h=copy.deepcopy(g);h.pass_move(h.turn)
        wins=go_captures(h)
        if not wins:return None
        replies=[(None,wins)]
        for m in moves(k,g):
            if time.monotonic()>deadline:raise ValueError("Anàlisi massa complexa; prova una posició més curta.")
            h=copy.deepcopy(g);play(k,h,m);wins=go_captures(h)
            if not wins:return None
            replies.append((m,wins))
        return replies
    if k=="c4":return c4_forced_replies(g)
    deadline=time.monotonic()+1.25 if deadline is None else deadline
    if g.winner or g.draw:return None
    replies=[]
    for m in moves(k,g):
        if time.monotonic()>deadline:raise ValueError("Anàlisi massa complexa; prova una posició més curta.")
        h=copy.deepcopy(g);play(k,h,m)
        wins=winning_moves(k,h,deadline)
        if not wins:return None
        replies.append((m,wins))
    return replies or None

def qualifies(k,g,m,goal,deadline=None):
    side=g.turn
    if goal=="capture":
        if k=="go":return ac.A["go_play"](g.board,m,g.cur)[1]>=1
        if k in ("chess","shogi"):return bool(g.board[m[1]]) or k=="chess" and m[3]==1
        if k=="stratego":
            target=g.board.get(m[1]);return bool(target and st.combat(g.board[m[0]][1],target[1])>=0)
        return False
    if goal=="capture2":
        if k!="go":return False
        if m in go_captures(g):return True
        h=copy.deepcopy(g);play(k,h,m)
        return forced_replies(k,h,deadline,"capture2") is not None
    h=copy.deepcopy(g);play(k,h,m)
    if goal=="win":return h.winner==side
    if goal=="win2":return k in MULTI_KINDS and (h.winner==side or forced_replies(k,h,deadline) is not None)
    if goal=="defend":
        if h.winner==side or h.draw:return True
        if h.winner:return False
        return not any(qualifies(k,h,x,"win") for x in moves(k,h))
    return False
def solutions(k,g,goal):
    deadline=time.monotonic()+1.5 if goal in MULTI_GOALS else None
    return [m for m in moves(k,g) if qualifies(k,g,m,goal,deadline)]
def example(k,goal="win"):
    d=fresh(k,True);b=d["board"]
    if k=="c4":
        if goal=="win2":
            b[0]=b[6]=2;b[2]=b[3]=1
        elif goal=="defend":
            for c in (0,1,2):b[c]=2
            for i in (5,6,12):b[i]=1
        else:
            for c in (1,2,3):b[c]=1
            for i in (5,6,12):b[i]=2
    elif k=="morris":
        if goal=="win2":
            b[0]=b[4]=1;b[8]=b[12]=2;d["reserves"]=[5,5]
        else:
            pts=ac.A["POINTS_CONFIG"];line=ac.fresh(k).rules.lines[0]
            for p in line[:2]:b[pts.index(p)]=1
            d["reserves"]=[5,7]
    elif k=="chess":
        if goal=="win2":b[3]=6;b[4]=5;b[0]=-6
        else:b[21]=6;b[22]=5;b[7]=-6
    elif k=="go":
        if goal=="capture2":
            b[39]=b[41]=2
            for i in (30,32,48,50):b[i]=1
        else:
            b[40]=2
            for i in (31,39,49):b[i]=1
            goal="capture"
    elif k=="shogi":
        if goal=="win2":b[20]=8;b[3]=5;b[4]=7;b[0]=-8
        else:
            b[76]=8;b[4]=-8;b[40]=7;b[41]=-5;b[31]=-4
            goal="capture"
    else:
        if goal=="win2":b[95]=1;b[21]=11;b[1]=-1;b[89]=-3
        else:
            b[95]=1;b[34]=1+2;b[37]=-1;b[13]=-3
            goal="win"
    g=build(d);sol=solutions(k,g,goal)
    require(bool(sol),"No s'ha pogut generar un repte verificat.")
    return d,goal,sol
def archive_challenge(record):
    import ratlla_replay as rp
    k=record["kind"];g=rp.load_initial(record)
    # Bounded deterministic candidate search; only exact one-move objectives.
    for i,m in enumerate(record["moves"][:48]):
        if i>=4 and i%4==0 and not g.winner and not g.draw:
            for goal in ("win","capture"):
                if goal=="capture" and k not in ("go","chess","shogi"):continue
                try:
                    d=from_game(k,g);h=build(d);s=solutions(k,h,goal)
                    if s and len(s)<len(moves(k,h)):return d,goal,s
                except ValueError:pass
        rp.apply_record(k,g,m)
    raise ValueError("No s’ha trobat cap objectiu verificable a la partida.")


def missed_challenge(record,deadline=None):
    """Find a missed, provable immediate objective on the recorded player's turn.
    A missed capture is an opportunity, not necessarily a strategic mistake.
    Reject positions whose portable representation changes the legal solutions.
    """
    import time
    import ratlla_replay as rp
    import ratlla_training as tr
    k=record["kind"];side=record.get("side")
    require(k in ac.GAMES and side is not None,"Cal una partida amb color del jugador conegut.")
    deadline=time.monotonic()+.45 if deadline is None else deadline
    g=rp.load_initial(record)
    for i,raw in enumerate(record["moves"][:60]):
        if time.monotonic()>=deadline:break
        m=rp.decode_move(raw)
        if g.winner or g.draw:break
        if g.turn==side and m is not None:
            goals=["capture"] if k=="go" else ["win"]
            if k in ("c4","morris") and tr.threat(k,tr.flip(k,g))>=6:goals.append("defend")
            if k in ("chess","shogi"):goals.append("capture")
            for goal in goals:
                if time.monotonic()>=deadline:break
                if qualifies(k,g,m,goal):continue
                try:
                    d=from_game(k,g);h=build(d)
                    if set(moves(k,g))!=set(moves(k,h)):continue
                    s=solutions(k,h,goal)
                    if s and set(s)==set(solutions(k,g,goal)) and m not in s:
                        return d,goal,s,i+1
                except (ValueError,TypeError,KeyError,IndexError):continue
        rp.apply_record(k,g,raw)
    raise ValueError("No s’ha trobat cap oportunitat verificable en aquesta partida.")
