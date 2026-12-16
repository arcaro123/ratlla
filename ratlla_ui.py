"""Shared RATLLA interface components, using the existing palette and painter."""
from ratlla_home import SIDE,PANEL,LINE,GOLD,IVORY,MUTED,ACTIVE,contains,mix,TITLES

def section(p,r,title):
    p.rect(r,PANEL,LINE)
    p.rect((r[0],r[1],3,r[3]),GOLD)
    p.text(title,r[0]+12,r[1]+9,15,GOLD,"bold",maxw=r[2]-24)

def button(p,r,label,mouse,enabled=True,accent=False):
    from ratlla_academy import btn
    btn(p,r,label,mouse,enabled,accent)

def status(p,label,x,y):
    p.circle((x+4,y+9),4,None,GOLD,1)
    p.text(label,x+15,y,15,MUTED,maxw=605)

def shade(pg,p):
    surface=pg.Surface(p.surface.get_size(),pg.SRCALPHA)
    surface.fill((7,16,19,190))
    p.surface.blit(surface,(0,0))

def screen(p,title,subtitle,section_name="MULTIJUGADOR"):
    p.image("background.jpg",(0,0,700,750))
    p.rect((0,0,700,106),SIDE)
    p.rect((24,12,3,15),GOLD)
    p.text("RATLLA / "+section_name,35,12,14,GOLD,"bold",maxw=625)
    p.text(title,24,34,36,IVORY,"serif",maxw=652)
    p.text(subtitle,24,79,18,MUTED,maxw=652)
    p.line((24,105),(676,105),LINE)

def game_card(p,r,key,mouse,enabled=True):
    x,y,w,h=r
    hover=enabled and contains(r,mouse)
    p.rect(r,mix(PANEL,ACTIVE,.7) if hover else SIDE,GOLD if hover else LINE)
    p.image(key+"_hero.jpg",(x+1,y+1,101,h-2))
    p.rect((x+102,y+1,1,h-2),LINE)
    p.text(TITLES[key],x+115,y+8,19,IVORY if enabled else MUTED,"bold",maxw=w-138)
    p.text("2 jugadors · Estratègia",x+115,y+34,12,MUTED,maxw=w-139)
    if enabled:p.text("›",x+w-12,y+16,23,GOLD,align="right")

def participant(p,r,name,connected,ready,mine=False,occupied=True):
    x,y,w,h=r
    p.rect(r,PANEL,GOLD if mine else LINE)
    p.circle((x+34,y+33),19,SIDE,GOLD if mine else LINE,1)
    p.text(name[:1].upper() if occupied else "?",x+34,y+21,21,GOLD,"bold",align="center")
    p.text(name,x+62,y+13,19,IVORY,"bold",maxw=w-77)
    p.text("Tu" if mine else "Rival" if occupied else "Plaça disponible",x+62,y+37,12,MUTED,maxw=w-77)
    p.line((x+12,y+61),(x+w-12,y+61),LINE)
    color=(142,194,163) if connected else MUTED
    p.circle((x+18,y+82),4,color)
    p.text("Connectat" if connected else "Desconnectat" if occupied else "Esperant rival",x+30,y+73,15,color,maxw=w-42)
    p.text("Preparat" if ready else "Pendent de confirmar",x+13,y+106,17,(142,194,163) if ready else IVORY,"bold" if ready else "sans",maxw=w-25)

def code_panel(p,r,code):
    x,y,w,h=r
    p.rect(r,SIDE,LINE)
    p.text("CODI D’INVITACIÓ",x+w//2,y+9,13,GOLD,"bold",align="center")
    p.text(code,x+w//2,y+31,42,IVORY,"bold",align="center")
