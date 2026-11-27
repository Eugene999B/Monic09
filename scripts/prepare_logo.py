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
BLUE = "#3456c9"

def font(size, family="DejaVuSans.ttf"):
    try:
        return ImageFont.truetype(family, size)
    except OSError:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/"+family,size)

def mark():
    # Open, two-tone M/09 lettermark. No badge, background or gradient.
    scale=4
    im=Image.new("RGBA",(352*scale,352*scale))
    d=ImageDraw.Draw(im)
    def line(points, fill, width):
        p=[(round(x*scale),round(y*scale)) for x,y in points]
        d.line(p,fill=fill,width=width*scale,joint="curve")
        r=width*scale/2
        for x,y in (p[0],p[-1]):
            d.ellipse((x-r,y-r,x+r,y+r),fill=fill)
    # A bespoke rising M, joined with softly rounded corners.
    line([(37,254),(37,100),(103,175),(169,100),(169,254)],INK,26)
    # The circular O also forms the head of the 9.
    d.ellipse((198*scale,86*scale,320*scale,208*scale),outline=BLUE,width=26*scale)
    # A sweeping 9 descender, sampled from a cubic Bezier for crisp PNGs.
    points=[]
    for i in range(65):
        t=i/64
        u=1-t
        x=u**3*307+3*u*u*t*307+3*u*t*t*277+t**3*223
        y=u**3*147+3*u*u*t*220+3*u*t*t*249+t**3*267
        points.append((x,y))
    line(points,BLUE,26)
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
    spaced_text(d,(388,67),"MONIC 09",font(106,"DejaVuSerif.ttf"),INK,3)
    d.line((393,210,1057,210),fill="#d4dbea",width=2)
    spaced_text(d,(393,230),"ENTERPRISE",font(35,"DejaVuSans.ttf"),BLUE,12)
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
    print("MONIC 09 signature identity generated.")
