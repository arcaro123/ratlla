"""Shared RATLLA interface components, using the existing palette and painter."""
from ratlla_home import SIDE,PANEL,LINE,GOLD,IVORY,MUTED,ACTIVE,contains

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
