"""Build two resized, color-graded crops from a licensed Stratego photograph."""
from pathlib import Path
from PIL import Image, ImageOps, ImageEnhance
import sys
src=Path(sys.argv[1])
dest=Path(sys.argv[2])
with Image.open(src) as im:
    im=ImageOps.exif_transpose(im).convert("RGB")
    w,h=im.size
    # Remove the rulebook in the background, concentrate on the blue pieces.
    im=im.crop((int(w*.04),int(h*.38),int(w*.96),int(h*.88)))
    im=ImageEnhance.Contrast(im).enhance(1.13)
    im=ImageEnhance.Color(im).enhance(.84)
    im=ImageEnhance.Brightness(im).enhance(.88)
    for name,size in (("stratego_hero.jpg",(1010,544)),("stratego_card.jpg",(369,306))):
        ImageOps.fit(im,size,method=Image.Resampling.LANCZOS,centering=(.5,.5)).save(dest/name,quality=88,optimize=True)
