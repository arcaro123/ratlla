"""Export deterministic legal positions from the actual RATLLA client for server parity tests."""
import json,os,random,sys
from pathlib import Path
os.environ["SDL_VIDEODRIVER"]="dummy"
os.environ["SDL_AUDIODRIVER"]="dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"]="1"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import main
import ratlla_academy as ac
rng=random.Random(5321)
def side(k,v):
    if v is None:return None
    return (v-1) if k=="c4" else int(v!=("B" if k=="go" else "W"))
def state(k,g):
    if k=="c4":board=[g.grid[c][r] for r in range(5,-1,-1) for c in range(7)]
    elif k=="morris":board=[0 if g.board[p] is None else side(k,g.board[p])+1 for p in main.POINTS_CONFIG]
    else:board=g.board[:]
    return {"board":board,"winner":side(k,g.winner),"draw":bool(g.draw),"side":side(k,g.turn),"terminal":bool(g.winner or g.draw)}
def invalid(k,g,moves):
    if k=="c4":pool=list(range(7))+[-1,7]
    elif k=="go":pool=list(range(81))+[-1,81]
    elif k=="morris":pool=[(None,t) for t in range(24)]+[(s,t) for s in range(24) for t in range(24)]
    elif k=="chess":pool=[(s,t,0,0) for s in range(64) for t in range(64)]
    else:pool=[(s,t,0) for s in range(-7,81) for t in range(81)]
    legal=set(moves);bad=[x for x in pool if x not in legal]
    return rng.sample(bad,min(3,len(bad)))
games=[]
for k in ac.GAMES:
    for game in range(6):
        g=main.Morris(track=True) if k=="morris" else ac.fresh(k)
        steps=[]
        for ply in range(55):
            moves=ac.legal(k,g)
            if k=="go" and not(g.winner or g.draw):moves=moves+[None]
            if not moves or g.winner or g.draw:break
            options=[m for m in moves if m is not None] or moves
            # Explicit two passes in selected Go games to validate scoring.
            m=None if k=="go" and game%2==0 and ply>=24 else rng.choice(options)
            bad=invalid(k,g,moves)
            legal=moves if k in ("chess","shogi") and ply%5==0 else None
            if k=="go" and m is None:g.pass_move(g.turn)
            else:ac.play(k,g,m)
            steps.append({"move":m,"invalid":bad,"legal":legal,"state":state(k,g)})
        games.append({"kind":k,"steps":steps})
out=Path(sys.argv[1]);out.write_text(json.dumps(games,separators=(",",":")))
print(f"Exported {len(games)} client games and {sum(len(g['steps']) for g in games)} legal positions.")
