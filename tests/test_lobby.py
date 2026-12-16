"""Actual Pygame lobby rendering and client state transitions, without live network."""
import os,copy,json
os.environ["SDL_VIDEODRIVER"]="dummy"
os.environ["SDL_AUDIODRIVER"]="dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"]="1"
import main
import ratlla_home as home
import ratlla_online as online
import ratlla_sidebar as side
from types import SimpleNamespace
class Browser:
    ratllaNetReply=""
    ratllaNetGeneration=0
    def __init__(self):self.ticket="";self.name="";self.sent=[]
    def eval(self,script):pass
    def ratllaAlias(self,value):
        if value is not None:self.name=value
        return self.name
    def ratllaRoomStorage(self,value):
        if value is not None:self.ticket=value
        return self.ticket
    def ratllaNetRequest(self,url,payload):self.sent.append((url,json.loads(payload) if payload else None))
    def ratllaRequestId(self):return "a"*48
    def ratllaCopyInvite(self,*args):pass
browser=Browser()
original=online.N
online.N=dict(main.__dict__,HAS_JS=True,js=SimpleNamespace(window=browser))
try:
    app=main.App();initial=copy.deepcopy(main.SAVE)
    side.navigate(app,"ratlla_hub")
    assert app.state=="ratlla_hub" and "ratlla_hub" in dict(home.NAV)
    assert side.active_key(app)=="ratlla_hub"
    main.select_screen(False);online.draw(app)
    assert len(online.HUB_GAMES)==6
    assert all(main.pygame.Rect(0,0,700,750).contains(main.pygame.Rect(r)) for r in online.HUB_GAMES)
    if os.environ.get("RATLLA_HUB_SCREENSHOT"):main.pygame.image.save(main.SCREEN,os.environ["RATLLA_HUB_SCREENSHOT"])
    # Capture the actual presented frame, including persistent navigation.
    for key,size in (("RATLLA_DESKTOP_SCREENSHOT",(1440,900)),("RATLLA_MOBILE_SCREENSHOT",(844,390))):
        original_size=main.pygame.display.get_surface().get_size()
        main.pygame.display.set_mode(size)
        main.present(app)
        outer,content,sidebar=side.layout(size,main.SCREEN.get_size())
        assert not main.pygame.Rect(content).colliderect(main.pygame.Rect(sidebar))
        assert main.pygame.Rect((0,0),size).contains(main.pygame.Rect(content))
        assert main.pygame.Rect((0,0),size).contains(main.pygame.Rect(sidebar))
        if os.environ.get(key):main.pygame.image.save(main.pygame.display.get_surface(),os.environ[key])
        main.pygame.display.set_mode(original_size)
        main.present(app)
    online.open_lobby(app,"chess")
    assert browser.sent[-1][0].endswith("/health")
    app._on_pending="";app._on_features=["lobby_v2","rules","invite"];app._on_health="ready"
    online.request(app,"create");assert browser.sent[-1][1]["lobby"]
    app._on_pending=""
    state={"code":"A1B2C3","kind":"chess","side":0,"epoch":0,"revision":0,"closed":False,"joined":True,"lobby":True,"started":False,"online":[True,True],"names":["Alzina","Roure"],"consent":[False,False],"proposal":None,"winner":None,"draw":False,"moves":[]}
    online.receive(app,{"token":"c"*48,"state":state})
    assert app.state=="ratlla_lobby" and online.saved_room()["code"]=="A1B2C3"
    online.draw(app)
    if os.environ.get("RATLLA_ROOM_SCREENSHOT"):main.pygame.image.save(main.SCREEN,os.environ["RATLLA_ROOM_SCREENSHOT"])
    online.room_click(app,(180,467),state)
    assert browser.sent[-1][0].endswith("/ready")
    app._on_pending=""
    online.room_click(app,(320,525),state)
    assert app._on_choose_game
    online.draw(app)
    if os.environ.get("RATLLA_CHANGE_SCREENSHOT"):main.pygame.image.save(main.SCREEN,os.environ["RATLLA_CHANGE_SCREENSHOT"])
    online.room_click(app,(390,170),state)
    assert browser.sent[-1][0].endswith("/propose") and browser.sent[-1][1]["kind"]=="c4"
    app._on_pending=""
    state=dict(state,kind="c4",epoch=1,consent=[True,True])
    online.receive(app,{"state":state})
    assert app._on_kind=="c4" and app.state=="ratlla_lobby"
    online.draw(app)
    if os.environ.get("RATLLA_READY_SCREENSHOT"):main.pygame.image.save(main.SCREEN,os.environ["RATLLA_READY_SCREENSHOT"])
    online.room_click(app,(450,467),state)
    assert browser.sent[-1][0].endswith("/start")
    app._on_pending=""
    online.receive(app,{"state":dict(state,started=True)})
    assert app.state=="ratlla_online" and app._ac_kind=="c4"
    assert main.SAVE==initial,"Lobby modified save data"
    online.receive(app,{"error":"missing","http":404})
    assert not app._on_token and online.saved_room() is None
    print("PASS: real Pygame lobby render, sidebar, create, ready, game change, start, recovery expiry and untouched saves")
finally:
    online.N=original
