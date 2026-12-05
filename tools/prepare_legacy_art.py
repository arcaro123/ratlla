"""Convert embedded legacy images to lossless PNG in a build staging folder only."""
import base64,importlib.util,sys,zlib
from pathlib import Path
from PIL import Image
root=Path(sys.argv[1]).resolve()
out=root/"assets"/"legacy";out.mkdir(parents=True,exist_ok=True)
def load(name):
    spec=importlib.util.spec_from_file_location(name,root/(name+".py"))
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod
def convert(filename,mode,size,encoded):
    raw=zlib.decompress(base64.b64decode(encoded))
    img=Image.frombytes(mode,size,raw)
    path=out/filename
    img.save(path,optimize=True)
    with Image.open(path) as restored:
        assert restored.mode==mode and restored.size==size and restored.tobytes()==raw
cover=load("ratlla_legacy_covers")
for key,data in cover.MENU_IMAGE_DATA.items():convert("cover_"+key+".png","RGBA",(356,274),data)
land=load("ratlla_legacy_landscapes")
for key,(size,data) in land._SHOP_LANDSCAPES.items():convert("land_"+key+".png","RGB",size,data)
names=["ratlla_legacy_covers","ratlla_legacy_landscapes"]
old=sum((root/(n+".py")).stat().st_size for n in names)
(root/(names[0]+".py")).write_text("MENU_IMAGE_DATA = {}\n")
(root/(names[1]+".py")).write_text("_SHOP_LANDSCAPES = {}\n")
new=sum(p.stat().st_size for p in out.glob("*.png"))
print(f"Legacy source bytes: {old}; lossless image bytes: {new}; {len(list(out.glob('*.png')))} images verified pixel-for-pixel")
