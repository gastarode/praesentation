# gastaro Pitch V2: Recherche, Texte, Bau, Upload (laeuft in der Composio-Workbench)
# Nutzung: exec(requests.get(RAW+"pipeline.py").text) ; dann research_all(C), gen_all(R), build_all(...), push_all(...)
import json, re, os, io, time, types, secrets, unicodedata, collections, html as HT, logging, warnings
import requests
from urllib.parse import urljoin, urlparse
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
logging.getLogger("pypdf").setLevel(logging.ERROR); warnings.filterwarnings("ignore")
Image.MAX_IMAGE_PIXELS = 60_000_000
RAW = "https://raw.githubusercontent.com/gastarode/praesentation/main/_vorlage-v2/"
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/124 Safari/537.36", "Accept-Language": "de-DE,de"}
W = "/mnt/files/pv2"; os.makedirs(W, exist_ok=True)


def get(u, t=15):
    try: return requests.get(u, headers=UA, timeout=t, allow_redirects=True)
    except Exception: return None


def text_of(h):
    h = re.sub(r'(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>', ' ', h); h = re.sub(r'(?s)<[^>]+>', ' ', h)
    return re.sub(r'\s+', ' ', HT.unescape(h)).strip()


GRAY = lambda r, g, b: max(r, g, b) - min(r, g, b) < 18
BADF = {"inherit", "sans-serif", "serif", "arial", "helvetica", "initial", "monospace", "system-ui", "-apple-system", "times new roman", "georgia", "verdana", "eicons", "fontawesome", "font awesome 5 free", "font awesome 5 brands", "font awesome 6 free", "dashicons", "swiper-icons", "star", "var", "icomoon", "elementskit", "themify", "ionicons", "slick", "revicons", "genericons", "squarespace-ui-font"}
IMGRE = re.compile(r'(?i)\.(jpe?g|png|webp)(\?|$)')
BADIMG = re.compile(r'(?i)icon|logo|flag|payment|sprite|avatar|google|facebook|insta|tripadvisor|badge|placeholder|lazy|blank|pixel')


def imgs_from(h, base):
    out = []; logo = None
    for tag in re.findall(r'(?is)<img[^>]+>', h):
        src = re.search(r'(?i)\b(?:data-src|data-lazy-src|src)=["\']([^"\']+)', tag)
        if not src: continue
        s = urljoin(base, HT.unescape(src.group(1)))
        ss = re.search(r'(?i)(?:data-)?srcset=["\']([^"\']+)', tag)
        if ss:
            parts = [p.strip().split(' ') for p in ss.group(1).split(',') if p.strip()]
            try: s = urljoin(base, sorted(parts, key=lambda p: int(re.sub(r'\D', '', p[1]) or 0) if len(p) > 1 else 0)[-1][0])
            except Exception: pass
        if s.startswith('data:'): continue
        if not logo and re.search(r'(?i)logo', tag): logo = s; continue
        if IMGRE.search(s) and not BADIMG.search(s): out.append(s)
    for bg in re.findall(r'background(?:-image)?\s*:[^;"]*url\(["\']?([^"\')]+)', h):
        s = urljoin(base, bg)
        if IMGRE.search(s) and not BADIMG.search(s): out.append(s)
    return out, logo


def research(c):
    cid, name, ort, web, typ, kue, adr = c
    o = dict(id=cid, name=name, ort=ort, website=web, typ=typ, kueche=kue, adresse=adr)
    r = get(web)
    if not r or r.status_code >= 400: o["fehler"] = "webseite nicht erreichbar"; return o
    base = r.url; h = r.text; o["final"] = base
    o["title"] = text_of((re.search(r'(?is)<title>(.*?)</title>', h) or [None, ""])[1])[:150]
    m = re.search(r'(?is)<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']*)', h); o["desc"] = HT.unescape(m.group(1))[:300] if m else ""
    css = h
    for href in re.findall(r'(?i)<link[^>]+href=["\']([^"\']+\.css[^"\']*)', h)[:8]:
        if 'fonts.googleapis' in href: continue
        rr = get(urljoin(base, href), 10)
        if rr is not None and rr.ok: css += rr.text[:500000]
    gf = re.findall(r'fonts\.googleapis\.com/css2?\?family=([^"\'>]+)', h)
    o["google_fonts"] = list(dict.fromkeys([g.split(':')[0].split('%')[0].replace('+', ' ').strip() for x in gf for g in re.split(r'\||&family=', HT.unescape(x).split('&display')[0])]))[:4]
    ff = collections.Counter(f.strip() for f in re.findall(r'font-family\s*:\s*["\']?([A-Za-z0-9 _-]+)', css))
    o["fonts"] = [f for f, _ in ff.most_common(12) if f.lower() not in BADF and not f.lower().startswith('var')][:5]
    cols = collections.Counter()
    for hx in re.findall(r'#([0-9a-fA-F]{6})\b', css):
        a, b, cc = int(hx[:2], 16), int(hx[2:4], 16), int(hx[4:], 16)
        if not GRAY(a, b, cc): cols['#' + hx.upper()] += 1
    o["farben"] = [k for k, _ in cols.most_common(6)]
    m = re.search(r'(?i)<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)', h) or re.search(r'(?i)content=["\']([^"\']+)["\'][^>]+property=["\']og:image', h)
    o["og"] = urljoin(base, m.group(1)) if m else None
    imgs, logo = imgs_from(h, base); o["logo"] = logo
    sub = []; pdfs = []
    for href, lab in re.findall(r'(?is)<a[^>]+href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>', h):
        u = urljoin(base, HT.unescape(href)); lt = text_of(lab).lower() + ' ' + href.lower()
        ispdf = u.lower().split('?')[0].endswith('.pdf')
        if urlparse(u).netloc != urlparse(base).netloc and not ispdf: continue
        if re.search(r'karte|speise|menu|menü|essen|getränk|mittag|food|gericht', lt): (pdfs if ispdf else sub).append(u)
        elif re.search(r'galerie|gallery|über uns|about|geschichte|ueber', lt): sub.append(u)
    sub = list(dict.fromkeys(sub))[:4]
    texts = [text_of(h)[:6000]]; mt = ""
    for u in sub:
        rr = get(u, 12)
        if rr is None or not rr.ok: continue
        if 'pdf' in rr.headers.get('content-type', ''): pdfs.append(u); continue
        t = text_of(rr.text)
        if re.search(r'karte|speise|menu|food|essen|gericht', u.lower()): mt += t[:9000] + "\n"
        else: texts.append(t[:3000])
        imgs += imgs_from(rr.text, u)[0][:20]
        pdfs += [urljoin(u, p) for p in re.findall(r'href=["\']([^"\']+\.pdf)', rr.text, re.I)][:2]
    for p in list(dict.fromkeys(pdfs))[:2]:
        rr = get(p, 20)
        if rr is not None and rr.ok and rr.content[:4] == b'%PDF':
            try:
                from pypdf import PdfReader
                mt += " ".join((pg.extract_text() or "") for pg in PdfReader(io.BytesIO(rr.content)).pages[:6])[:9000] + "\n"; o.setdefault("karte_pdf", p)
            except Exception: pass
    o["menu_text"] = re.sub(r'\s+', ' ', mt)[:12000]; o["text"] = " ".join(texts)[:9000]
    o["imgs"] = list(dict.fromkeys(([o["og"]] if o["og"] else []) + imgs))[:30]
    full = " ".join(texts)
    o["anrede"] = dict(Sie=len(re.findall(r'\b(Sie|Ihnen|Ihre[mnrs]?)\b', full)), du=len(re.findall(r'\b(du|dich|dir|dein\w*|euch|euer|eure\w*)\b', full, re.I)))
    return o


def okimg(u):
    try:
        r = requests.get(u, headers=UA, timeout=10, stream=True); n = int(r.headers.get('content-length') or 0); ct = r.headers.get('content-type', ''); r.close()
        return (r.ok and 'image' in ct and (n == 0 or n > 30000)), n
    except Exception: return False, 0


def run_research(c):
    try: o = research(c)
    except Exception as e: return dict(id=c[0], name=c[1], fehler=str(e)[:100])
    good = []
    for u in o.get("imgs", [])[:24]:
        if okimg(u)[0]: good.append(u)
        if len(good) >= 10: break
    o["imgs_ok"] = good
    return o


NISCHEN = "allgemein, asiatisch-japanisch, baeckerei-konditorei, bar-kneipe-cocktail, cafe-fruehstueck-brunch, fast-food-burger, fine-dining-gehoben, gutbuergerlich-deutsch, mediterran-griechisch, pizzeria-italienisch, steakhaus-grill-bbq, streetfood-imbiss, tuerkisch-orientalisch, vegetarisch-vegan"
PROMPT = requests.get(RAW + "prompt.txt").text


def gen(r, invoke_llm):
    p = PROMPT.replace("NISCHEN", NISCHEN)
    for k, v in dict(name=r["name"], ort=r["ort"], adresse=r.get("adresse") or "", typ=r.get("typ"), kueche=r.get("kueche"), title=r.get("title"), desc=r.get("desc"), fonts=r.get("fonts"), gf=r.get("google_fonts"), farben=r.get("farben"), anrede=r.get("anrede"), text=r.get("text", "")[:7000], menu=r.get("menu_text", "")[:10000]).items():
        p = p.replace("{" + k + "}", str(v))
    for _ in range(2):
        out, err = invoke_llm(p)
        if err: continue
        m = re.search(r'\{.*\}', out, re.S)
        try: return r["id"], json.loads(m.group(0))
        except Exception: pass
    return r["id"], None


NK = {"asiatisch-japanisch": "asia", "cafe-fruehstueck-brunch": "cafe", "fine-dining-gehoben": "fine", "gutbuergerlich-deutsch": "deutsch", "pizzeria-italienisch": "pizza", "tuerkisch-orientalisch": "orient", "mediterran-griechisch": "allg", "bar-kneipe-cocktail": "allg", "allgemein": "allg", "fast-food-burger": "allg", "streetfood-imbiss": "orient", "steakhaus-grill-bbq": "deutsch", "baeckerei-konditorei": "cafe", "vegetarisch-vegan": "allg"}


def slug(s):
    s = unicodedata.normalize("NFKD", s.lower().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss"))
    return re.sub(r"[^a-z0-9]+", "-", s.encode("ascii", "ignore").decode()).strip("-")


def fetchimg(u, maxw=1400):
    r = requests.get(u, headers=UA, timeout=20)
    if len(r.content) > 12_000_000: return None
    im = Image.open(io.BytesIO(r.content)); im.draft("RGB", (maxw, maxw))
    if im.width < 500 or im.height < 350: return None
    im = im.convert("RGB")
    if im.width > maxw: im = im.resize((maxw, int(im.height * maxw / im.width)))
    o = io.BytesIO(); im.save(o, "JPEG", quality=82); return o.getvalue()


def prep(b, T, bm, z, stand, out=W + "/sites"):
    folder = slug(b["name"]) + "-" + "".join(secrets.choice("abcdefghjkmnpqrstuvwxyz23456789") for _ in range(6))
    d = f"{out}/{folder}"; os.makedirs(d + "/img2", exist_ok=True); real = []; seen = set()
    for u in b["imgs"]:
        try:
            x = fetchimg(u)
            if x and len(x) not in seen:
                seen.add(len(x)); p = f"img2/b{len(real)}.jpg"; open(f"{d}/{p}", "wb").write(x); real.append(p)
        except Exception: pass
        if len(real) >= 6: break
    logo = None
    if b.get("logo"):
        try:
            r = requests.get(b["logo"], headers=UA, timeout=15)
            if r.ok and ('svg' in r.headers.get('content-type', '') or r.content.lstrip()[:5] in (b'<?xml', b'<svg ')):
                open(d + "/img2/logo.svg", "wb").write(r.content); logo = "img2/logo.svg"
            elif r.ok:
                im = Image.open(io.BytesIO(r.content)); im.thumbnail((500, 500)); im.save(d + "/img2/logo.png", "PNG"); logo = "img2/logo.png"
        except Exception: pass
    html = bm.build(T, b, z, real, logo, NK.get(b["gen"].get("nische"), "allg"), stand)
    html = html.replace("url(img2/logo.png)", f"url({logo or 'img2/logo.svg'})")
    for k, v in (b.get("_files") or {}).items(): open(f"{d}/{k}", "w").write(v)
    open(d + "/index.html", "w").write(html)
    return b["id"], folder, bm.leftovers(html), len(real), logo


def files_of(folder, out=W + "/sites"):
    import base64
    res = []
    for root, _, fs in os.walk(f"{out}/{folder}"):
        for fn in fs:
            p = os.path.join(root, fn); rel = folder + "/" + os.path.relpath(p, f"{out}/{folder}")
            if fn.endswith((".html", ".svg")): res.append({"path": rel, "content": open(p, encoding="utf8", errors="replace").read(), "encoding": "utf-8"})
            else: res.append({"path": rel, "content": base64.b64encode(open(p, "rb").read()).decode(), "encoding": "base64"})
    return res


def fsize(fo, out=W + "/sites"):
    return sum(os.path.getsize(os.path.join(a, f)) for a, _, fs in os.walk(f"{out}/{fo}") for f in fs)
