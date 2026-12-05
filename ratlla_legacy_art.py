"""Load lossless legacy graphics from packaged assets, or original source fallback."""
import os
import base64
import zlib
ROOT=os.path.join(os.path.dirname(__file__),"assets","legacy")
def cover(pg,key,size):
    try:return pg.image.load(os.path.join(ROOT,"cover_"+key+".png")).convert_alpha()
    except (OSError,pg.error):
        from ratlla_legacy_covers import MENU_IMAGE_DATA
        raw=zlib.decompress(base64.b64decode(MENU_IMAGE_DATA[key]))
        return pg.image.fromstring(raw,size,"RGBA").convert_alpha()
def landscape(pg,name):
    try:return pg.image.load(os.path.join(ROOT,"land_"+name+".png")).convert()
    except (OSError,pg.error):
        from ratlla_legacy_landscapes import _SHOP_LANDSCAPES
        size,data=_SHOP_LANDSCAPES[name]
        return pg.image.fromstring(zlib.decompress(base64.b64decode(data)),size,"RGB").convert()
