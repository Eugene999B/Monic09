"""Unify decorative teal, purple and old gold colors into the MO9 blue family at asset build time; preserve semantic success/error/warning hues."""
import colorsys
import re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PATTERN=re.compile(r"(?<![\w-])#([0-9a-fA-F]{6})([0-9a-fA-F]{2})?(?![\w-])")
EXACT={"ffcf54":"e2eaff","ffe1cc":"e9edfa","f6f8f0":"f5f7fb","fffefa":"ffffff","fffef5":"ffffff","d9eddf":"e8edff","eaf3e9":"eef2fc","07594f":"3456c9","173c35":"18233a","47645e":"586478","d9e7df":"dfe4ef","20796b":"3456c9"}
def rebase(match):
    value=match.group(1).lower()
    alpha=match.group(2) or ""
    if value in EXACT:
        return "#"+EXACT[value]+alpha
    r,g,b=(int(value[i:i+2],16)/255 for i in (0,2,4))
    h,l,s=colorsys.rgb_to_hls(r,g,b)
    hue=h*360
    if not ((155 <= hue <= 210 or 265 <= hue <= 352) and s>=.08):
        return match.group(0)
    rgb=colorsys.hls_to_rgb(225/360,l,min(s,.64))
    return "#"+"".join(f"{round(c*255):02x}" for c in rgb)+alpha
def apply_palette():
    for path in (ROOT/"static").rglob("*.css"):
        if path.name in {"mo9-simple.css", "mo9-workspace-refresh.css", "mo9-theme.css", "mo9-verify.css"}:
            continue
        original=path.read_text(encoding="utf-8")
        updated=PATTERN.sub(rebase,original)
        if updated!=original:
            path.write_text(updated,encoding="utf-8")
if __name__=="__main__":
    apply_palette()
