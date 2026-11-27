"""Rebase retired violet/mauve decorative tokens in first-party CSS at build time.

Do not touch semantic red, amber or green. Keep lightness and alpha intact.
The Grove stylesheet defines the deliberate new accents and is never transformed.
"""
import colorsys
import re
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
PATTERN=re.compile(r"(?<![\w-])#([0-9a-fA-F]{6})([0-9a-fA-F]{2})?(?![\w-])")

def rebase(match):
    value=match.group(1)
    r,g,b=(int(value[i:i+2],16)/255 for i in (0,2,4))
    h,l,s=colorsys.rgb_to_hls(r,g,b)
    hue=h*360
    if not ((265 <= hue <= 337 and s >= .08) or (337 < hue <= 352 and l >= .67 and s < .75)):
        return match.group(0)
    nh=(155+(hue-265)*.19)/360
    rgb=colorsys.hls_to_rgb(nh,l,min(s,.66))
    return "#"+"".join(f"{round(c*255):02x}" for c in rgb)+(match.group(2) or "")

def apply_palette():
    for path in (ROOT/"static").rglob("*.css"):
        if path.name=="mo9-grove.css":
            continue
        original=path.read_text(encoding="utf-8")
        updated=PATTERN.sub(rebase,original)
        if updated!=original:
            path.write_text(updated,encoding="utf-8")

if __name__=="__main__":
    apply_palette()
