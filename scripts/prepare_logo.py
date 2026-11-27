"""Generate the MONIC 09 signature monogram and editorial wordmark."""
from pathlib import Path
from io import BytesIO
import base64
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
BRAND = ROOT / "static" / "brand"
DISPLAY = BRAND / "monic09-logo-transparent.png"
OFFICIAL = BRAND / "monic09-official-logo.svg"
INK = "#18233a"
BLUE = "#5579f5"

def font(size, family="DejaVuSans.ttf"):
    try:
        return ImageFont.truetype(family, size)
    except OSError:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/"+family,size)

def mark():
    # A compact, recognizable M ribbon. The exact same mark is used in
    # the horizontal identity, browser tab, receipts and touch icon.
    scale=4
    im=Image.new("RGBA",(352*scale,352*scale))
    d=ImageDraw.Draw(im)
    def polygon(points,color):
        d.polygon([(round(x*scale),round(y*scale)) for x,y in points],fill=color)
    d.rounded_rectangle((12*scale,12*scale,340*scale,340*scale),radius=91*scale,fill=INK)
    polygon([(65,258),(65,94),(101,94),(176,174),(251,94),(287,94),(287,258),(246,258),(246,155),(176,229),(106,155),(106,258)],"#ffffff")
    polygon([(251,94),(287,94),(287,258),(246,258),(246,155),(176,229),(148,199)],BLUE)
    return im.resize((352,352),Image.Resampling.LANCZOS)

def spaced_text(draw,xy,value,f,fill,tracking):
    x,y=xy
    for char in value:
        draw.text((x,y),char,font=f,fill=fill)
        x+=draw.textlength(char,font=f)+tracking

def prepare_logo():
    BRAND.mkdir(parents=True,exist_ok=True)
    icon=mark()
    artwork=Image.new("RGBA",(1240,352))
    artwork.alpha_composite(icon,(0,0))
    d=ImageDraw.Draw(artwork)
    spaced_text(d,(378,49),"MONIC",font(119,"DejaVuSans-Bold.ttf"),INK,-3)
    spaced_text(d,(855,49),"09",font(119,"DejaVuSans.ttf"),BLUE,-3)
    spaced_text(d,(386,216),"ENTERPRISE",font(36,"DejaVuSans-Bold.ttf"),INK,13)
    artwork.save(DISPLAY,"PNG",optimize=True)
    with BytesIO() as buffer:
        artwork.save(buffer,"PNG",optimize=True)
        encoded=base64.b64encode(buffer.getvalue()).decode("ascii")
    OFFICIAL.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1240 352" role="img" aria-label="MONIC 09 Enterprise"><image width="1240" height="352" href="data:image/png;base64,{encoded}"/></svg>\n',encoding="utf-8")
    for size in (16,32,48,96,180,192,512):
        tile=icon.resize((size,size),Image.Resampling.LANCZOS)
        tile.save(BRAND/f"favicon-{size}.png","PNG",optimize=True)
    icon.save(BRAND/"monic09-symbol.png","PNG",optimize=True)
    (BRAND/"apple-touch-icon.png").write_bytes((BRAND/"favicon-180.png").read_bytes())
    with Image.open(BRAND/"favicon-96.png") as fav:
        fav.save(BRAND/"favicon.ico",format="ICO",sizes=[(16,16),(32,32),(48,48)])

if __name__=="__main__":
    prepare_logo()
    from rebase_grove_palette import apply_palette
    apply_palette()
    print("MONIC 09 signature identity generated.")
