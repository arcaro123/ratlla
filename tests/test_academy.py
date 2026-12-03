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
assert tuple(a.DIFF_LABELS)==a.DIFFICULTIES
assert [a.DIFF_LABELS[d] for d in a.DIFFICULTIES]==["Fàcil","Mitjà","Difícil","Impossible"]
for k in a.GAMES:
    profiles=[a.challenge_profile(k,d,stage) for d in a.DIFFICULTIES for stage in range(1,6)]
    assert [p["step"] for p in profiles]==list(range(20))
    assert all(x["lo"]<=y["lo"] and x["hi"]<=y["hi"] for x,y in zip(profiles,profiles[1:])),k
    assert profiles[0]["assist"] and not profiles[4]["assist"] and profiles[-1]["expert"],k
    g,r=a.exercise(k,"best",1248,"medium")
    for difficulty in ("easy","hard","impossible"):
        candidate,ranking=a.exercise(k,"tactics",1248,difficulty,5)
        assert ranking and all(m in a.legal(k,candidate) for m,_ in ranking), (k,difficulty)
    assert a.turn_info(k,g)[0] in ("Blanques","Negres","Vermelles","Daurades")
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
    # Simulate the real board clicks, including source/destination and promotion.
    move=r[0][0]
    assert a.board_hit(k,(-1,-1)) is None
    if k in ("go","c4"):
        hit=a.board_hit(k,a.board_point(k,move))
        assert hit==move
        a.choose_point(app,hit)
    else:
        source,dest=move[:2]
        if source is not None:
            if source<0:
                assert source in [v for v,_ in a.hand_rows(app)]
                a.select_source(app,source)
            else:
                hit=a.board_hit(k,a.board_point(k,source))
                assert hit==source
                a.choose_point(app,hit)
            assert app._ac_selected==source
        hit=a.board_hit(k,a.board_point(k,dest))
        assert hit==dest
        a.choose_point(app,hit)
        if getattr(app,"_ac_pending",[]):
            assert move in app._ac_pending
            a.answer(app,move)
    assert app._ac_answer==(move,True),k
    assert app._ac_played_board.snapshot()!=before,k
    assert g.snapshot()==before,k
    a.answer(app,move)
    assert app._ac_score==1
    a.draw_academy(app)
print("Academy unlock, purchase, legal rankings, unchanged boards and all five renderers passed.")
