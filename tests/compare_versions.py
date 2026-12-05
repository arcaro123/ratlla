"""Compare exact legal engine behaviour and save compatibility before and after refactoring."""
import copy, hashlib, json, os, random, statistics, sys, time
from pathlib import Path
os.environ["SDL_VIDEODRIVER"]="dummy"
os.environ["SDL_AUDIODRIVER"]="dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"]="1"
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();mode=sys.argv[3]
sys.path.insert(0,str(root))
os.chdir(root)
start=time.perf_counter()
import main
import ratlla_academy as ac
import ratlla_stratego as st
import ratlla_sidebar as side
import ratlla_home as home
import ratlla_observer as obs
import ratlla_real_exercises as rx
import ratlla_coach_roles as roles
import_ms=(time.perf_counter()-start)*1000
out.mkdir(parents=True,exist_ok=True)
def canon(v):
    if isinstance(v,dict):return sorted([[canon(k),canon(x)] for k,x in v.items()],key=lambda p:repr(p[0]))
    if isinstance(v,set):return sorted([canon(x) for x in v],key=repr)
    if isinstance(v,(tuple,list)):return [canon(x) for x in v]
    if isinstance(v,main.Rules):return canon(v.to_dict())
    return v
def digest(v):
    return hashlib.sha256(json.dumps(canon(v),ensure_ascii=False,sort_keys=True).encode()).hexdigest()
rng=random.Random(631)
records={}
for k in ac.GAMES:
    results=[]
    for run in range(12):
        g=ac.fresh(k)
        if k=="morris":g=main.Morris(main.Rules((5,7,9)[run%3],run%2==0,run%3==0),True)
        rows=[]
        for ply in range(35):
            moves=ac.legal(k,g)
            rows.append([digest(g.snapshot()),sorted(map(repr,moves)),str(g.winner),g.draw])
            if not moves or g.winner or g.draw:break
            m=rng.choice(moves)
            before=digest(g.snapshot());ac.play(k,g,m)
            if ply%7==3:
                assert g.undo_one() and digest(g.snapshot())==before,(k,ply)
                ac.play(k,g,m)
        results.append(digest(rows))
    records[k]=results
# Stratego: identical legal setup and play from deterministic seed, including hidden view.
for run in range(5):
    g=st.Game(run+99);rows=[]
    for i in range(30):
        moves=g.legal(g.turn)
        if g.winner or g.draw or not moves:break
        assert g.play(*rng.choice(moves))
        rows.append(digest([g.board,g.revealed,g.moved,g.winner,g.draw,g.turn]))
    records.setdefault("stratego",[]).append(digest(rows))
# Old saved data fixture with slots, owned/equipped items, scores, academy and real exercises.
fixture=out/"original-save.json"
main.SAVE_FILE=str(out/("save-"+mode+".json"))
if mode=="before":
    save=main.default_save();save["points"]=12000
    save["academy"]=ac.normalize({"coach":True},12000)
    save["difficulty"]="impossible"
    save["preferences_v7"]={"sound":False,"volume":27,"motion":False}
    save["items"]={"hints":2,"undos":3,"double":1}
    save["clean_wins"]=3;save["achievements"]=["clean10"]
    save["records"]["c4"]["hard"]=[3,2,1]
    save["dino_best"]=123;save["dino_profile"]["runs"]=7
    save["mine_profile"]["wins"]["mine_easy"]=2
    for cat,table in (("boards",main.BOARD_THEMES),("pieces",main.PIECE_STYLES),("marks",main.MARK_STYLES),("fx",main.FX_STYLES)):
        key=list(table)[1];save["owned"][cat].append(key);save["equipped"][cat]=key
    for i,k in enumerate(ac.GAMES):
        g=ac.fresh(k);ac.play(k,g,ac.legal(k,g)[0])
        save["slots"][i]={"kind":k,"mode":"bot","difficulty":"hard","human_first":True,"assisted":False,"hinted":False,"date":"05/12/2026 12:00","moves":g.move_count,"game":main.encode_state(g.__dict__)}
    g=main.Connect4()
    for c in (0,6,1,6,2):g.drop(c,g.turn)
    p=rx.candidate("c4",g,5,6,"2026-12-05")
    assert p
    save["academy"]["real_exercises"]["items"]=[p]
    save["academy"]["observations"]["c4"]["games"]=1
    save["academy"]["observations"]["c4"]["metrics"]={"block":{"good":0,"issue":1,"observed":0,"note":"error real"}}
    save["academy"]["coach_roles"]["selected"]="advanced"
    fixture.write_text(json.dumps(save,ensure_ascii=False),encoding="utf-8")
main.SAVE=main.default_save()
Path(main.SAVE_FILE).write_text(fixture.read_text(encoding="utf-8"),encoding="utf-8")
main.SAVE=main.load_save()
assert main.SAVE["points"]==12000 and main.SAVE["academy"]["coach"]
assert main.SAVE["difficulty"]=="impossible" and main.SAVE["preferences_v7"]["volume"]==27
assert main.SAVE["records"]["c4"]["hard"]==[3,2,1] and main.SAVE["items"]["undos"]==3
assert main.SAVE["academy"]["real_exercises"]["items"] and main.SAVE["academy"]["coach_roles"]["selected"]=="advanced"
for i,k in enumerate(ac.GAMES):
    app=main.App();main.load_slot(app,i)
    assert app.kind==k and app.game.move_count==1 and app.slot==i,(k,app.kind)
main.write_save()
loaded=main.load_save()
for name in ("points","difficulty","rules","slots","owned","equipped","backgrounds","items","records","preferences_v7","mine_profile","dino_profile","academy"):
    assert loaded[name]==main.SAVE[name],name
# Real arcade engines and sidebar geometry on desktop/landscape/portrait.
g=main.MinesRun();random.seed(123);g.reveal(0)
assert g.started and 0 in g.opened
safe,mines=obs.mine_visible(g);assert not safe&mines
d=main.DinoRun();assert hasattr(d,"jump") and hasattr(d,"hazards")
for sz in ((1080,850),(1920,1080),(390,844),(844,390)):
    outer,content,sidebar=side.layout(sz,(700,750))
    assert content[0]>=sidebar[0]+sidebar[2] and content[0]+content[2]<=sz[0] and content[1]+content[3]<=sz[1]
# Same headless device, same data, identical screen render path.
app=main.App();app.state="main"
start=time.perf_counter();app.draw();main.present(app);first_ms=(time.perf_counter()-start)*1000
main.pygame.image.save(main.DISPLAY,str(out/("library-"+mode+".png")))
times=[]
for i in range(60):
    start=time.perf_counter();app.draw();main.present(app);times.append((time.perf_counter()-start)*1000)
if mode=="after":
    from ratlla_cache import SurfaceCache
    cache=SurfaceCache(2,2048)
    for k in range(2):cache[k]=main.pygame.Surface((8,8))
    cache[0];cache[2]=main.pygame.Surface((8,8));assert 0 in cache and 1 not in cache and 2 in cache
    cache.clear();assert cache.bytes==0
    assert "ratlla_legacy_covers" not in sys.modules and "ratlla_legacy_landscapes" not in sys.modules
    assert main.Connect4.__module__=="ratlla_engine_c4" and main.Go.__module__=="ratlla_engine_go"
    assert main.Chess.__module__=="ratlla_engine_chess" and main.Shogi.__module__=="ratlla_engine_shogi"
data={"engine_hashes":records,"import_ms":round(import_ms,2),"first_frame_ms":round(first_ms,2),"median_frame_ms":round(statistics.median(times),2),"main_bytes":(root/"main.py").stat().st_size}
(out/(mode+".json")).write_text(json.dumps(data,indent=2))
if mode=="after":
    old=json.loads((out/"before.json").read_text())
    assert old["engine_hashes"]==data["engine_hashes"],"Engine regression detected"
    print("65 seeded engine scenarios match the pre-refactor implementation; saved data round-trip passed.")
    print("Performance comparison:",json.dumps({k:[old[k],data[k]] for k in ("main_bytes","import_ms","first_frame_ms","median_frame_ms")}))
