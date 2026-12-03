"""Run academy tests against the actual game rules and persistence helpers."""
import os
os.environ["SDL_VIDEODRIVER"]="dummy"
os.environ["SDL_AUDIODRIVER"]="dummy"
import main
import ratlla_academy as a
import copy
assert not a.normalize({},999)["unlocked"]
assert a.normalize({},1000)["unlocked"]
s={"points":5000,"academy":a.normalize({},5000)}
assert a.buy(s) and s["points"]==0 and s["academy"]["coach"]
assert not a.buy(s) and s["points"]==0
assert a.normalize(s["academy"],0)["unlocked"]
for k in a.GAMES:
    g,r=a.exercise(k,"best",1248)
    before=copy.deepcopy(g.snapshot())
    assert len(r)>=3 and all(m in a.legal(k,g) for m,_ in r),k
    ranked=a.rank(k,g,True)
    assert ranked and ranked==sorted(ranked,key=lambda t:-t[1]),k
    assert g.snapshot()==before,k
    assert all(a.notation(k,m) for m,_ in ranked),k
    main.select_screen(False)
    a.board(a.painter(),k,g)
    app=main.App();app.state="academy_round";app._ac_kind=k;app._ac_mode="best"
    app._ac_board=g;app._ac_rank=r;app._ac_options=[m for m,_ in r[:5]]
    app._ac_index=1;app._ac_score=0;app._ac_answer=None;app._ac_done=False
    a.draw_academy(app)
    a.answer(app,r[0][0]);a.answer(app,r[0][0])
    assert app._ac_score==1
    a.draw_academy(app)
print("Academy unlock, purchase, legal rankings, unchanged boards and all five renderers passed.")
