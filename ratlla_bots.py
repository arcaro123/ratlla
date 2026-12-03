"""Stronger objective-driven opponents for all four difficulty levels.

All moves are legal; no changes to human rules or hidden advantages.
Time budgets cap search on browser and native builds.
"""
import math
import time

LEVELS=("easy","medium","hard","impossible")
def install(N):
    web=N["HAS_JS"]
    params=N["BOT_PARAMS"]
    # No blind random blunders at any difficulty. Search depth and time
    # distinguish the levels, with tactical checks even at easy.
    def cfg(times,depths):
        return {k:dict(think=t if web else t*1.35,max_depth=d,blunder=0) for k,t,d in zip(LEVELS,times,depths)}
    params["morris"]=cfg((.09,.32,.9,2.4),(2,5,12,40))
    params["c4"]=cfg((.10,.36,1.0,2.8),(2,5,13,42))
    params["chess"]=cfg((.12,.42,1.15,3.0),(2,4,7,12))
    params["go"]={k:dict(think=t if web else t*1.25,blunder=0,playouts=i>0,top=n) for i,(k,t,n) in enumerate(zip(LEVELS,(.12,.42,1.0,2.6),(3,5,9,14)))}
    params["shogi"]={k:dict(depth=d,blunder=0,think=t if web else t*1.35) for k,d,t in zip(LEVELS,(2,3,5,8),(.15,.55,1.35,3.1))}
    N["HINT_PARAMS"].update({k:params[k]["impossible"] for k in params})
    N["LEVEL_INFO"].update({
        "easy":("FÀCIL","Ataca i bloqueja amenaces bàsiques"),
        "medium":("MITJÀ","Planifica diverses jugades"),
        "hard":("DIFÍCIL","Estratègia i cerca profunda"),
        "impossible":("IMPOSSIBLE","Màxima força del motor local"),
    })
    INF=N["INF"];WIN=N["WIN"];Timeout=N["Timeout"]
    C4=N["C4Bot"];Morris=N["Bot"];Chess=N["ChessBot"];Shogi=N["ShogiBot"];Go=N["GoBot"]
    H=N["C4_H"];ROWS=N["C4_ROWS"];COLS=N["C4_COLMASK"];ORDER=N["C4_ORDER"];has4=N["c4_has4"]
    # Connect Four: prune moves which give the opponent a win on its next
    # turn. Iterative deepening keeps a fully searched result on timeout.
    def c4_moves(mask):
        return [(c,(mask+(1<<(c*H)))&COLS[c]) for c in ORDER if not mask&(1<<(c*H+ROWS-1))]
    board_mask=sum(((1<<ROWS)-1)<<(c*H) for c in ORDER)
    def winning_cells(p,mask):
        spots=(p<<1)&(p<<2)&(p<<3)
        for d in (H,H-1,H+1):
            pairs=(p<<d)&(p<<(2*d))
            spots|=(pairs&(p<<(3*d)))|(pairs&(p>>d))
            pairs=(p>>d)&(p>>(2*d))
            spots|=(pairs&(p<<d))|(pairs&(p>>(3*d)))
        return spots&board_mask&~mask
    def c4_safe(me,opp,mask,moves):
        wins=winning_cells(opp,mask)
        forced=[(c,b) for c,b in moves if wins&b]
        if len(forced)>1:return []
        candidates=forced or moves
        # A move immediately below a winning square lets the opponent land there.
        return [(c,b) for c,b in candidates if not ((wins>>1)&b)]
    def c4_nega(self,me,opp,mask,depth,alpha,beta,ply):
        self.nodes+=1
        if self.nodes&63==0 and time.time()>self.deadline:raise Timeout
        moves=c4_moves(mask)
        if not moves:return 0
        if any(has4(me|b) for _,b in moves):return WIN-ply
        safe=c4_safe(me,opp,mask,moves)
        if not safe:return -WIN+ply+1
        if depth<=0:return self.evaluate(me,opp)
        key=(me,mask);a0,b0=alpha,beta
        hit=self.tt.get(key)
        if hit and hit[0]>=depth:
            flag,val=hit[1:3]
            if flag==0:return val
            if flag==1:alpha=max(alpha,val)
            else:beta=min(beta,val)
            if alpha>=beta:return val
        best=-INF
        if len(safe)>1:
            safe.sort(key=lambda cb:(-winning_cells(me|cb[1],mask|cb[1]).bit_count(),ORDER.index(cb[0])))
        for c,b in safe:
            v=-c4_nega(self,opp,me|b,mask|b,depth-1,-beta,-alpha,ply+1)
            best=max(best,v);alpha=max(alpha,v)
            if alpha>=beta:break
        if abs(best)<WIN-100 and len(self.tt)<180000:
            self.tt[key]=(depth,2 if best<=a0 else 1 if best>=b0 else 0,best)
        return best
    def c4_choose(self,g,pl):
        me=opp=0
        for c,col in enumerate(g.grid):
            for r,v in enumerate(col):
                if v==pl:me|=1<<(c*H+r)
                elif v:opp|=1<<(c*H+r)
        mask=me|opp;moves=c4_moves(mask)
        if not moves:return None
        for c,b in moves:
            if has4(me|b):return c
        safe=c4_safe(me,opp,mask,moves)
        moves=safe or moves
        if len(moves)==1:return moves[0][0]
        self.tt={};self.nodes=0;self.deadline=time.time()+self.think
        best=moves[0][0]
        for depth in range(1,self.max_depth+1):
            current=None;value=-INF;alpha=-INF
            try:
                for c,b in moves:
                    if time.time()>self.deadline:raise Timeout
                    sc=-c4_nega(self,opp,me|b,mask|b,depth-1,-INF,-alpha,1)
                    if sc>value:current,value=c,sc
                    alpha=max(alpha,sc)
            except Timeout:break
            best=current
            moves.sort(key=lambda cb:cb[0]!=best)
            if abs(value)>=WIN-100:break
        return best
    C4.nega=c4_nega;C4.choose=c4_choose

    # Morris: evaluate exact immediate victories, including movement phase.
    # A move that leaves an immediate win is not considered if a safe move exists.
    def morris_wins(self,pl,moves=None):
        out=[]
        for m in self.moves(pl) if moves is None else moves:
            won=self.apply(pl,m);self.undo(pl,m)
            if won:out.append(m)
        return out
    def morris_nega(self,pl,depth,alpha,beta,ply):
        self.nodes+=1
        if self.nodes&31==0 and time.time()>self.deadline:raise Timeout
        opp=3-pl;moves=self.moves(pl)
        if not moves:return -WIN+ply
        wins=morris_wins(self,pl,moves)
        if wins:return WIN-ply
        enemy=self.win_points(opp)
        if depth<=0:
            return self.evaluate(pl)-18*len(enemy)
        if enemy:
            safe=[]
            for m in moves:
                self.apply(pl,m)
                try:
                    if not self.win_points(opp):safe.append(m)
                finally:self.undo(pl,m)
            if safe:moves=safe
            else:
                # A line heuristic can overstate mobility in uncommon rules;
                # use actual legal winning moves to verify forced losses.
                safe=[]
                for m in moves:
                    self.apply(pl,m)
                    try:
                        if not morris_wins(self,opp):safe.append(m)
                    finally:self.undo(pl,m)
                if safe:moves=safe
                else:return -WIN+ply+1
        moves.sort(key=lambda m:-self.order(pl,m))
        best=-INF
        for m in moves:
            self.apply(pl,m)
            try:v=-morris_nega(self,opp,depth-1,-beta,-alpha,ply+1)
            finally:self.undo(pl,m)
            best=max(best,v);alpha=max(alpha,v)
            if alpha>=beta:break
        return best
    def morris_choose(self,g,role):
        pl=1 if role=="W" else 2;opp=3-pl
        self.fly=g.rules.fly;self.lines,self.lop,self.adj=N["idx_tables"](g.rules)
        self.b=[0 if g.board[p] is None else 1 if g.board[p]=="W" else 2 for p in N["POINTS_CONFIG"]]
        self.unp={1:g.unplaced["W"],2:g.unplaced["B"]}
        moves=self.moves(pl)
        if not moves:return None
        wins=morris_wins(self,pl,moves)
        if wins:return wins[0]
        safe=[]
        for m in moves:
            self.apply(pl,m)
            try:
                if not morris_wins(self,opp):safe.append(m)
            finally:self.undo(pl,m)
        moves=safe or moves
        moves.sort(key=lambda m:-self.order(pl,m))
        best=moves[0];self.nodes=0;self.deadline=time.time()+self.think
        hist=getattr(g,"history",{})
        for depth in range(1,self.max_depth+1):
            value=-INF;current=best;alpha=-INF
            try:
                for m in moves:
                    if time.time()>self.deadline:raise Timeout
                    count=hist.get(self.key_after(pl,m),0)
                    self.apply(pl,m)
                    try:v=-morris_nega(self,opp,depth-1,-INF,-alpha,1)
                    finally:self.undo(pl,m)
                    if count>=2:v=0
                    elif count:v-=3*count
                    if v>value:current,value=m,v
                    alpha=max(alpha,v)
            except Timeout:break
            best=current;moves.sort(key=lambda m:m!=best)
            if abs(value)>=WIN-100:break
        return best
    Morris.nega=morris_nega;Morris.choose=morris_choose

    # Chess: quiescence must search all legal evasions when in check, not
    # only captures. This prevents false evaluations near tactical threats.
    def chess_qs(self,pos,alpha,beta,ply):
        self.nodes+=1
        if self.nodes&63==0 and time.time()>self.deadline:raise Timeout
        checked=pos.in_check()
        if ply>=10:return self.evaluate(pos)
        if not checked:
            stand=self.evaluate(pos)
            if stand>=beta:return stand
            alpha=max(alpha,stand)
        side=pos.side;ki=0 if side==1 else 1
        found=False
        for m in self.order(pos,pos.gen(not checked)):
            rec=pos.make(m)
            try:
                if pos.attacked(pos.kpos[ki],-side):continue
                found=True
                sc=-chess_qs(self,pos,-beta,-alpha,ply+1)
            finally:pos.unmake(rec)
            if sc>=beta:return sc
            alpha=max(alpha,sc)
        if checked and not found:return -N["CH_MATE"]+ply
        return alpha
    Chess.qs=chess_qs

    # Shogi: material alone makes the bot aimless in quiet positions.
    # Reward development, king shelter, central activity and coordinated hands.
    sv=N["SH_VALUE"]
    def shogi_init(self,depth=2,blunder=0,think=.8):
        self.depth=depth;self.blunder=blunder;self.think=think
    def shogi_eval(self,g):
        value=0
        for i,v in enumerate(g.board):
            if not v:continue
            s=1 if v>0 else -1;p=abs(v);r,c=divmod(i,9)
            advance=8-r if s==1 else r
            central=4-abs(4-c)
            bonus=0
            if p==8:
                bonus=-advance*9+sum(9 for j in (i-1,i+1,i-9,i+9) if 0<=j<81 and g.board[j]*s>0 and abs(j%9-c)<=1)
            else:bonus=central*5+advance*(4 if p in (1,2,3,4) else 2)
            value+=s*(sv[p]+bonus)
        value+=sum(side*sum(int(sv[p]*1.05)*n for p,n in hand.items()) for side,hand in g.hands.items())
        return value*g.side
    def shogi_search(self,g,depth,alpha,beta,deadline,ply=0):
        if time.monotonic()>deadline:raise TimeoutError
        checked=g.checked(g.side)
        if depth<=0 and not checked:return self.evaluate(g)
        if depth<=-2:return self.evaluate(g)
        moves=g.legal_moves()
        if not moves:return -100000+ply
        for m in self.ordered(g,moves):
            rec=g.make(m)
            try:v=-shogi_search(self,g,depth-1,-beta,-alpha,deadline,ply+1)
            finally:g.unmake(rec)
            if v>=beta:return v
            alpha=max(alpha,v)
        return alpha
    def shogi_choose(self,g,role=None):
        moves=self.ordered(g,g.legal_moves())
        if not moves:return None
        # Always finish a shallow static pass before timed deepening.
        best=moves[0];value=-INF
        for m in moves:
            rec=g.make(m)
            try:v=-self.evaluate(g)
            finally:g.unmake(rec)
            if v>value:best,value=m,v
        deadline=time.monotonic()+self.think
        moves.sort(key=lambda m:m!=best)
        for depth in range(1,self.depth+1):
            val=-INF;candidate=best
            try:
                for m in moves:
                    rec=g.make(m)
                    try:score=-shogi_search(self,g,depth-1,-INF,-val,deadline,1)
                    finally:g.unmake(rec)
                    if score>val:val,candidate=score,m
            except TimeoutError:break
            best=candidate;moves.sort(key=lambda m:m!=best)
            if abs(val)>=99000:break
        return best
    Shogi.__init__=shogi_init;Shogi.evaluate=shogi_eval;Shogi.search=shogi_search;Shogi.choose=shogi_choose

    # Go: choose based on actual liberties, connected groups, influence
    # and adversarial replies, not noisy random playouts.
    NB=N["GO_NB"];group=N["go_group"];play=N["go_play"];area=N["go_area"]
    def go_score(board,color):
        seen=set();score=0.0
        for i,v in enumerate(board):
            if v and i not in seen:
                g,libs=group(board,i);seen.update(g)
                n=len(g);l=len(libs);sign=1 if v==color else -1
                score+=sign*(n*2.0+min(l,6)*.8-(n*5 if l==1 else n*1.1 if l==2 else 0))
            elif not v:
                # Influence around empty intersections; isolated holes are
                # not counted as certain territory.
                near=sum(1 if board[j]==color else -1 if board[j] else 0 for j in NB[i])
                score+=max(-2,min(2,near))*.45
        return score
    def go_candidates(board,color,history):
        cand=[]
        for i,v in enumerate(board):
            if v:continue
            res=play(board,i,color)
            if not res or tuple(res[0]) in history:continue
            nb,cap=res
            if not cap and all(board[j]==color for j in NB[i]):continue
            g,libs=group(nb,i);r,c=divmod(i,9);edge=min(r,c,8-r,8-c)
            value=go_score(nb,color)+cap*3.5+(.7 if edge in (2,3) else -.5 if edge==0 else 0)
            if len(libs)==1:value-=4+len(g)*3
            cand.append((value,i,nb))
        return sorted(cand,key=lambda q:(-q[0],q[1]))
    def go_choose(self,g,role):
        color=1 if role=="B" else 2
        if g.passes:
            b,w=area(g.board)
            if (b>w+g.KOMI)==(color==1):return None
        deadline=time.monotonic()+self.think
        candidates=go_candidates(g.board,color,g.history)
        if not candidates:return None
        best=candidates[0][1]
        if not self.playouts:return best
        values=[]
        for v,i,nb in candidates[:self.top]:
            if time.monotonic()>deadline:break
            replies=go_candidates(nb,3-color,g.history|{tuple(nb)})
            counter=-replies[0][0] if replies else go_score(nb,color)
            value=v*.45+counter*.55
            values.append((value,i,nb,replies))
        if not values:return best
        values.sort(key=lambda q:-q[0]);best=values[0][1]
        if self.top>=9:
            deeper=[]
            for v,i,nb,replies in values[:min(5,len(values))]:
                if time.monotonic()>deadline:break
                worst=None;complete=True
                for _,j,rb in replies[:3]:
                    if time.monotonic()>deadline:complete=False;break
                    responses=go_candidates(rb,color,g.history|{tuple(nb),tuple(rb)})
                    val=responses[0][0] if responses else go_score(rb,color)
                    worst=val if worst is None else min(worst,val)
                if complete:deeper.append((v*.5+(worst if worst is not None else v)*.5,i))
            if deeper:best=max(deeper)[1]
        return best
    Go.choose=go_choose
