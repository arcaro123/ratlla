"""Verify cached rendering output and measure representative menu frames.
This is a native headless benchmark, not a mobile/browser FPS guarantee.
"""
import os,time,statistics,json,copy
os.environ["SDL_VIDEODRIVER"]="dummy"
os.environ["SDL_AUDIODRIVER"]="dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"]="1"
import main
import ratlla_academy as ac
import ratlla_editor as ed
import ratlla_sidebar as side
pg=main.pygame
initial=copy.deepcopy(main.SAVE)
app=main.App()
ed.open_editor(app,"chess")
main.select_screen(False)
app.draw()
p=ac.painter()
assert ac.painter() is p
assert p.font("sans",18) is p.font("sans",18)
assert p.images
old_normalize=ac.normalize
calls=[]
try:
    main.SAVE["academy"]=old_normalize({},main.SAVE["points"])
    ac.normalize=lambda *a,**kw: calls.append(1) or old_normalize(*a,**kw)
    for _ in range(120):ac.progress()
    assert not calls,"Academy normalization repeated for an existing profile"
finally:
    ac.normalize=old_normalize
    main.SAVE.clear();main.SAVE.update(copy.deepcopy(initial))
results={}
for width,height in ((1440,900),(390,844),(844,390)):
    pg.display.set_mode((width,height))
    # Fix input coordinates while comparing identical frames.
    pg.mouse.set_pos((0,0))
    def frame(cold=False):
        if cold:
            ac._painter_cache=None
            side._draw_key=None
        t=time.perf_counter()
        app.draw();main.present(app)
        return (time.perf_counter()-t)*1000
    frame(True)
    a=pg.image.tostring(pg.display.get_surface(),"RGB")
    frame()
    b=pg.image.tostring(pg.display.get_surface(),"RGB")
    assert a==b,"Cached screen differs from uncached screen"
    cold=[frame(True) for _ in range(5)]
    warm=[frame() for _ in range(30)]
    assert side._scaled is not None
    cached=side._scaled;frame()
    assert side._scaled is cached
    results[f"{width}x{height}"]={"cold_median_ms":round(statistics.median(cold),3),
      "warm_median_ms":round(statistics.median(warm),3),
      "warm_p95_ms":round(sorted(warm)[int(.95*(len(warm)-1))],3)}
    path=os.environ.get(f"RATLLA_PERF_{width}")
    if path:pg.image.save(pg.display.get_surface(),path)
assert main.SAVE==initial
print("PASS: cached rendering pixel parity, stable sidebar cache, no repeated normalization")
print(json.dumps(results,indent=2))
if os.environ.get("RATLLA_PERF_REPORT"):
    with open(os.environ["RATLLA_PERF_REPORT"],"w",encoding="utf-8") as f:json.dump(results,f,indent=2)
