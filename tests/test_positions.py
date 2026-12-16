"""Editor: real engine validation, exact objectives, isolated practice and screenshots."""
import os,copy
os.environ["SDL_VIDEODRIVER"]="dummy"
os.environ["SDL_AUDIODRIVER"]="dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"]="1"
import main
import ratlla_academy as ac
import ratlla_positions as pos
import ratlla_editor as ed
def rejects(d):
    try:pos.build(d)
    except ValueError:return
    raise AssertionError("Invalid position accepted: "+str(d))
def capture(app,key):
    main.select_screen(False);app.draw()
    if os.environ.get(key):
        main.pygame.display.set_mode((1440,900));main.present(app)
        main.pygame.image.save(main.pygame.display.get_surface(),os.environ[key])
def click(app,rect):
    x,y,w,h=rect
    app.process([main.pygame.event.Event(main.pygame.MOUSEBUTTONDOWN,button=1,pos=(x+w//2,y+h//2))])
initial=copy.deepcopy(main.SAVE)
# Even a completely fresh profile must not be initialized by the editor.
original_academy=main.SAVE.pop("academy",None)
try:
    fresh_save=copy.deepcopy(main.SAVE)
    assert not ed.practice_progress()["coach"] or main.SAVE["points"]>=ac.UNLOCK
    assert main.SAVE==fresh_save,"Reading practice access mutated a fresh save"
finally:
    if original_academy is not None:main.SAVE["academy"]=original_academy
for k in pos.KINDS:
    d=pos.fresh(k);g=pos.build(d)
    assert pos.decode(pos.encode(d))==pos.clean(d)
    assert pos.from_game(k,g)==pos.clean(d)
    d,goal,solutions=pos.example(k)
    assert solutions and all(pos.qualifies(k,pos.build(d),m,goal) for m in solutions),k
    assert all(m in solutions for m in pos.moves(k,pos.build(d)) if pos.qualifies(k,pos.build(d),m,goal)),k
d=pos.fresh("c4",True);d["board"][7]=1;rejects(d)
d=pos.fresh("chess",True);rejects(d)
d=pos.fresh("chess");d["board"][63]=0;rejects(d)
d=pos.fresh("go",True);d["board"][0]=2;d["board"][1]=1;d["board"][9]=1;rejects(d)
d=pos.fresh("morris",True);d["board"][0]=1;rejects(d)
d=pos.fresh("shogi");d["hands"][0][0]=18;rejects(d)
d=pos.fresh("stratego");d["board"][42]=3;rejects(d)
d=pos.fresh("chess");assert pos.from_fen(pos.fen(d))==d
for invalid in ("R1-invalid","R1-"+("a"*4096),"R1-e30"):
    try:pos.decode(invalid)
    except ValueError:pass
    else:raise AssertionError("Malformed code accepted")
d,goal,solutions=pos.example("c4");assert 0 in solutions and 4 in solutions
d,goal,solutions=pos.example("c4","defend");assert goal=="defend" and 3 in solutions and 4 not in solutions
app=main.App()
ed.open_editor(app,"chess");capture(app,"RATLLA_EDITOR_CHESS")
click(app,ed.PLAY);assert app._ed_options
capture(app,"RATLLA_EDITOR_ACTIONS")
click(app,ed.MODE_CANCEL);assert not app._ed_options
old=copy.deepcopy(app._ed_draft);app._ed_piece=0;ed.edit_cell(app,52)
assert app._ed_draft["board"][52]==0;ed.undo(app);assert app._ed_draft==old;ed.undo(app,True);assert app._ed_draft["board"][52]==0
ed.open_editor(app,"shogi");capture(app,"RATLLA_EDITOR_SHOGI")
ed.open_editor(app,"stratego");capture(app,"RATLLA_EDITOR_STRATEGO")
ed.open_editor(app,"c4");click(app,ed.EXAMPLE);assert app._ed_examples
capture(app,"RATLLA_PUZZLE_MENU")
click(app,ed.EX_CANCEL);assert not app._ed_examples
click(app,ed.EXAMPLE);click(app,ed.EX_BASIC);assert app.state=="academy_verified" and app._ed_goal=="win"
capture(app,"RATLLA_VERIFIED")
ed.submit(app,4);assert app._ed_result is True
ed.restart(app);ed.submit(app,0);assert app._ed_result is True
ed.restart(app);ed.submit(app,6);assert app._ed_result is False
ed.restart(app);ed.submit(app,4);assert app._ed_result is True
capture(app,"RATLLA_VERIFIED_SUCCESS")
ed.open_editor(app,"c4");click(app,ed.PLAY);assert app._ed_options
click(app,ed.MODE_LOCAL);assert app.state=="academy_custom"
ed.submit(app,3);assert app._ac_board.grid[3][0]==1
click(app,ed.PLAY);assert app._ac_board.grid[3][0]==0
ed.open_editor(app,"c4");app._ed_draft=pos.example("c4")[0];ed.own_challenge(app);assert app.state=="academy_verified" and len(app._ed_solution)>=2
click(app,ed.HINT);click(app,ed.HINT);assert app._ed_hint==2
ed.open_editor(app,"c4");app._ed_level="easy";ed.start_bot(app);assert app.state=="academy_custom" and app._ed_bot_mode
ed.submit(app,3);assert app._ac_board.turn!=app._ed_human
before=app._ac_board.move_count;ed.submit(app,2);assert app._ac_board.move_count==before
app._ed_due=0;ed.update(app);assert app._ac_board.move_count==before+1 and app._ac_board.turn==app._ed_human
items=[]
oldstorage=ed.storage
try:
    def storage(value=None):
        if value is None:return items[:]
        items[:]=value;return True
    ed.storage=storage;ed.open_editor(app,"chess");ed.save_position(app)
    assert len(items)==1
    ed.open_editor(app,"go");ed.load_position(app);assert app._ed_draft["kind"]=="chess"
finally:ed.storage=oldstorage
assert main.SAVE==initial,"Editor practice changed normal save before coach tests"
# Two-turn objective: every opponent reply must leave a legal win.
d,goal,solutions=pos.example("c4","win2")
assert goal=="win2" and 4 in solutions and not pos.solutions("c4",pos.build(d),"win")
assert not pos.qualifies("c4",pos.build(d),0,"win2")
for m in solutions:
    g=pos.build(d);pos.play("c4",g,m)
    for reply in pos.moves("c4",g):
        h=copy.deepcopy(g);pos.play("c4",h,reply)
        assert pos.solutions("c4",h,"win"),(m,reply)
ed.open_editor(app,"c4");app._ed_draft=d;app._ed_goal=goal;app._ed_source="Test";app._ed_solution=solutions
ed.start_practice(app,True)
ed.submit(app,0);assert app._ed_result is False
ed.restart(app);ed.submit(app,4)
assert app._ed_step==2 and app._ed_result is None and app._ac_board.turn==1
capture(app,"RATLLA_WIN2")
ed.submit(app,app._ed_solution[0]);assert app._ed_result is True and app._ac_board.winner==1
ed.restart(app);assert app._ed_step==1 and app._ed_solution==solutions
click(app,ed.PLAY);assert app._ed_result is True and app._ac_board.winner==1
assert main.SAVE==initial
# Exact two-turn objectives in other board engines.
for k in ("morris","chess","shogi","stratego","go"):
    requested="capture2" if k=="go" else "win2"
    d,goal,solutions=pos.example(k,requested)
    assert goal==requested and solutions and not pos.solutions(k,pos.build(d),"capture" if k=="go" else "win"),k
    ed.open_editor(app,k);app._ed_draft=d;app._ed_goal=goal;app._ed_source="Test";app._ed_solution=solutions
    ed.start_practice(app,True);ed.submit(app,solutions[0])
    assert app._ed_step==2 and app._ed_result is None,k
    ed.submit(app,app._ed_solution[0]);assert app._ed_result is True and (k=="go" or app._ac_board.winner),k
    ed.restart(app);assert app._ed_solution==solutions and app._ed_step==1,k
    capture(app,"RATLLA_WIN2_"+k.upper())
assert main.SAVE==initial
# Personal challenges must use the recorded player's turn and exact legal goals.
import ratlla_replay as rp
import ratlla_training as tr
g=ac.fresh("c4")
for m in (1,5,2,5,3,6,6):ac.play("c4",g,m)
record=rp.make_record("c4",g,1,"bot","medium")
assert record and record["moves"]==[1,5,2,5,3,6,6]
d,goal,solutions,n=pos.missed_challenge(record)
assert goal=="win" and n==7 and set(solutions)=={0,4}
assert pos.solutions("c4",pos.build(d),goal)==solutions
assert record["moves"]==[1,5,2,5,3,6,6]
assert tr.adaptive_stage({"moves":0,"best":0})==1
assert tr.adaptive_stage({"moves":100,"best":80})==5
assert tr.adaptive_stage({"moves":100,"best":10})==2
assert tr.observed_focus({"block":{"issue":3,"good":1}})=="defense"
assert tr.observed_focus({"mate":{"issue":3,"good":1}})=="attack"
assert tr.observed_focus({"king":{"observed":100},"block":{"issue":1}})=="balanced"
# Launch from the coach using a controlled archive and restore the whole save.
try:
    main.SAVE["academy"]=ac.normalize({"coach":True,"archive":[record]},main.SAVE["points"])
    snapshot=copy.deepcopy(main.SAVE)
    app.state="academy_coach";app._ac_kind="c4"
    tr.personal_challenge(app)
    assert app.state=="academy_verified" and app._ed_source.endswith("7")
    assert set(app._ed_solution)=={0,4}
    capture(app,"RATLLA_PERSONAL_CHALLENGE")
    assert main.SAVE==snapshot
finally:
    main.SAVE.clear();main.SAVE.update(copy.deepcopy(initial))
print("PASS: verified personal challenges, adaptive stages and unchanged normal saves")
assert main.SAVE==initial,"Practice changed save fields: "+str([k for k in set(main.SAVE)|set(initial) if main.SAVE.get(k)!=initial.get(k)])
print("PASS: six editor engines, strict validation, portable codes, FEN, exact multiple solutions, undo/redo, separate storage and unchanged normal saves")
