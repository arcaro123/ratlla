"""Create Stratego covers and atmospheric, readable game surfaces."""
from pathlib import Path
from PIL import Image, ImageOps, ImageEnhance, ImageFilter, ImageDraw
import math
import random
import sys
src=Path(sys.argv[1])
dest=Path(sys.argv[2])
rng=random.Random(741)
with Image.open(src) as raw:
    photo=ImageOps.exif_transpose(raw).convert("RGB")
w,h=photo.size
# Keep the tabletop and figures, with warmer highlights and restrained shadows.
crop=photo.crop((int(w*.04),int(h*.32),int(w*.96),int(h*.91)))
crop=ImageEnhance.Contrast(crop).enhance(1.12)
crop=ImageEnhance.Color(crop).enhance(.91)
def vignette(im,strength=.34):
    w,h=im.size
    mask=Image.new("L",(w,h)); px=mask.load()
    for y in range(h):
        for x in range(w):
            d=((x-w*.5)/(w*.73))**2+((y-h*.47)/(h*.74))**2
            px[x,y]=int(255*min(.9,strength*d))
    return Image.composite(Image.new("RGB",(w,h),(12,23,26)),im,mask)
for name,size in (("stratego_hero.jpg",(1010,544)),("stratego_card.jpg",(369,306))):
    cover=ImageOps.fit(crop,size,method=Image.Resampling.LANCZOS,centering=(.5,.57))
    cover=vignette(cover,.37)
    cover.save(dest/name,quality=91,optimize=True)
# Background: layered dark teal and warm brass, subdued map contour ornament.
W,H=1000,1072
bg=ImageOps.fit(photo,(W,H),method=Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(24))
bg=ImageEnhance.Color(bg).enhance(.24)
bg=Image.blend(bg,Image.new("RGB",(W,H),(18,36,39)),.83)
d=ImageDraw.Draw(bg,"RGBA")
for y in range(H):
    for x in range(0,W,2):
        light=max(0,1-math.hypot((x-W*.46)/(W*.85),(y-H*.42)/(H*.8)))
        noise=rng.randrange(0,5)
        d.point((x,y),fill=(160,145,111,int(8*light)+noise))
# Decorative contours are abstract, not a real geographical map.
for cx,cy in ((-100,320),(1050,760),(850,-100)):
    for radius in range(90,850,42):
        points=[]
        for i in range(161):
            a=i*math.tau/160
            rr=radius*(1+.07*math.sin(5*a+radius*.005)+.04*math.cos(9*a))
            points.append((cx+rr*math.cos(a),cy+rr*.75*math.sin(a)))
        d.line(points,fill=(179,154,103,23),width=1)
d.rectangle((17,17,W-18,H-18),outline=(184,149,96,55),width=2)
d.rectangle((26,26,W-27,H-27),outline=(184,149,96,23),width=1)
for x,y,sx,sy in ((32,32,1,1),(W-32,32,-1,1),(32,H-32,1,-1),(W-32,H-32,-1,-1)):
    d.line([(x,y+sy*48),(x,y),(x+sx*48,y)],fill=(201,168,113,115),width=3)
    d.polygon([(x+sx*12,y),(x,y+sy*12),(x+sx*12,y+sy*24),(x+sx*24,y+sy*12)],outline=(201,168,113,85))
bg=vignette(bg,.38)
bg.save(dest/"stratego_background.jpg",quality=88,optimize=True)
# Continuous hand-crafted board material. Coordinates and lake geometry
# match the existing 10x10 game board; no gameplay data in the artwork.
S=900;C=S//10
board=Image.new("RGB",(S,S)); px=board.load()
lakes={(r,c) for r in (4,5) for c in (2,3,6,7)}
for y in range(S):
    for x in range(S):
        r,c=y//C,x//C
        if (r,c) in lakes:
            wave=math.sin(y*.08+x*.035)+.6*math.cos(x*.07-y*.04)
            color=(33,73,91)
            v=wave*2.7+rng.uniform(-2,2)
        else:
            color=(114,126,97) if (r+c)%2 else (94,111,85)
            v=3*math.sin(x*.035+y*.023)+2*math.cos(y*.11)+rng.uniform(-4,4)
        px[x,y]=tuple(max(0,min(255,int(z+v))) for z in color)
d=ImageDraw.Draw(board,"RGBA")
for i in range(11):
    pos=min(S-1,i*C)
    d.line((pos,0,pos,S),fill=(20,38,38,125),width=2)
    d.line((0,pos,S,pos),fill=(20,38,38,125),width=2)
for r,c in lakes:
    x,y=c*C,r*C
    for j in range(3):
        yy=y+20+j*25
        d.arc((x+12,yy,x+55,yy+11),0,180,fill=(153,200,204,62),width=2)
        d.arc((x+51,yy+5,x+77,yy+14),180,360,fill=(153,200,204,62),width=2)
# Outline the two lakes as continuous bodies of water.
for c in (2,6):
    d.rounded_rectangle((c*C+2,4*C+2,(c+2)*C-3,6*C-3),radius=15,outline=(177,194,163,125),width=4)
board.save(dest/"stratego_board.jpg",quality=90,optimize=True)
