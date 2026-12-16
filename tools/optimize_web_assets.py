"""Optimize only a disposable build's artwork. Keep filenames, dimensions and alpha."""
from pathlib import Path
from io import BytesIO
import json
import sys
from PIL import Image, ImageChops

root=Path(sys.argv[1])
before=after=0
changed=0
for path in sorted(root.rglob("*")):
    if path.suffix.lower() not in (".png",".jpg",".jpeg") or not path.is_file():
        continue
    original=path.read_bytes()
    before+=len(original)
    candidate=original
    try:
        with Image.open(BytesIO(original)) as src:
            if getattr(src,"n_frames",1)!=1:raise ValueError("animated image")
            out=BytesIO()
            if src.format=="PNG":
                src.save(out,format="PNG",optimize=True,compress_level=9)
                data=out.getvalue()
                if len(data)<len(original):
                    with Image.open(BytesIO(data)) as check:
                        if check.size==src.size and check.convert("RGBA").tobytes()==src.convert("RGBA").tobytes():candidate=data
            elif src.format=="JPEG" and src.mode=="RGB":
                # Re-encode only when a substantial saving is possible at high quality.
                src.save(out,format="JPEG",quality=90,optimize=True,progressive=True,
                         subsampling=0,icc_profile=src.info.get("icc_profile"),exif=src.info.get("exif",b""))
                data=out.getvalue()
                if len(data)<len(original)*.85:
                    with Image.open(BytesIO(data)) as check:
                        if check.size==src.size:
                            from PIL import ImageStat
                            diff=ImageChops.difference(src,check.convert("RGB"))
                            if max(ImageStat.Stat(diff).mean)<=2.0:candidate=data
    except (OSError,ValueError,TypeError):
        pass
    if candidate is not original:
        path.write_bytes(candidate);changed+=1
    after+=len(candidate)
assert after<=before
report={"image_bytes_before":before,"image_bytes_after":after,"images_optimized":changed,"saved_bytes":before-after}
print(json.dumps(report,indent=2))
if len(sys.argv)>2:Path(sys.argv[2]).write_text(json.dumps(report,indent=2),encoding="utf-8")
