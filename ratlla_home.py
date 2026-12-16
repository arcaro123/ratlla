"""Phase 1 only: shared library layout and Pygame drawing adapter."""
import os
import math
from datetime import datetime

SIZE=(1080,850)
GAMES=('morris','c4','chess','go','shogi','stratego','dino','mines')
EXTERNAL_GAMES={
 'catan':('Catan','https://arcaro123.github.io/CORONA-CEGA/catan.html'),
 'corona_cega':('Kronos','https://arcaro123.github.io/CORONA-CEGA/'),
 'illa':("L’Illa Prohibida",'https://arcaro123.github.io/ratlla/illa-prohibida/'),
 'selva':("La Selva Prohibida",'https://arcaro123.github.io/ratlla/selva-prohibida/')}

TITLES=dict(morris='Tres en ratlla',c4='4 en ratlla',chess='Escacs',go='Go',shogi='Shogi',stratego='Stratego',dino='Dino Run',mines='Buscamines')
DESC={
 'morris':('Domina els tres quadrats.','Planifica cada fitxa i anticipa el rival.'),
 'c4':('Una línia pot decidir-ho tot.','Connecta quatre fitxes abans que el rival.'),
 'chess':('Cada moviment compta.','Domina el tauler, anticipa el rival','i converteix l’estratègia en victòria.'),
 'go':('Construeix el teu territori.','Envolta les pedres rivals i controla l’espai.'),
 'shogi':('La tradició japonesa del tauler.','Captura, promociona i reutilitza les peces.'),
 'stratego':('Descobreix les peces ocultes.','Protegeix la bandera i anticipa el rival.'),
 'dino':('El repte és arribar més lluny.','Esquiva obstacles i supera els teus rècords.'),
 'mines':('Una decisió, un nou descobriment.','Explora les caselles i rescata els robots.')}
NAV=[('library','Biblioteca'),('saves','Partides desades'),('shop','Botiga i col·lecció'),('achievements','Assoliments'),('settings','Configuració'),('academy','Acadèmia'),('ratlla_hub','Jugar en línia')]
IVORY=(229,223,211); GOLD=(184,149,96); MUTED=(165,184,179); DIM=(118,143,142); BG=(35,59,64); SIDE=(23,43,49); LINE=(72,101,104); PANEL=(38,65,70); ACTIVE=(51,79,85)
ASSETS=os.path.join(os.path.dirname(os.path.abspath(__file__)),'assets','home')

def rects():
    result={k:(12,193+i*56,194,48) for i,(k,_) in enumerate(NAV)}
    # Eight strategy games (including the two external games), same-size cards.
    strategy=GAMES[:6]+('catan','corona_cega')
    result.update({k:(240+(i%3)*274,322+(i//3)*82,260,76) for i,k in enumerate(strategy)})
    result['stats']=(12,727,194,62)
    result.update({'dino':(240,588,260,76),'mines':(514,588,260,76),'illa':(240,696,260,76),'selva':(514,696,260,76), 'play':(258,232,124,36), 'continue':(390,232,145,36),'guide':(258,271,200,24)})
    return result

def contains(r,pos):
    x,y,w,h=r; return x<=pos[0]<x+w and y<=pos[1]<y+h

def eligible_slot(save,key):
    candidates=[]
    for i,s in enumerate(save.get('slots',[])):
        if not isinstance(s,dict) or s.get('kind')!=key: continue
        if s.get('mode')=='bot' and s.get('difficulty')=='impossible' and save.get('points',0)<2000: continue
        try: date=datetime.strptime(s.get('date',''),'%d/%m/%Y %H:%M')
        except (ValueError,TypeError): date=datetime.min
        candidates.append((date,i))
    return max(candidates)[1] if candidates else None

def mix(a,b,t): return tuple(round(x+(y-x)*t) for x,y in zip(a,b))

def icon(p,key,x,y,c):
    # Consistent 20px outline pictograms, no emoji or external fonts.
    L=lambda a,b: p.line((x+a[0],y+a[1]),(x+b[0],y+b[1]),c,2)
    R=lambda a,b,w,h: p.rect((x+a,y+b,w,h),None,c,1)
    if key=='library':
        for a in (1,11):
            for b in (1,11): R(a,b,7,7)
    elif key=='saves':
        R(2,1,16,19); R(5,3,10,6); R(6,12,8,8)
    elif key=='shop':
        R(2,7,17,13); L((2,7),(5,2)); L((5,2),(16,2)); L((16,2),(19,7)); L((2,11),(19,11)); L((9,11),(9,15))
    elif key=='achievements':
        p.circle((x+10,y+8),6,None,c,2); L((6,13),(4,21)); L((4,21),(10,17)); L((10,17),(16,21)); L((16,21),(14,13))
    elif key=='ratlla_hub':
        p.circle((x+10,y+10),9,None,c,1);p.circle((x+10,y+10),4,None,c,1);L((1,10),(19,10));L((10,1),(10,19))
    elif key=='stats':
        L((1,20),(20,20)); R(3,11,3,7); R(9,7,3,11); R(15,2,3,16)
    elif key=='settings':
        for i,a in enumerate((5,14,9)):
            b=4+i*7; L((1,b),(20,b)); p.circle((x+a,y+b),3,SIDE,c,1)
    elif key in ('guide','academy'):
        R(2,2,17,17); L((10,3),(10,18)); L((5,7),(7,7)); L((13,7),(16,7))
    elif key=='profile':
        p.circle((x+10,y+6),4,None,c,2); p.line((x+3,y+18),(x+5,y+13),c,2); p.line((x+5,y+13),(x+15,y+13),c,2); p.line((x+15,y+13),(x+17,y+18),c,2)

def logo(p):
    p.image('logo_celestial.png',(53,2,112,112))
    p.text('R A T L L A',109,116,25,IVORY,'serif',align='center',maxw=192)
    p.text('STRATEGY COLLECTION',109,149,11,GOLD,'bold',align='center',maxw=190)

def render(p,selected,points,slots,achievements,slot,mouse=(-1,-1),hover=None,pressed=False):
    if selected not in GAMES: selected='chess'
    rs=rects(); hover=hover or {}
    intensity=lambda k: hover.get(k,1.0 if contains(rs[k],mouse) else 0.0)
    p.image('background.jpg',(0,0,1080,850)); p.rect((0,0,218,850),SIDE); p.line((217,0),(217,850),LINE,1)
    logo(p); p.line((23,177),(195,177),LINE,1)
    for k,label in NAV:
        r=rs[k]; active=k=='library'; enabled=True; t=intensity(k) if enabled else 0; c=GOLD if active else IVORY if enabled else DIM
        if active or t>0: p.rect(r,mix(SIDE,ACTIVE,1 if active else t*.75))
        if active: p.rect((r[0],r[1],3,r[3]),GOLD)
        icon(p,k,r[0]+10,r[1]+13,c); p.text(label,r[0]+40,r[1]+12,15,c,'bold' if active else 'sans',maxw=150)
    p.line((24,714),(194,714),LINE,1)
    r=rs['stats']; t=intensity('stats'); p.rect(r,mix(SIDE,ACTIVE,t*.8),LINE); icon(p,'stats',28,748,GOLD); p.text('Estadístiques',57,738,15,IVORY,'bold',maxw=145); p.text('El teu progrés',57,759,11,MUTED)
    p.text('RATLLA / 01',24,822,10,DIM,'bold')
    p.text('COL·LECCIÓ  /  BIBLIOTECA',240,22,11,GOLD,'bold'); p.text('Biblioteca',240,44,35,IVORY,'serif')
    p.rect((858,33,190,45),SIDE,LINE); p.circle((878,55),9,None,GOLD,2); p.circle((878,55),5,None,GOLD,1); p.text(f'{points:,}'.replace(',','.')+' PTS',1035,45,19,GOLD,'bold',align='right',maxw=140)
    p.line((240,94),(1048,94),LINE,1)
    # Hero: artwork is an independent crop; text and controls remain live.
    p.rect((240,108,808,188),BG); p.image(selected+'_hero.jpg',(538,113,505,178)); p.rect((240,108,808,188),None,GOLD,1)
    p.rect((240,108,4,188),GOLD)
    p.text('JOC DESTACAT  /  '+('ESTRATÈGIA' if selected in GAMES[:6] else 'ARCADE'),258,118,12,GOLD,'bold',maxw=276)
    p.text(TITLES[selected],258,140,34,IVORY,'serif',maxw=288)
    for i,line in enumerate(DESC[selected]): p.text(line,258,179+i*16,13,IVORY if i==0 else MUTED,'bold' if i==0 else 'sans',maxw=284)
    for k,label,primary in [('play','JUGAR  ›',True),('continue','CONTINUAR',False)]:
        if k=='continue' and slot is None: continue
        r=rs[k]; t=intensity(k); fill=mix(GOLD,(220,185,126),t*.55) if primary else mix(SIDE,ACTIVE,t); fill=mix(fill,SIDE,.22) if pressed and contains(r,mouse) else fill
        p.rect(r,fill,GOLD); p.text(label,r[0]+r[2]//2,r[1]+10,15,SIDE if primary else IVORY,'bold',align='center',maxw=r[2]-12)
    icon(p,'guide',258,272,MUTED); p.text('Com es juga',285,274,13,IVORY if intensity('guide') else MUTED,'sans')
    p.text('ESTRATÈGIA',240,302,12,GOLD,'bold'); p.text('08 JOCS',1048,302,11,MUTED,'bold',align='right')
    def game_card(k):
        x,y,w,h=rs[k]; t=intensity(k); chosen=k==selected; external=k in EXTERNAL_GAMES
        edge=GOLD if chosen else mix(LINE,GOLD,t)
        p.rect((x,y,w,h),mix(SIDE,ACTIVE,t*.55))
        if k=='selva':
            p.rect((x+3,y+3,123,h-6),(31,65,46))
            for i in range(12):
                tx=x+11+(i*29)%109; ty=y+12+(i*17)%47
                p.circle((tx,ty),9,(57,103,54))
                p.circle((tx-2,ty-3),6,(89,131,67))
            p.rect((x+52,y+13,26,49),(137,149,119),GOLD)
            p.circle((x+65,y+30),11,(61,125,105),(176,210,167),2)
            p.rect((x+61,y+42,8,19),(105,156,132))
        elif k=='illa':
            p.rect((x+3,y+3,123,h-6),(31,85,101))
            for j,(dx,dy) in enumerate(((45,7),(27,20),(45,20),(63,20),(27,33),(45,33),(63,33),(45,46))):
                p.rect((x+dx,y+dy,17,12),(104,148,105) if j not in (2,5) else (70,147,172),GOLD)
            p.text('◆',x+54,y+23,15,IVORY,'bold',align='center')
        else:
            p.image(k+'_card.jpg',(x+3,y+3,123,h-6))
        p.rect((x,y,w,h),None,edge,2 if chosen else 1)
        p.text('COOPERATIU' if k in ('illa','selva') else 'ESTRATÈGIA' if external or k in GAMES[:6] else 'ARCADE',x+137,y+6,10,GOLD,'bold',maxw=114)
        p.text(EXTERNAL_GAMES[k][0] if external else TITLES[k],x+137,y+20,20,IVORY,'serif',maxw=114)
        p.text('Obrir joc  ›' if external else 'Seleccionat' if chosen else 'Veure joc  ›',x+137,y+50,12,GOLD if chosen or t>0 else MUTED,maxw=114)
    for k in GAMES[:6]+('catan','corona_cega'): game_card(k)
    p.text('ARCADE',240,568,12,GOLD,'bold'); p.text('02 JOCS',1048,568,11,MUTED,'bold',align='right')
    for k in GAMES[6:]: game_card(k)
    p.text('JOCS COOPERATIUS',240,676,12,GOLD,'bold'); p.text('02 JOCS',1048,676,11,MUTED,'bold',align='right')
    game_card('illa'); game_card('selva')

    p.line((240,794),(1048,794),LINE,1); p.text('Selecciona un joc · Retorn per jugar',240,810,13,MUTED); p.text(f'{slots} partides desades  /  {achievements} assoliments',1048,810,13,MUTED,align='right',maxw=390)
    if selected=='stratego':p.text('Foto: AWFly · CC BY-SA 4.0 · retall',1040,280,10,IVORY,align='right')

def stratego_art(p,r):
    x,y,w,h=r
    p.rect(r,(29,53,55))
    cell=max(5,min(w//8,h//6)); ox=x+(w-cell*8)//2;oy=y+(h-cell*6)//2
    for i in range(6):
        for j in range(8):
            p.rect((ox+j*cell,oy+i*cell,cell,cell),(81,112,89) if (i+j)%2 else (97,125,99),SIDE)
            if i in (0,1,4,5):
                c=(155,74,63) if i<2 else (67,107,153)
                p.rect((ox+j*cell+2,oy+i*cell+2,cell-4,cell-4),c,GOLD)
                p.text("?" if i<2 else str((i+j)%10+1),ox+j*cell+cell//2,oy+i*cell+max(1,cell//6),max(8,cell//2),IVORY,"bold",align="center")
    for j in (2,3,5,6):
        p.rect((ox+j*cell,oy+2*cell,cell,2*cell),(39,81,106),LINE)


def external_cover(pg,key):
    """Illustrated board-game covers, rendered once and cached at native size."""
    w,h=492,344
    surf=pg.Surface((w,h))
    draw=pg.draw
    def poly(points,fill,outline=None,width=1):
        pts=[(round(x),round(y)) for x,y in points]
        draw.polygon(surf,fill,pts)
        if outline is not None: draw.polygon(surf,outline,pts,width)
    def line(points,color,width=1):
        draw.lines(surf,color,False,[(round(x),round(y)) for x,y in points],width)
    def oval(r,c): draw.ellipse(surf,c,tuple(round(x) for x in r))
    def dot(x,y,r,c): draw.circle(surf,c,(round(x),round(y)),r)
    # Subtle radial lighting and a framed, tabletop composition.
    for y in range(h):
        t=y/(h-1)
        a,b=((40,88,103),(10,40,52)) if key=='catan' else ((64,88,83),(16,34,40))
        draw.line(surf,mix(a,b,t),(0,y),(w,y))
    if key=='catan':
        # The island: nineteen hexes, sea, varied resource terrain and wooden settlements.
        for i in range(22):
            y=12+i*16
            x=(i*89)%450-30
            line([(x,y),(x+31,y-3),(x+62,y)],(64,112,118),1)
        r=39
        tiles=[(0,-2),(1,-2),(2,-2),(-1,-1),(0,-1),(1,-1),(2,-1),(-2,0),(-1,0),(0,0),(1,0),(2,0),(-2,1),(-1,1),(0,1),(1,1),(-2,2),(-1,2),(0,2)]
        terrains=[0,2,1,3,1,4,0,2,0,5,3,2,4,1,0,4,2,3,1]
        colors=[(72,113,63),(177,140,60),(100,148,80),(157,79,49),(119,126,133),(202,177,116)]
        centers=[]
        for (q,a),kind in zip(tiles,terrains):
            x=246+math.sqrt(3)*r*(q+a/2); y=168+1.5*r*a*.88
            centers.append((x,y))
            pts=[(x+r*math.cos(math.radians(30+i*60)),y+r*.88*math.sin(math.radians(30+i*60))) for i in range(6)]
            poly([(px+2,py+5) for px,py in pts],(25,49,46))
            c=colors[kind]; poly(pts,c,(224,194,123),3)
            for i in range(9):
                dx=(i*17+kind*9)%37-18; dy=(i*11+kind*7)%29-14
                if kind==0:
                    poly([(x+dx-7,y+dy+7),(x+dx,y+dy-11),(x+dx+7,y+dy+7)],(39,81,48))
                    line([(x+dx,y+dy+7),(x+dx,y+dy+11)],(106,84,51),2)
                elif kind==1:
                    line([(x+dx,y+dy+5),(x+dx+3,y+dy-5)],(236,199,101),2)
                elif kind==2:
                    dot(x+dx,y+dy,3,(171,185,115))
                elif kind==3:
                    draw.rect(surf,(197,118,76),(round(x+dx),round(y+dy),7,4))
                elif kind==4:
                    poly([(x+dx-5,y+dy+5),(x+dx+1,y+dy-5),(x+dx+7,y+dy+5)],(170,173,170),(85,93,99))
                else: line([(x+dx-4,y+dy),(x+dx+4,y+dy-2)],(219,192,137),2)
            if kind!=5:
                oval((x-12,y-10,24,20),(90,72,48)); oval((x-11,y-11,22,20),(238,219,168))
                # Compact number pips suggest the production markers without tiny lettering.
                for j in range(2+kind%3): dot(x-4+j*4,y,1,(109,72,45))
        for i,dx,dy,col in [(1,24,18,(175,58,43)),(4,-25,-14,(226,221,192)),(8,-27,11,(52,108,162)),(12,26,-14,(175,58,43)),(15,25,-17,(226,221,192)),(17,-26,11,(52,108,162))]:
            x,y=centers[i]; x+=dx; y+=dy
            line([(x-26,y+16),(x,y+5),(x+17,y+14)],(52,54,46),9)
            line([(x-26,y+13),(x,y+2),(x+17,y+11)],col,5)
            oval((x-15,y+6,30,10),(34,54,47))
            poly([(x-11,y+9),(x-11,y-5),(x,y-15),(x+11,y-5),(x+11,y+9)],col,(55,48,38),2)
            poly([(x-15,y-4),(x,y-19),(x+15,y-4),(x+10,y-2),(x,y-12),(x-10,y-2)],mix(col,(255,235,185),.36),(59,50,37),1)
            draw.rect(surf,(58,53,43),(round(x-3),round(y+1),6,8))
    else:
        # Kronos: stone chessboard, two concealed factions and a gilded crown.
        def pos(c,r): return (246+(c-4.5)*(29+r*1.7),25+r*23)
        outer=[pos(-.35,-.3),pos(9.35,-.3),pos(9.35,13.3),pos(-.35,13.3)]
        poly([(x+5,y+7) for x,y in outer],(12,27,30))
        poly(outer,(99,77,52),(208,176,112),4)
        for row in range(13):
            for col in range(9):
                pts=[pos(col,row),pos(col+1,row),pos(col+1,row+1),pos(col,row+1)]
                c=(181,173,151) if (row+col)%2==0 else (139,136,121)
                poly(pts,c,(87,86,75),1)
        for row in (0,12):
            for col in (3,5):
                x,y=pos(col+.5,row+.5); poly([(x-11,y+7),(x-11,y-7),(x+11,y-7),(x+11,y+7)],(74,77,73),(215,194,141),2)
        for row,cols,col in [(1,(1,2,3,4,5,6,7),(75,111,151)),(2,(1,3,5,7),(75,111,151)),(10,(1,3,5,7),(154,77,67)),(11,(1,2,3,4,5,6,7),(154,77,67))]:
            for c in cols:
                x,y=pos(c+.5,row+.5); z=8+row*.35
                oval((x-z-1,y+3,2*z+2,8),(63,63,54))
                oval((x-z,y-z,2*z,2*z+2),mix(col,(23,32,36),.35))
                oval((x-z+1,y-z-3,2*z-2,2*z-1),col)
                oval((x-z+4,y-z,2*z-8,2*z-7),mix(col,(232,213,167),.19))
                line([(x-3,y-3),(x+3,y-3),(x+4,y),(x,y+3),(x,y+5)],(235,220,181),2); dot(x,y+8,1,(235,220,181))
        # Central crown insignia, matching the game's gold heraldry.
        cx,cy=246,170
        oval((cx-72,cy+29,144,26),(51,53,45))
        crown=[(cx-67,cy-39),(cx-31,cy-16),(cx,cy-59),(cx+31,cy-16),(cx+67,cy-39),(cx+49,cy+30),(cx-49,cy+30)]
        poly(crown,(179,133,61),(77,63,39),5)
        poly([(cx-60,cy-31),(cx-31,cy-9),(cx,cy-47),(cx+31,cy-9),(cx+60,cy-31),(cx+44,cy+22),(cx-44,cy+22)],(233,194,115),(252,222,159),2)
        poly([(cx,cy-47),(cx+31,cy-9),(cx+60,cy-31),(cx+44,cy+22),(cx,cy+22)],(197,151,73))
        draw.rect(surf,(113,80,42),(cx-49,cy+22,98,11),border_radius=3)
        draw.rect(surf,(238,198,116),(cx-47,cy+23,94,5),border_radius=2)
        for x,y in [(cx-67,cy-39),(cx,cy-59),(cx+67,cy-39)]:
            dot(x,y,7,(113,81,42)); dot(x-1,y-2,5,(248,219,151))
    draw.rect(surf,(213,188,128),(1,1,w-2,h-2),2)
    return surf



# User-supplied artwork, resized for the library cards.
_EXTERNAL_COVERS = {
    'catan_card.jpg': '/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDABIMDRANCxIQDhAUExIVGywdGxgYGzYnKSAsQDlEQz85Pj1HUGZXR0thTT0+WXlaYWltcnNyRVV9hnxvhWZwcm7/2wBDARMUFBsXGzQdHTRuST5Jbm5ubm5ubm5ubm5ubm5ubm5ubm5ubm5ubm5ubm5ubm5ubm5ubm5ubm5ubm5ubm5ubm7/wAARCAA0AGgDASIAAhEBAxEB/8QAGgAAAgMBAQAAAAAAAAAAAAAAAAQCAwUBBv/EADAQAAIBAwIGAQEIAgMAAAAAAAECAwAEERIhBRMxQVFhInEUIzNCUoGRwTJDYrHR/8QAGAEAAwEBAAAAAAAAAAAAAAAAAQIDAAT/xAAfEQACAwACAwEBAAAAAAAAAAAAAQIRIQMSEzFRYUH/2gAMAwEAAhEDEQA/AMTlnxRoq4EYzkfvRqwdyCPVR6Mv5CnR6rminYImnmSKPBZzgA0y9vZ2qa5nec5I0xDC5HXc0tML5ElbFbS2/MVyewxTWlv0n+K1OG3Kvw/mRxJENeAEPbHc0PNIAcyMP3pW0sIOd6ZYRiQArEn1Qysh0upU+CK2LS4flyOctoGxPcnpSkt0T8OWCB1DfKg5IeK7K0YtzbgfJBt3FL6K3RDDdhgivE23TcH9qSu7OWzkxKox2YdDTFFJrGIiI46VzlHPSryRjrVPMIO4p1BsHkOcuip6xRQ6sPdFSPkZFcSRpZ0iiQszHACjOTVahe4O/g1q8Duba0uDzUZFlGnmL1j907ZBGjbxDhyEIytc4+cg30f8R/Zqvi0mJhKELxzRhl36eR/NM8Rt3icMmGR98g7Eec96pmRZuHuuN7V9Qyfynr/Bqe3o/Nxp8efwZ4Ogfhb4BUrLuD22q9o4GGqR9B32J8VTwOXVwqdtP+7z1+NSCc+ZAFBZmC/Sklj1EVSxDHJEdsvJXWJPkcnt2rOZdLFWAyOxFbFzNEgKawmBgAdQKSihTSZ5BqQbd8yHxUGnKdI64VGOia6LIfaGIErr92ngfqP9Um1/l2V1R45D8kbbPv0fpXJRNe3ZlwrMRk6un0FUTlGUkRaJF2IHau6MVFUQlJt2F1aBFMsDcyHOCe6/X/2k9h13rUS5is+GiZ9Y3wq5/EPjHisdWUsBnGoZB8UbYNOyOudqKgNJL6ZAAvc0UbYpIM6HBjwfS1ON8t8s5/ipCRtIztjvXRKrgjYntSU/gyGeC8V0h7W8YvbMx0E9Yie49eq2LYPb3ASYRtHKNLSL0cHuK8rARGkxf4kdAa0OB8R5aCC6bmWxOcfmiPkevVacb9FISrPp6fhSRwQXEBOv7zBIU4BAxjNK/brWxuzi5UupOwUnFJcS4uFUxQzq8p/2KSQo8DPf3XnpI5GbVnUfOd6XrYnSMcPZjjlixGXK+SVP/dRvZ5JjFcWrpLGjYUxnYDwfdeM1uNmJ/emLG/lsZeZEwGdnjI+Lj2Kyj1d0M2mbUl1BE7KFf45xnFQiYXKNNI+lEGJD68D2anbx23Ew0sDOmfxYiwBT37FZXErsPi1syRbxn/LvI3dj/VUbFSLrm4SdwWVQijCKeiiqCkQbZV+opLRIFOcsTt1qQjmO4On6mo1+lBhljbqimioIj6TrIaihf6akVGZyCC2x61SjHPWiiuhYRRZckvFHIT8txmo2xJkU9waKKITQdQ6EsN6TjdgzAHoM0UUi9BZcuJI8sozVLxqM4ooox9GKgxB2JFSB2ye4oooMCIliCNzvXTK/6vdFFKyiAysR1ooooDH/2Q==',
    'corona_cega_card.jpg': '/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDABIMDRANCxIQDhAUExIVGywdGxgYGzYnKSAsQDlEQz85Pj1HUGZXR0thTT0+WXlaYWltcnNyRVV9hnxvhWZwcm7/2wBDARMUFBsXGzQdHTRuST5Jbm5ubm5ubm5ubm5ubm5ubm5ubm5ubm5ubm5ubm5ubm5ubm5ubm5ubm5ubm5ubm5ubm7/wAARCABIAFMDASIAAhEBAxEB/8QAGgAAAgMBAQAAAAAAAAAAAAAAAAQBAwUCBv/EADUQAAEDAgMFBQcDBQAAAAAAAAEAAgMEEQUSITFBUWFxIjKBkaEGExQVksHRVLHhJEJSYvD/xAAYAQADAQEAAAAAAAAAAAAAAAAAAQIDBP/EACERAAMBAAIBBAMAAAAAAAAAAAABAhEDMSESIkGBE1Fh/9oADAMBAAIRAxEAPwDzVTPaTLGxrMosdL5jx1VBkc43J8tFDtXknigBNIybJDnHefNdNznYSumR3sSNuxPUeHT1j8kMZfbbbQDqUNpC1voRs7/L1Vk8LonhvvGuu0Ou11xqLrbbgsMQ/qK2Np4RtL/XQKThdFJpHXG/+0f4Kj8kleijzxDxvPmuCXcT5raqsHmhYZGZZYxtfEb26jaFmPi5KlSfRL1di+Z3E+a7E7xbZ9IUOZY2XCoemmzJKwPEbWB2uUa2Qk43OEYs4+aFGFaUkXceqtjbc6hcW7R6piFuzzVmbNHCsP8AipHGQ5IYxeR/DgBzO5MV2K2b8NRNEcLdw2ePE813Wu+AwqCmZ2XyAPeeZ/At5pGtohRyNa2ZsoI2gW1UQldbX0VWxPj7KDnmdqXOcdON13U0k1JJknYWO4XVtFTyVNVHFD33HQ8Oa0/aPD3U7o5WuL4iMpJ3O/ldDpK1P7MlOy6MmlxGeleCHkgc9QnKqGKtpzU07QH2u9oFgRvIG48QsxrM8jWXAzEC52BaETflmIiFsolY7UEC2vT0WPNKT2ezXjbpZXRkSst4KhwWtilOIKp7WjsaOb0OqzHtsSEJ6tJ6eBH3AhSzuBCRZAHaPVOxxtAYRI12YC4APZ6pId49UxEdPBNmb7NT2ldfELbhe37fZP4XQ0+K4KwSdieFxYJBtttF+I1WfjZFRFDVN1D2gnxFj6j1V3szVZPiIr7bPH7H7LPWuHZ7RtifLj6ZsYNh3y4SPlLXTONgW7A3+U3ViOpp3wyi7Hix5c0s6o6pOmDqaIsdI+S7i67ua46uqfrb8nTMKV6UvBTRYJFFJnq3CUg6MHd6n8LCmnMuIOmH90mYeei9BV1RjpZX6izDbrsC85Qx+9q42gXANz4Ls4bqlV0c/JClqZNbG2AvpbkNzQi5PUhYlQwMlcGvDwDYOF7HnqtXG5g+syNNxCxsXiBr6krIkN3FVxr2ozt+5gzuhCGd0ITArO0kLuN9lTm1U3TDDUpakPiNNIey7Vl+e0f9vVMYZR1V6mN0kWosDZJh+lkwysu3JOM7dmbf/Knyui15WMe+YYb+jk+s/lQcQw/9I/6z+Ui6OnfqyUDkdFz7iId6UfUjx/R4xmqqaaeLJTU72SE6HMT91bTObQQmU2Mp7o5/gJMTRRC0Tcx47lU+Zz3FzzcpdrPgOvPyWPlJuSbkm5PEqkm6guuuSVZnhcywaEKsO0QgeFV1N0ISKC6nMhCADMgkA6IQgAzKLoQgAuouhCAwkHRCEIGf/9k=',
}

def _external_thumbnail(pg, name, size):
    import base64, io
    source=pg.image.load(io.BytesIO(base64.b64decode(_EXTERNAL_COVERS[name])),name)
    w,h=size; iw,ih=source.get_size()
    scale=min(w/iw,h/ih)
    thumb=pg.transform.smoothscale(source,(max(1,round(iw*scale)),max(1,round(ih*scale))))
    tile=pg.Surface((w,h)); tile.fill(SIDE)
    tile.blit(thumb,thumb.get_rect(center=(w//2,h//2)))
    return tile

from collections import OrderedDict

class PygamePainter:
    def __init__(self,pg,surface): self.pg=pg; self.surface=surface; self.fonts={}; self.images={}; self.texts=OrderedDict(); self.custom_background=None
    def rect(self,r,fill=None,outline=None,width=1):
        if fill is not None: self.pg.draw.rect(self.surface,fill,r)
        if outline is not None: self.pg.draw.rect(self.surface,outline,r,width)
    def line(self,a,b,c,width=1): self.pg.draw.line(self.surface,c,a,b,width)
    def circle(self,center,r,fill=None,outline=None,width=1):
        if fill is not None: self.pg.draw.circle(self.surface,fill,center,r)
        if outline is not None: self.pg.draw.circle(self.surface,outline,center,r,width)
    def font(self,style,n):
        fk=(style,n)
        if fk not in self.fonts:
            names='cinzel,georgia,dejavuserif,liberationserif,timesnewroman' if style=='serif' else 'inter,arial,liberationsans,dejavusans'
            self.fonts[fk]=self.pg.font.SysFont(names,n,bold=style=='bold')
        return self.fonts[fk]
    def text(self,value,x,y,size,color,style='sans',align='left',maxw=None):
        key=(str(value),size,color,style,maxw)
        if key not in self.texts:
            if len(self.texts)>=512: self.texts.popitem(last=False)
            n=size
            while True:
                t=self.font(style,n).render(str(value),True,color)
                if maxw is None or t.get_width()<=maxw or n<=10: break
                n-=1
            if maxw and t.get_width()>maxw: t=self.pg.transform.smoothscale(t,(maxw,t.get_height()))
            self.texts[key]=t
        self.texts.move_to_end(key)
        t=self.texts[key]; x=x-t.get_width()//2 if align=='center' else x-t.get_width() if align=='right' else x; self.surface.blit(t,(x,y))
    def image(self,name,r):
        x,y,w,h=r; key=(name,w,h)
        if name=='background.jpg' and self.custom_background is not None:
            self.surface.blit(self.custom_background,(x,y)); return
        if key not in self.images:
            if name in _EXTERNAL_COVERS:
                try:
                    self.images[key]=_external_thumbnail(self.pg,name,(w,h))
                except Exception as exc:
                    # Optional artwork must never stop the library from loading.
                    print("RATLLA external cover:",name,exc)
                    self.images[key]=self.pg.Surface((w,h))
                    self.images[key].fill(PANEL)
                    try:
                        if 'external_cover' in globals():
                            self.images[key]=self.pg.transform.smoothscale(external_cover(self.pg,name[:-9]),(w,h))
                    except Exception:
                        pass
                self.surface.blit(self.images[key],(x,y))
                return
            try:
                source=self.pg.image.load(os.path.join(ASSETS,name))
                source=source.convert_alpha() if name.endswith('.png') else source.convert()
                iw,ih=source.get_size()
                if iw*h>ih*w:
                    cw=max(1,round(ih*w/h)); source=source.subsurface(((iw-cw)//2,0,cw,ih))
                elif iw*h<ih*w:
                    ch=max(1,round(iw*h/w)); source=source.subsurface((0,(ih-ch)//2,iw,ch))
                self.images[key]=self.pg.transform.smoothscale(source,(w,h))
            except (OSError,self.pg.error): self.images[key]=None
        if self.images[key] is None: self.rect(r,PANEL)
        else: self.surface.blit(self.images[key],(x,y))
