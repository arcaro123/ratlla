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
    # Retry restores exactly the original board, not a new random exercise.
    a.retry_question(app)
    assert app._ac_answer is None and app._ac_played_board is None
    assert app._ac_board.snapshot()==before and app._ac_index==1
    a.answer(app,move)
    assert app._ac_score==1, "retry cannot duplicate the first-attempt score"
    # A revealed answer never earns a point, including after a retry.
    app._ac_score=0;app._ac_attempts=0;app._ac_revealed=False
    a.reset_attempt(app)
    a.solve_question(app)
    assert app._ac_showing_solution and app._ac_answer==(move,True)
    assert app._ac_score==0 and app._ac_played_board.snapshot()!=before
    a.draw_academy(app)
    a.retry_question(app)
    a.answer(app,move)
    assert app._ac_score==0 and app._ac_board.snapshot()==before
    wrong=next((m for m,v in r if v<r[0][1]-1e-6),None)
    if wrong is not None:
        app._ac_attempts=0;app._ac_revealed=False
        a.reset_attempt(app)
        a.answer(app,wrong)
        assert not app._ac_answer[1] and app._ac_score==0
        a.draw_academy(app)
        a.solve_question(app)
        assert app._ac_showing_solution and app._ac_score==0
    # The final exercise remains repeatable until the user presses Acabar.
    app._ac_index=5;app._ac_done=False
    a.retry_question(app)
    a.answer(app,move)
    assert not app._ac_done
    a.retry_question(app)
    assert app._ac_answer is None and app._ac_index==5
print("Academy unlock, purchase, legal rankings, unchanged boards and all five renderers passed.")

# Coach matches are separate from regular games and persist per-game learning.
import ratlla_training as trainer
raw=a.normalize({"coach":True,"training":{"chess":{"moves":4,"best":2,"attacks":3,"attack_good":1,"last_attack":"test"}}},0)
assert raw["training"]["chess"]["moves"]==4
assert raw["training"]["go"]["moves"]==0
assert trainer.weak(raw["training"]["chess"])=="attack"
saved=main.SAVE.get("academy")
main.SAVE["academy"]=a.normalize({"coach":True},0)
old_write=a.A["write_save"]
a.A["write_save"]=lambda:None
try:
    for k in a.GAMES:
        app=main.App();app.state="academy_coach";app._ac_kind=k
        main.select_screen(False)
        trainer.draw_training(app)
        trainer.start(app)
        assert app.state=="academy_training"
        trainer.draw_training(app)
        before=copy.deepcopy(app._ac_board.snapshot())
        moves=a.legal(k,app._ac_board)
        assert moves
        trainer.submit(app,moves[0])
        assert trainer.profile(k)["moves"]==1,k
        assert app._ac_board.snapshot()!=before,k
        assert app._tr_review and app._tr_lesson,k
        assert app._tr_lesson["detail"] and app._tr_lesson["advice"],k
        assert trainer.profile(k)["last_lesson"],k
        trainer.draw_training(app)
        app._tr_review_best=True
        trainer.draw_training(app)
        trainer.close_lesson(app)
        if app.state=="academy_training":
            app._tr_ready=0
            trainer.update_training(app)
        trainer.draw_training(app)
        trainer.finish(app)
        assert app.state=="academy_report"
        assert trainer.profile(k)["games"]==1,k
        trainer.finish(app)
        assert trainer.profile(k)["games"]==1,k
        trainer.draw_training(app)
        restored=a.normalize(main.SAVE["academy"],0)
        assert restored["training"][k]["moves"]==1,k
finally:
    a.A["write_save"]=old_write
    if saved is None:main.SAVE.pop("academy",None)
    else:main.SAVE["academy"]=saved
print("Adaptive coach matches, reports and persistent profiles passed.")

# Concrete defensive feedback: failing to block an immediate Connect Four win.
g=a.fresh("c4")
for m in (0,6,1,6,2,5):a.play("c4",g,m)
# Red has a winning move; switch to yellow to test failure to block it.
g.turn=2
ranked=[(3,10),(4,0)]
L=trainer.lesson("c4",g,4,ranked)
assert L["title"]=="Error de defensa" and "Columna 4" in L["detail"],L

# Difficulty opponents always take immediate wins or block one-move losses.
for level in main.LEVELS:
    for k in ("morris","c4","chess","go","shogi"):
        params=main.BOT_PARAMS[k][level]
        assert params["blunder"]==0,(k,level)
        bot=main.make_bot(k,params)
        g=a.fresh(k)
        before=copy.deepcopy(g.snapshot())
        move=bot.choose(g,g.turn)
        assert move in a.legal(k,g) or (k=="go" and move is None),(k,level,move)
        assert before==g.snapshot(),(k,level)
    g=a.fresh("c4")
    for m in (0,6,1,6,2):a.play("c4",g,m)
    bot=main.make_bot("c4",main.BOT_PARAMS["c4"][level])
    assert bot.choose(g,g.turn)==3,level
    g=a.fresh("c4")
    for m in (0,6,1,6,2,5):a.play("c4",g,m)
    assert bot.choose(g,g.turn)==3,level
print("All difficulty configurations and tactical defenses passed.")

import ratlla_replay as replay
for k in a.GAMES:
    g=a.fresh(k)
    for _ in range(4):
        moves=a.legal(k,g)
        if not moves:break
        a.play(k,g,moves[0])
    before=copy.deepcopy(g.snapshot())
    rec=replay.make_record(k,g,main.FIRST[k],"bot","medium")
    assert rec and len(rec["moves"])==len(g.stack),k
    restored=replay.load_initial(rec)
    for m in rec["moves"]:replay.apply_record(k,restored,m)
    assert replay.position_data(k,g)==replay.position_data(k,restored),k
    assert g.snapshot()==before,k
g=a.fresh("c4")
for m in (0,6,1,6,2,5,3):a.play("c4",g,m)
rec=replay.make_record("c4",g,2,"bot","medium")
app=main.App();app._rp_error=""
replay.select_record(app,rec)
while app.state=="academy_scan":replay.scan_one(app)
assert app.state=="academy_replay" and app._rp_reviews
app._rp_index=next(i for i,L in enumerate(app._rp_reviews) if L["move"]==5 and L["best"]==3)
main.select_screen(False);replay.draw_replay(app)
app._rp_view="best";replay.draw_replay(app)
replay.line_step(app)
assert app._rp_view=="line" and app._rp_line_moves==[3]
replay.draw_replay(app)
replay.line_step(app)
assert len(app._rp_line_moves)==2
replay.branch_start(app)
assert app._ac_board.turn==2 and app.state=="academy_branch"
replay.branch_submit(app,3)
assert app._ac_board.grid[3][0]==2 and g.grid[3][0]==1
replay.draw_replay(app)
replay.branch_finish(app);replay.draw_replay(app)
print("Archived games and independent alternate continuations passed.")

from collections import Counter
import ratlla_stratego as st
g=st.Game(123)
assert len(g.board)==80 and not set(g.board)&st.LAKES
for side in (1,2):
    assert Counter(v for _,(s,v) in g.board.items() if s==side)==Counter(st.COUNTS)
assert st.combat(3,11)==1 and st.combat(1,10)==1 and st.combat(10,1)==1 and st.combat(4,4)==0
for i in range(20):
    if g.winner or g.draw:break
    moves=g.legal(g.turn)
    assert moves
    m=st.choose(g,"impossible") if g.turn==2 else moves[0]
    assert m in moves and g.play(*m)
app=main.App();st.menu(app);st.draw(app);st.setup(app);st.draw(app)
app.state="stratego_play";st.draw(app)
print("Stratego setup, hidden ranks, combat rules and rendering passed.")

# Room entry is a native game panel, accepts only six hexadecimal digits.
import ratlla_online as online
app=main.App()
app._on_input="";online.open_code(app)
for ch in "a1g2BcD9":online.code_key(app,ch)
assert app._on_code_draft=="A12BCD"
online.confirm_code(app)
assert app._on_input=="A12BCD" and not app._on_code_open
online.open_code(app);online.draw_code(app,a.painter(),(-1,-1))
print("Integrated room-code panel passed.")

# Phase 1: use the real engines, no random metrics and no hidden opponent ranks.
import ratlla_observer as obs
g=main.Connect4()
for m in (0,6,1,6,2,5):g.drop(m,g.turn)
before=obs.lean(g)
g.drop(3,g.turn)
assert any(e[:2]==["win","good"] for e in obs.board_events("c4",before,g,3))
g=main.Connect4()
for m in (0,6,1,6,2):g.drop(m,g.turn)
before=obs.lean(g);g.drop(5,g.turn)
assert any(e[:2]==["block","issue"] for e in obs.board_events("c4",before,g,5))
g=st.Game(123);view=obs.stratego_view(g)
for p,(s,r) in list(g.board.items()):
    if s==2 and p not in g.revealed:g.board[p]=(s,(r+1)%12)
assert view==obs.stratego_view(g)
m=main.MinesRun();m.reveal(0)
safe,known=obs.mine_visible(m)
assert not safe&known and not known&m.opened
assert obs.normalize({"c4":{"games":3}})["c4"]["games"]==3
assert a.normalize({"coach":True,"observations":{"c4":{"games":3}}},0)["observations"]["c4"]["games"]==3
# Exercise the real observer screen with a deliberately empty profile.
app=main.App();main.SAVE["academy"]=a.normalize({"coach":True},0)
app.state="academy_observer";app._obs_kind="c4";app._obs_page=0
app.draw()
if os.environ.get("RATLLA_SCREENSHOT"):main.pygame.image.save(main.SCREEN,os.environ["RATLLA_SCREENSHOT"])
# A forced double threat is not counted as an avoidable defensive error.
g=main.Connect4()
for m in (1,6,2,6,3):g.drop(m,g.turn)
before=obs.lean(g);g.drop(5,g.turn)
assert not any(e[:2]==["block","issue"] for e in obs.board_events("c4",before,g,5))
# Exact chess mate in one is recognised without mutating the position.
g=main.Chess.from_fen("7k/5Q2/6K1/8/8/8/8/8 w - - 0 1")
snapshot=g.snapshot()
assert obs.immediate_mate("chess",g) and g.snapshot()==snapshot
print("Phase 1 observer: C4 decisions, hidden ranks, visible mines, persistence and renderer passed.")

# Phase 2: history comes from actual engine decisions, not generated ratings.
import ratlla_strategy_profile as sp
profile=obs.normalize({})["c4"]
assert sp.report("c4",profile)["provisional"] and not sp.report("c4",profile)["strength"]
assert sp.rate({"observed":20}) is None
g=main.Connect4()
for m in (0,6,1,6,2):g.drop(m,g.turn)
before=obs.lean(g);g.drop(5,g.turn)
events=obs.board_events("c4",before,g,5)
assert any(e[:2]==["block","issue"] for e in events)
for n in range(6):
    sp.record_session(profile,"c4",[[6,events,"columna 6"]],f"2026-12-0{n+1}T12:00:00")
    profile["games"]+=1
    for key,status,note in events:
        m=profile["metrics"].setdefault(key,{"good":0,"issue":0,"observed":0,"note":""})
        m[status]+=1;m["note"]=note
assert sp.report("c4",profile)["frequent"][0]=="block"
assert sp.report("c4",profile)["weakness"][0]=="block"
assert sp.evolution(profile)[0][0]==1 and sp.evolution(profile)[1][0]==5
assert obs.normalize({"c4":profile})["c4"]==profile
legacy=obs.normalize({"c4":{"games":12,"metrics":{"block":{"good":8,"issue":2,"observed":3}}}})["c4"]
assert legacy["games"]==12 and not legacy["history"] and sp.concept_state(legacy,"block")=="consolidat"
assert sp.evolution(legacy)==[(0,sp.clean_counts({})),(0,sp.clean_counts({}))]
for k in obs.KINDS:
    assert all(n in obs.LABELS and n in sp.PRACTICE for n in sp.CONCEPTS[k])
app=main.App();main.SAVE["academy"]=a.normalize({"coach":True,"observations":{"c4":profile}},0)
sp.open_profile(app,"c4")
for i in range(4):
    app._sp_view=i;app.draw()
    if os.environ.get("RATLLA_PROFILE_CAPTURE"):
        main.pygame.image.save(main.SCREEN,os.path.join(os.environ["RATLLA_PROFILE_CAPTURE"],f"ratlla-perfil-{i}.png"))
print("Phase 2 strategic profile: real engine evidence, chronological windows, migration and all four renderers passed.")

# Phase 3: actual archived position, multiple equivalent solutions, independent retry.
import ratlla_real_exercises as rx
g=main.Connect4()
for m in (0,6,1,6,2):g.drop(m,g.turn)
before=rx.clone(g)
p=rx.candidate("c4",g,5,6,"2026-12-05")
assert p and p["concept"]=="block" and 3 in rx.answers("c4",g,"block")
assert g.snapshot()==before.snapshot()
app=main.App();main.SAVE["academy"]=a.normalize({"coach":True},0)
rx.add_puzzles([p,p]);assert len(rx.bank()["items"])==1
rx.open_list(app,"c4");app.draw()
assert rx.open_item(app,p);rx.submit(app,5)
assert app._rx_status=="wrong" and app._rx_reply==3
rx.line(app);assert app._rx_display.winner==1
rx.retry(app);rx.submit(app,3);assert app._rx_status=="correct" and p["independent"]==1
rx.solve(app);rx.retry(app);rx.submit(app,3);assert p["independent"]==1
assert rx.normalize(rx.bank())["items"][0]["attempts"]==3
# A full legal board with two immediate winning columns accepts either.
g=main.Connect4()
for m in (1,6,2,6,3,5):g.drop(m,g.turn)
assert {0,4}.issubset(set(rx.answers("c4",g,"win")))
assert rx.candidate("c4",g,0,7,"2026-12-05") is None
# Mine snapshot contains visible numbers only; no hidden mine layout.
g=main.MinesRun();g.reveal(0)
safe,mines=obs.mine_visible(g)
if safe and mines:
    p2=rx.mine_candidate(g,next(iter(mines)),"reveal",safe,mines)
    assert p2 and set(p2["position"])=={"n","opened","flags","numbers"}
    assert rx.answers("mines",rx.load(p2),"safe")
if os.environ.get("RATLLA_PROFILE_CAPTURE"):
    rx.open_list(app,"c4");app.draw()
    main.pygame.image.save(main.SCREEN,os.path.join(os.environ["RATLLA_PROFILE_CAPTURE"],"ratlla-exercicis-llista.png"))
    rx.open_item(app,p);app.draw()
    main.pygame.image.save(main.SCREEN,os.path.join(os.environ["RATLLA_PROFILE_CAPTURE"],"ratlla-exercicis-tauler.png"))
    rx.submit(app,5);app.draw()
    main.pygame.image.save(main.SCREEN,os.path.join(os.environ["RATLLA_PROFILE_CAPTURE"],"ratlla-exercicis-error.png"))
    rx.solve(app);app.draw()
    main.pygame.image.save(main.SCREEN,os.path.join(os.environ["RATLLA_PROFILE_CAPTURE"],"ratlla-exercicis-solucio.png"))
print("Phase 3 real exercises: verified solutions, alternative line, retry, persistence and renderer passed.")

# Phase 4: local role behaviour, persistent evidence and role selection renderer.
import ratlla_coach_roles as roles
main.SAVE["academy"]=a.normalize({"coach":True},0)
app=main.App();app._ac_kind="c4";roles.open_roles(app);app.draw()
if os.environ.get("RATLLA_PROFILE_CAPTURE"):
    main.pygame.image.save(main.SCREEN,os.path.join(os.environ["RATLLA_PROFILE_CAPTURE"],"ratlla-rols.png"))
for r in roles.ROLES:
    app._tr_selected_role=r;trainer.start(app)
    assert app._tr_role==r
    g=app._ac_board
    if g.turn!=app._tr_human:
        app._tr_ready=0;trainer.update_training(app)
    m=a.legal("c4",g)[0]
    trainer.submit(app,m)
    if r in ("observer","advanced"):
        assert not app._tr_review and not roles.live_review(app)
        assert "Sense consells" in roles.live_note(app,"c4")
    elif r=="instructor":assert app._tr_review
    else:assert app._tr_review == (not app._tr_lesson["good"])
    assert app._tr_role_moves==1
    trainer.finish(app)
    roles.open_review(app);app.draw()
    if os.environ.get("RATLLA_PROFILE_CAPTURE") and r=="coach":
        main.pygame.image.save(main.SCREEN,os.path.join(os.environ["RATLLA_PROFILE_CAPTURE"],"ratlla-rols-revisio.png"))
assert len(roles.store()["games"]["c4"]["history"])==4
assert roles.normalize(roles.store())==roles.store()
assert roles.select_focus("c4",{"games":1,"metrics":{"block":{"issue":2}}},trainer.profile("c4"))=="block"
print("Phase 4 coach roles: four local modes, evidence follow-up, persistence and renderers passed.")

# Phase 5: invitation format and state recovery with a fake browser-free persistence bridge.
assert online.valid_code("a0B1c2") and not online.valid_code("12345") and not online.valid_code("ABCXYZ")
app=main.App();app.state="ratlla_online";app._on_kind="c4";app._on_token="a"*48
app._on_epoch=0;app._on_applied=0;app._on_state=None;app._on_features=["rematch"];app._on_error=""
app._ac_kind="c4";app._ac_board=a.fresh("c4")
state={"code":"ABC123","side":0,"closed":False,"joined":True,"epoch":0,"revision":3,"moves":[0,6,1],"winner":None,"draw":False}
online.receive(app,{"state":state})
assert app._on_applied==3 and app._ac_board.grid[0][0]==1
online.receive(app,{"state":state});assert app._on_applied==3
state2=dict(state,epoch=1,revision=0,moves=[],side=1)
online.receive(app,{"state":state2});assert app._on_applied==0 and app._on_side==1 and not any(any(col) for col in app._ac_board.grid)
online.confirm_leave(app);assert app._on_confirm and app._on_token
print("Phase 5 client: invitation code, duplicate state, round recovery and leave confirmation passed.")

# Render the actual online client panels with state from the HTTP protocol.
app._on_pending="";app._on_health="ready";app._on_input="";app._on_code_open=False
app._on_started=0;app._on_error="";app._on_retry=0;app._on_confirm=False
app._on_state=dict(state2,online=[True,True]);app._on_code="ABC123"
app.state="ratlla_lobby";app.draw()
if os.environ.get("RATLLA_PROFILE_CAPTURE"):
    main.pygame.image.save(main.SCREEN,os.path.join(os.environ["RATLLA_PROFILE_CAPTURE"],"ratlla-online-sala.png"))
app.state="ratlla_online";app.draw()
if os.environ.get("RATLLA_PROFILE_CAPTURE"):
    main.pygame.image.save(main.SCREEN,os.path.join(os.environ["RATLLA_PROFILE_CAPTURE"],"ratlla-online-tauler.png"))
online.confirm_leave(app);app.draw()
if os.environ.get("RATLLA_PROFILE_CAPTURE"):
    main.pygame.image.save(main.SCREEN,os.path.join(os.environ["RATLLA_PROFILE_CAPTURE"],"ratlla-online-sortida.png"))
print("Phase 5 online lobby, board and leave modal renderer passed.")


# External library cards must remain outside the native game list and open
# exactly the intended URLs, including with a scaled display.
import ratlla_home as home
import ratlla_sidebar as sidebar
assert len(home.GAMES)==8 and not set(home.GAMES)&set(home.EXTERNAL_GAMES)
assert home.EXTERNAL_GAMES=={
    "catan":("Catan","https://arcaro123.github.io/CORONA-CEGA/catan.html"),
    "corona_cega":("Corona Cega","https://arcaro123.github.io/CORONA-CEGA/")}
pg=main.pygame
rs=home.rects()
for key in home.EXTERNAL_GAMES:
    r=pg.Rect(rs[key])
    assert pg.Rect((0,0),home.SIZE).contains(r)
    assert not any(r.colliderect(pg.Rect(rs[k])) for k in home.GAMES)
assert not pg.Rect(rs["catan"]).colliderect(pg.Rect(rs["corona_cega"]))
home.render(home.PygamePainter(pg,pg.Surface(home.SIZE)),"chess",0,0,0,None)
app=main.App();app.state="main"
opened=[]
original=sidebar.open_external_game
try:
    sidebar.open_external_game=opened.append
    for key in home.EXTERNAL_GAMES:
        x,y=pg.Rect(rs[key]).center
        ev=pg.event.Event(pg.MOUSEBUTTONDOWN,button=1,pos=(x*2,y*2))
        assert not sidebar.route(pg,app,[ev],(0,0,436,1700),(0,0,2160,1700))
    assert opened==list(home.EXTERNAL_GAMES)
    app.state="play"
    sidebar.route(pg,app,[ev],(0,0,436,1700),(0,0,2160,1700))
    assert opened==list(home.EXTERNAL_GAMES)
finally:
    sidebar.open_external_game=original
print("External Catan and Corona Cega library links, layout and scaled routing passed.")
