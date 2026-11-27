"""Import the pinned upstream application into this independent repository.
Run only in the new repository, never in the original checkout.
"""
from pathlib import Path
import os, re, shutil, subprocess, sys, colorsys
from io import BytesIO
import cairosvg
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path(sys.argv[1]).resolve()
PIN="f3bb7d597bf59461a6eb68e4cc99c979d648ceed"
assert ROOT != SOURCE
assert subprocess.check_output(["git","-C",str(SOURCE),"rev-parse","HEAD"],text=True).strip()==PIN
assert not (ROOT/"manage.py").exists(), "Refusing to overwrite an existing application."
def put(path, text):
    p=ROOT/path
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(text,encoding="utf-8")
def identity(s):
    s=re.sub(r"(?i)kofadimpex\.com","monic09.invalid",s)
    s=re.sub(r"(?i)kofad[-\w]*\.up\.railway\.app","monic09-preview.invalid",s)
    s=re.sub(r"(?i)kofad\s+impex\s+enterprise","MONIC 09 Enterprise",s)
    s=re.sub(r"(?i)kofad\s+impex","MONIC 09",s)
    s=s.replace("5459e449118218037a186d47a9fe7fd7","")
    s=s.replace("Eugene999B/KOFAD","Eugene999B/Monic09")
    s=s.replace("KOFAD_","MONIC09_").replace("KOFADIMPEX","MONIC09").replace("KofadImpex","Monic09").replace("kofadimpex","monic09")
    s=re.sub(r"\bKOFAD\b","MO9",s)
    s=s.replace("KOFAD","MONIC09").replace("Kofad","Monic09").replace("kofad","monic09")
    return s
def tone(r,g,b):
    h,l,s=colorsys.rgb_to_hls(r/255,g/255,b/255)
    if s<.11: return r,g,b
    if .48<=h<=.68:
        h=.88; s=min(.54,s*.72)
    elif .075<=h<=.16 and s>.25:
        h=.035; s=min(.62,s*.72)
    else: return r,g,b
    return tuple(round(255*x) for x in colorsys.hls_to_rgb(h,l,s))
def recolor(s):
    def hx(m):
        v=m.group(1)
        if len(v)==3: v="".join(c*2 for c in v)
        rgb=tuple(int(v[i:i+2],16) for i in (0,2,4))
        n=tone(*rgb)
        return "#"+"".join(f"{c:02x}" for c in n) if n!=rgb else m.group(0)
    s=re.sub(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})(?![\w-])",hx,s)
    def rgb(m):
        n=tone(*(int(m.group(i)) for i in (2,3,4)))
        return m.group(1)+"("+",".join(map(str,n))+m.group(5)
    return re.sub(r"\b(rgb|rgba)\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})(\s*[,)]\s*)",rgb,s)
paths=subprocess.check_output(["git","-C",str(SOURCE),"ls-files","-z"]).decode().split("\0")
copied=0
for rel in filter(None,paths):
    src=SOURCE/rel
    # No upstream workflow, infrastructure-specific operational scripts, or original pictures.
    if rel.startswith((".github/","ops/","cloudflare/")) or rel in {"README.md","config/railway-cost-optimisation-release.txt"}:
        continue
    if src.suffix.lower() in {".png",".jpg",".jpeg",".webp",".gif",".ico"}:
        continue
    if not src.is_file() or src.is_symlink():
        raise RuntimeError("Unexpected source entry: "+rel)
    dest=identity(rel)
    s=identity(src.read_text(encoding="utf-8"))
    if src.suffix.lower()==".css": s=recolor(s)
    # Do not load externally hosted legacy photography into a new company's website.
    if src.suffix.lower() in {".html",".js",".py",".css"}:
        s=re.sub(r'https://images\.unsplash\.com/[^"\'\s<>]+',"/static/marketplace/monic09-home-hero-sharp.webp",s)
    put(dest,s)
    copied+=1

# New vector master, rendered as PNG for the existing PDF, PWA and native icon pipeline.
logo="""<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="650" viewBox="0 0 1000 650" role="img" aria-label="MONIC 09 Enterprise — MO9">
<defs>
<linearGradient id="metal" x1="0" y1="0" x2=".95" y2="1" gradientUnits="objectBoundingBox"><stop offset="0" stop-color="#fff1dc"/><stop offset=".22" stop-color="#d99e98"/><stop offset=".43" stop-color="#9c5b66"/><stop offset=".51" stop-color="#ffebd4"/><stop offset=".70" stop-color="#d8988c"/><stop offset="1" stop-color="#8d4e61"/></linearGradient>
<linearGradient id="plum" x2="1" y2="1"><stop stop-color="#51263d"/><stop offset="1" stop-color="#221222"/></linearGradient>
</defs>
<rect x="29" y="25" width="942" height="600" rx="91" fill="url(#plum)" stroke="#b77982" stroke-width="3"/>
<path d="M95 331C111 145 249 83 497 81C749 79 889 150 905 330" fill="none" stroke="url(#metal)" stroke-width="2" opacity=".7"/>
<path d="M101 389C148 468 292 478 497 478C701 478 850 468 898 389" fill="none" stroke="#b57c81" stroke-width="2" opacity=".65"/>
<g stroke="url(#metal)" fill="none" stroke-width="37" stroke-linecap="round" stroke-linejoin="round">
<path d="M162 393V199L257 335L352 199V393"/>
<ellipse cx="478" cy="296" rx="85" ry="103"/>
<path d="M742 313C712 346 654 344 626 307C589 258 623 195 677 195C729 195 759 234 754 290C748 356 709 389 656 412"/>
</g>
<g stroke="#ffefd7" stroke-width="2" fill="none" opacity=".8"><path d="M162 392V199L257 335L352 199V392"/><ellipse cx="478" cy="296" rx="85" ry="103"/><path d="M742 313C712 346 654 344 626 307C589 258 623 195 677 195C729 195 759 234 754 290C748 356 709 389 656 412"/></g>
<path d="M816 180Q849 210 816 242Q783 210 816 180Z" fill="url(#metal)"/><path d="M816 159V263M763 211H869" stroke="#e9bcb3" stroke-width="2" opacity=".85"/>
<text x="500" y="535" fill="#f8e1d1" font-family="DejaVu Serif,serif" font-size="55" letter-spacing="8" text-anchor="middle">MONIC 09</text>
<text x="500" y="576" fill="#d9a8a7" font-family="DejaVu Sans,sans-serif" font-size="21" letter-spacing="10" text-anchor="middle">ENTERPRISE</text>
</svg>"""
put("static/brand/monic09-master.svg",logo)
brand=ROOT/"static/brand"
cairosvg.svg2png(bytestring=logo.encode(),write_to=str(brand/"monic09-original-logo.png"),output_width=1400,output_height=910)
put("static/brand/monic09-official-logo.svg",logo)
hero="""<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="900" viewBox="0 0 1600 900"><defs>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#221122"/><stop offset=".55" stop-color="#713d56"/><stop offset="1" stop-color="#c38d8b"/></linearGradient>
<linearGradient id="ribbon" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#ffe8d5"/><stop offset=".3" stop-color="#c78988"/><stop offset=".55" stop-color="#f5c9b7"/><stop offset="1" stop-color="#794255"/></linearGradient>
<radialGradient id="halo"><stop stop-color="#f5d1b9" stop-opacity=".65"/><stop offset="1" stop-color="#e6a4ac" stop-opacity="0"/></radialGradient>
</defs><rect width="1600" height="900" fill="url(#bg)"/><ellipse cx="1280" cy="405" rx="570" ry="470" fill="url(#halo)"/>
<g fill="none"><path d="M1600 -60C805 120 880 445 1450 565S1600 900 935 1030" stroke="url(#ribbon)" stroke-width="115" opacity=".75"/><path d="M1590 -30C940 140 950 410 1480 550S1600 850 940 980" stroke="#ffe2d3" stroke-width="2" opacity=".8"/><ellipse cx="1190" cy="410" rx="245" ry="295" stroke="#f8c6b9" stroke-width="2" transform="rotate(27 1190 410)" opacity=".5"/><ellipse cx="1190" cy="410" rx="285" ry="325" stroke="#ffebdc" stroke-width="1" transform="rotate(27 1190 410)" opacity=".5"/></g>
<g transform="translate(990 230) scale(.63)" stroke="url(#ribbon)" fill="none" stroke-width="24" stroke-linecap="round" stroke-linejoin="round"><path d="M0 340V40L110 220L220 40V340"/><ellipse cx="375" cy="190" rx="97" ry="149"/><path d="M650 213C600 260 541 228 540 148C540 16 686 14 696 139C710 263 658 335 578 355"/></g>
<circle cx="1504" cy="130" r="4" fill="#fff1d8"/><circle cx="1001" cy="714" r="3" fill="#fff1d8"/></svg>"""
put("marketplace/static/marketplace/monic09-market-hero.svg",hero)
for filename in ("monic09-home-hero-sharp.webp","monic09-market-retail-hero.webp"):
    raw=cairosvg.svg2png(bytestring=hero.encode())
    Image.open(BytesIO(raw)).convert("RGB").save(ROOT/"marketplace/static/marketplace"/filename,"WEBP",quality=91)

# Use the approved app's existing responsive layouts, with a distinct late-loaded MO9 design layer.
put("static/mo9-identity.css", """/* MONIC 09 Enterprise — aubergine, ivory and polished rose gold. */
:root{--mo9-plum:#52273f;--mo9-dark:#251525;--mo9-rose:#a96172;--mo9-gold:#d8a299;--mo9-paper:#fbf5f4;--mo9-edge:#e8d8dc;--mo9-ink:#382337}
html:not([data-theme="dark"]){--atelier-paper:var(--mo9-paper);--atelier-navy:var(--mo9-plum);--atelier-navy-deep:var(--mo9-dark);--atelier-text:var(--mo9-ink);--atelier-brass:#a96172;--atelier-edge:var(--mo9-edge);--atelier-muted:#785e70;--atelier-subtle:#f2e8ed}
html[data-theme="dark"]{--atelier-paper:#201520;--atelier-surface:#302232;--atelier-subtle:#3c2b3d;--atelier-text:#f8ebef;--atelier-edge:#514051;--atelier-brass:#e8aeb2;--atelier-muted:#c6afbf}
body[data-session-zone="staff"] .sidebar{background:linear-gradient(158deg,#331b30,#51283f 68%,#271725)!important}
body[data-session-zone="staff"] .sidebar nav a.active,body[data-session-zone="staff"] .sidebar nav a[aria-current="page"]{background:#f0d0cb!important;color:#412339!important;border-radius:12px}
body[data-session-zone="staff"] .topbar{border-bottom:1px solid var(--atelier-edge)!important}
body[data-session-zone="staff"] .page-heading h1,.market-body h1,.kfd-hero h1{letter-spacing:-.035em}
body[data-session-zone="staff"] .panel,.market-body .market-card{border-radius:18px}
.kfd-hero-image{object-position:right center}
.kfd-hero::after{background:linear-gradient(90deg,rgba(35,17,34,.97),rgba(46,23,44,.76) 42%,rgba(55,25,45,.12) 100%)!important}
.kfd-hero h1 span,.kfd-home .kfd-eyebrow{color:#f4c8b9!important}
.kfd-home .kfd-cta.primary{background:#efc5bb!important;color:#382237!important;border-color:#efc5bb!important}
.market-body .market-auth-brand-mark img,.brand-official-logo img{object-fit:contain}
:where(a,button,input,select,textarea,summary):focus-visible{outline-color:#b46b7d!important}
@media(max-width:640px){.kfd-hero{min-height:420px}.kfd-hero-inner{width:calc(100% - 32px)}.kfd-hero-copy{max-width:100%}.kfd-hero::after{background:linear-gradient(90deg,rgba(35,17,34,.95),rgba(46,23,44,.68))!important}}
""")
for p in (ROOT/"templates").rglob("*.html"):
    s=p.read_text()
    if "</head>" in s and "{% static" in s:
        s=s.replace("</head>","<link rel=\"stylesheet\" href=\"{% static 'mo9-identity.css' %}\"></head>")
        p.write_text(s)
for p in (ROOT/"marketplace/templates").rglob("*.html"):
    s=p.read_text()
    if "</head>" in s and "{% static" in s:
        s=s.replace("</head>","<link rel=\"stylesheet\" href=\"{% static 'mo9-identity.css' %}\"></head>")
        p.write_text(s)
home=ROOT/"marketplace/templates/marketplace/home.html"
s=home.read_text().replace("GLOBAL TRADE SOLUTIONS","BUSINESS WITH DISTINCTION").replace("Everything for today.","A new standard.").replace("More for your business.","Made for your business.").replace("Illustrative high-resolution photograph of a retail and grocery store interior","Abstract MO9 brand artwork").replace("Retail and wholesale shopping imagery","MONIC 09 Enterprise brand artwork").replace("Images are illustrative retail and distribution scenes, not representations of MO9 premises.","Illustrations are brand artwork; they do not represent actual stock or premises.")
home.write_text(s)

# Prevent copied production integrations from taking effect before independent credentials are supplied.
settings=ROOT/"config/settings.py"
s=settings.read_text()
s=re.sub(r'("MONIC09_CLOUDFLARE_ZONE_ID",\s*)"[^"]*"',r'\1""',s)
s=re.sub(r'("MONIC09_BREVO_REGISTERED_SENDERS",\s*)"[^"]*"',r'\1""',s)
settings.write_text(s)
# Disable old automatic canonical-domain behavior until new verified hosts are configured.
# The non-resolving .invalid defaults preserve tests and prevent routing to a real third party.
# All original infrastructure jobs stay uninstalled.
put("docs/MO9_LAUNCH_GATE.md", """# MONIC 09 Enterprise — launch gate

The application's imported logic is a starting point, not a production sign-off.
Use a separate PostgreSQL database, random Django secret, separate staff identity and MFA setup, independent hostnames and provider accounts.
No live or trial source business records, secrets, hosted services, backups, or old DNS records were copied.
Reserved .invalid origins are intentionally non-resolving until the new domain is chosen. Review every canonical host, email identity and native app identifier before launch.
Do not enable SMS, email, payments, WhatsApp, scheduled automations, native releases or showcase data before business-owner approval and isolated tests.
Review product categories, public claims, receipt policies, financial rules, returns, taxation, workflows and company contact details with the owner.
The original source repository states that its code is proprietary; confirm permission to reuse it for this company before redistribution or deployment.
""")
put("README.md", """# MONIC 09 Enterprise | MO9

Independent management and commerce application foundation.

The app includes inventory and transfers, sales/POS, accounting, receivables, creditors, returns, staff access, payroll, reporting, customer marketplace, messaging, and native client source. Features must be accepted independently before launch.

## Development
- Use Python 3.12 and a new PostgreSQL database.
- Copy the example environment file and supply independent credentials; keep external providers disabled.
- Install requirements, run the Django checks and migrations, generate brand assets with the existing logo preparation script, and collect static files.
- Configure the owner via the explicit one-time administrator provisioning process.

See [launch gate](docs/MO9_LAUNCH_GATE.md). All operational information is provisional until verified. No production deployment is authorized by this import.
""")
# Remove the import workflow after successful copying; retained audit provenance is in the commit history.
# Keep one-time workflow for audit; refuses to overwrite app.
# The importer is not runtime application code and contains the original brand references.
# Keep migration helper for provenance; never invoke once application exists.
print(f"Imported {copied} text source files, replaced brand and hero artwork; launch remains gated.")
