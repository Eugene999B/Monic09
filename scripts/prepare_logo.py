"""Generate the MO9 Grove mark, wordmark and icon for all delivery channels."""
from pathlib import Path
from io import BytesIO
import base64
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
BRAND = ROOT / "static" / "brand"
DISPLAY = BRAND / "monic09-logo-transparent.png"
OFFICIAL = BRAND / "monic09-official-logo.svg"
INK = "#07594f"
SUN = "#ffcf54"

def mark():
    im = Image.new("RGBA", (352, 352))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((16,16,336,336),radius=76,fill=INK)
    d.line([(70,224),(70,100),(138,172),(204,100),(204,224)],fill="#fffef5",width=24,joint="curve")
    for x,y in [(70,224),(70,100),(138,172),(204,100),(204,224)]:
        d.ellipse((x-12,y-12,x+12,y+12),fill="#fffef5")
    d.ellipse((196,112,292,208),outline=SUN,width=24)
    d.arc((132,110,292,264),start=0,end=88,fill=SUN,width=24)
    d.ellipse((200,252,224,276),fill=SUN)
    return im

def font(size,bold=False):
    name="DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    try:
        return ImageFont.truetype(name,size)
    except OSError:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/"+name,size)

def prepare_logo():
    BRAND.mkdir(parents=True,exist_ok=True)
    icon=mark()
    artwork=Image.new("RGBA",(1240,352))
    artwork.alpha_composite(icon,(0,0))
    d=ImageDraw.Draw(artwork)
    d.text((386,56),"MONIC 09",font=font(108,True),fill=INK)
    x=392
    f=font(43,True)
    for letter in "ENTERPRISE":
        d.text((x,200),letter,font=f,fill="#47645e")
        x+=int(d.textlength(letter,font=f))+12
    artwork.save(DISPLAY,"PNG",optimize=True)
    with BytesIO() as buffer:
        artwork.save(buffer,"PNG",optimize=True)
        encoded=base64.b64encode(buffer.getvalue()).decode("ascii")
    OFFICIAL.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1240 352" role="img" aria-label="MONIC 09 Enterprise"><image width="1240" height="352" href="data:image/png;base64,{encoded}"/></svg>\n',encoding="utf-8")
    for size in (16,32,48,96,180,192,512):
        tile=icon.resize((size,size),Image.Resampling.LANCZOS)
        tile.save(BRAND/f"favicon-{size}.png","PNG",optimize=True)
    (BRAND/"apple-touch-icon.png").write_bytes((BRAND/"favicon-180.png").read_bytes())
    with Image.open(BRAND/"favicon-96.png") as fav:
        fav.save(BRAND/"favicon.ico",format="ICO",sizes=[(16,16),(32,32),(48,48)])

if __name__=="__main__":
    prepare_logo()
    from rebase_grove_palette import apply_palette
    apply_palette()
    print("MO9 Grove brand assets generated.")
