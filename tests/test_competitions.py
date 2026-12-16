"""Render actual tournament / spectator UI and exercise its network contracts."""
import os,copy,json
os.environ["SDL_VIDEODRIVER"]="dummy"
os.environ["SDL_AUDIODRIVER"]="dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"]="1"
import main
import ratlla_online as o
import ratlla_competitions as c
from types import SimpleNamespace
class Browser:
    ratllaNetReply=""
    ratllaNetGeneration=0
    def __init__(self):self.ticket="";self.competition="";self.sent=[]
    def eval(self,script):pass
    def ratllaAlias(self,value):return "Alzina"
    def ratllaRoomStorage(self,value):
        if value is not None:self.ticket=value
        return self.ticket
    def ratllaCompetitionStorage(self,value):
        if value is not None:self.competition=value
        return self.competition
    def ratllaNetRequest(self,url,payload):self.sent.append((url,json.loads(payload) if payload else None))
    def ratllaRequestId(self):return "b"*48
browser=Browser();original=o.N
o.N=dict(main.__dict__,HAS_JS=True,js=SimpleNamespace(window=browser))
def capture(app,key):
    main.select_screen(False);o.draw(app)
    if os.environ.get(key):
        main.pygame.display.set_mode((1440,900));main.present(app)
        main.pygame.image.save(main.pygame.display.get_surface(),os.environ[key])
def click(app,rect):
    x,y,w,h=rect
    o.process(app,[main.pygame.event.Event(main.pygame.MOUSEBUTTONDOWN,button=1,pos=(x+w//2,y+h//2))])
def response(app,data):
    app._tour_pending="";c.receive(app,data)
try:
    app=main.App();initial=copy.deepcopy(main.SAVE);o.open_hub(app)
    click(app,c.TOUR);assert app.state=="ratlla_tournament"
    capture(app,"RATLLA_TOUR_SETUP")
    click(app,c.CLOCK);assert app._tour_clock==20
    click(app,c.CLOCK);assert app._tour_clock==0
    click(app,c.CLOCK);assert app._tour_clock==5
    click(app,c.GAME_ROWS[o.KINDS.index("chess")]);assert app._tour_games==["c4"]
    click(app,c.BOTS);assert app._tour_bots==1
    click(app,c.GAME_ROWS[o.KINDS.index("chess")]);assert app._tour_bots==1
    click(app,c.GAME_ROWS[o.KINDS.index("stratego")]);assert app._tour_bots==1
    click(app,c.GAME_ROWS[o.KINDS.index("stratego")]);assert app._tour_games==["c4","chess"]
    for _ in range(3):click(app,c.BOTS)
    assert app._tour_bots==0
    click(app,c.CREATE);assert browser.sent[-1][0].endswith("/tournament_create")
    assert browser.sent[-1][1]["botCount"]==0
    assert browser.sent[-1][1]["count"]==4 and len(browser.sent[-1][1]["games"])==2
    assert browser.sent[-1][1]["clockMinutes"]==5
    players=[{"name":n,"ready":True} for n in ("Alzina","Roure","Faig","Pi")]
    t={"code":"A1B2C3D4","format":"knockout","count":4,"games":["c4","chess"],"status":"lobby","clockMinutes":5,"round":1,"seat":0,"players":players,"matches":[],"ranking":[],"champion":None}
    response(app,{"token":"c"*48,"tournament":t});assert json.loads(browser.competition)["code"]==t["code"]
    capture(app,"RATLLA_TOUR_LOBBY")
    click(app,c.START);assert browser.sent[-1][0].endswith("/tournament_start")
    matches=[{"id":0,"a":0,"b":1,"kind":"c4","round":1,"result":None,"attempt":0,"active":False},{"id":1,"a":2,"b":3,"kind":"chess","round":1,"result":None,"attempt":0,"active":False}]
    t=dict(t,status="playing",matches=matches);response(app,{"tournament":t})
    capture(app,"RATLLA_TOUR_BRACKET")
    slots=c.bracket_slots(t);assert len(slots)==3 and slots[-1][3] is None
    click(app,slots[1][2]);assert not app._tour_pending
    click(app,slots[0][2]);assert browser.sent[-1][0].endswith("/tournament_match")
    response(app,{"match":{"code":"A1B2C3","kind":"c4","token":"d"*48},"tournament":t})
    assert app.state=="ratlla_lobby" and app._tour_active and browser.sent[-1][0].endswith("/state")
    app._on_pending="";state={"code":"A1B2C3","kind":"c4","side":0,"epoch":0,"revision":0,"closed":False,"joined":True,"lobby":False,"started":True,"online":[True,True],"names":["Alzina","Roure"],"consent":[True,True],"proposal":None,"winner":None,"draw":False,"moves":[],"competition":True,"spectatorConsent":[False,False],"spectatorCode":None,"turn":0}
    o.receive(app,{"state":state});assert app.state=="ratlla_online"
    timed=dict(state,clock={"phase":"play","remaining":[300000,240000],"active":0,"waitingMs":None})
    o.receive(app,{"state":timed});assert o.clock_text(timed,1000)=="Rellotge: 04:59 / 04:00 · Torn 1"
    assert o.rival_online(app)
    waiting=dict(timed,clock=dict(timed["clock"],phase="arrival",waitingMs=120000,active=None))
    o.receive(app,{"state":waiting});assert not o.rival_online(app)
    o.receive(app,{"state":timed});capture(app,"RATLLA_TOUR_CLOCK")
    click(app,o.REMATCH);assert browser.sent[-1][0].endswith("/spectator_consent")
    app._on_pending="";o.receive(app,{"state":dict(state,winner=0)})
    click(app,o.REMATCH);assert app.state=="ratlla_tournament"
    assert browser.sent[-1][0].endswith("/tournament_state")
    app._tour_pending="";o.open_hub(app);click(app,c.WATCH);assert app.state=="ratlla_spectator"
    click(app,c.INPUT);assert app._tour_edit
    for ch in "123456ABCDEF":click(app,c.KEYS["0123456789ABCDEF".index(ch)])
    click(app,c.EDIT_OK);assert app._tour_input=="123456ABCDEF" and not app._tour_edit
    click(app,c.JOIN);assert browser.sent[-1][0].endswith("/spectator_state")
    watch={"kind":"c4","epoch":0,"revision":4,"moves":[3,2,3,4],"names":["Alzina","Roure"],"turn":0,"winner":None,"draw":False}
    response(app,{"state":watch});assert app._tour_board is not None
    capture(app,"RATLLA_SPECTATOR")
    old=app._tour_board;response(app,{"state":watch});assert app._tour_board is old
    sent=len(browser.sent);click(app,(210,270,30,30));assert len(browser.sent)==sent
    response(app,{"error":"Permís retirat","http":404});assert app._tour_watch is None and app._tour_board is None
    assert main.SAVE==initial
    print("PASS: tournament setup, lobby, bracket, match entry, spectator consent, return, cached read-only view and revoked access")
finally:o.N=original
