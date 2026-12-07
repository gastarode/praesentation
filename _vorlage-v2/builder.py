#!/usr/bin/env python3
"""gastaro Pitch V2: baut index.html fuer einen Betrieb aus der V2-Vorlage.
build(T, b, z, real, logo, nk, stand) -> html
T: Vorlage (HTML), b: Bundle-Eintrag (name, ort, website, gen{...}), z: Zahlen (follower, beitraege, instagram)
real: Liste echter Bilder im Ordner (z. B. ["img2/b0.jpg", ...]), logo: Pfad oder None
nk: Medien-Schluessel unter ../_medien/ (asia, cafe, fine, deutsch, pizza, orient, allg)
"""
import json, re, html as H

M = "../_medien/"
VIDS = {"asia": ["v1", "v2", "v3"], "cafe": ["v1", "v2", "v3"], "fine": ["v1", "v2", "v3"]}
ALLV = ["wein", "gedeck", "grill", "essen", "tisch", "raum", "service"]
IMGN = {"asia": 8, "cafe": 8, "fine": 8, "deutsch": 8, "pizza": 8, "orient": 6, "allg": 2}
GEN_IMG = ["bowl", "essen", "grill", "gruppe", "koch", "raum", "teller", "wein"]


def e(s):
    return H.escape(str(s or ""), quote=True)


def videos(nk):
    if nk in VIDS:
        return [(f"{M}{nk}/{v}.mp4", f"{M}{nk}/{v}.jpg") for v in VIDS[nk]] + [(f"{M}allg/{v}.mp4", f"{M}allg/{v}.jpg") for v in ALLV]
    return [(f"{M}allg/{v}.mp4", f"{M}allg/{v}.jpg") for v in ALLV]


def nimgs(nk):
    out = [f"{M}{nk}/b{i}.jpg" for i in range(1, IMGN.get(nk, 0) + 1)] if nk in IMGN and nk != "allg" else []
    return out + [f"{M}allg/{g}.jpg" for g in GEN_IMG]


def build(T, b, z, real, logo, nk, stand):
    g = b["gen"]
    s = T
    name, N = b["name"], e(b["name"])
    ort = b.get("ort") or g.get("stadtteil_oder_ort") or ""
    handle = (re.search(r"instagram\.com/([^/?#]+)", z.get("instagram") or "") or [None, ""])[1]
    fol, bei = z.get("follower"), z.get("beitraege")
    web = re.sub(r"^https?://(www\.)?", "", (b.get("website") or "").rstrip("/"))
    vids, ni = videos(nk), nimgs(nk)
    pics = list(real) + ni  # echte zuerst
    def isreal(p): return p in real
    ex = lambda p: '<span class="ex real">Euer Foto</span>' if isreal(p) else '<span class="ex">Beispiel</span>'

    # Logo
    if not logo:
        ini = "".join(w[0] for w in re.findall(r"[A-Za-zÄÖÜäöü0-9]+", name)[:2]).upper()
        logo = "img2/logo.svg"
        b.setdefault("_files", {})["img2/logo.svg"] = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><circle cx="50" cy="50" r="48" fill="{g.get("farbe_dunkel") or "#17301F"}"/>'
            f'<text x="50" y="63" text-anchor="middle" font-family="Georgia,serif" font-size="36" font-weight="700" fill="{g.get("farbe_akzent") or "#E9EFE1"}">{e(ini)}</text></svg>')
    s = s.replace('src="img2/logo.png"', f'src="{logo}"')

    # Kopf, Schrift, Farben
    font = (g.get("display_font") or "Playfair Display").strip()
    fq = font.replace(" ", "+")
    s = s.replace("family=Bodoni+Moda:ital,wght@0,500;0,600;0,700;1,500&family=Great+Vibes", f"family={fq}:wght@400;500;600;700")
    s = s.replace('--display:"Bodoni Moda",Georgia,serif;--body:"Bodoni Moda",Georgia,serif;--script:"Great Vibes",cursive;',
                  f'--display:"{font}",Georgia,serif;--body:"{font}",Georgia,serif;--script:"{font}",Georgia,serif;')
    s = s.replace("--olive:#B5956A;", f"--olive:{g.get('farbe_akzent') or '#B5956A'};").replace("--rust:#1F4A3F;", f"--rust:{g.get('farbe_dunkel') or '#1F4A3F'};")
    s = re.sub(r"<title>.*?</title>", f"<title>gastaro für {N}</title>", s, count=1)
    s = s.replace("Ein Entwurf für Brühler Hof", f"Ein Entwurf für {N}")

    # Hero
    s = re.sub(r'(<section class="hero g".*?)<p class="gs rv">.*?</p>', lambda m: m.group(1) + f'<p class="gs rv">{e(g.get("hero_sub"))}</p>', s, count=1, flags=re.S)
    s = s.replace('alt="Logo Brühler Hof"><div><b>Für Brühler Hof</b>', f'alt="Logo {N}"><div><b>Für {N}</b>')
    rt = (g.get("reel_titel") or []) + ["Frisch aus der Küche", "Ein Abend bei euch", "Handwerk am Herd"]
    reel = lambda v, t: (f'<div class="reel"><video src="{v[0]}" poster="{v[1]}" muted loop playsinline preload="auto"></video><span class="ex">Beispiel</span>'
        '<svg class="ic" width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><path d="M8 5v14l11-7z"/></svg><span class="hov" aria-hidden="true"><svg width="26" height="26" viewBox="0 0 24 24" fill="currentColor"><path d="M8 5v14l11-7z"/></svg></span>'
        f'<span class="kind">Reel</span><span class="rl">{e(t)}</span></div>')
    s = re.sub(r'<div class="reels rv" aria-label="Beispiel-Reels">.*?</div></div>\n', lambda m: '<div class="reels rv" aria-label="Beispiel-Reels">' + "".join(reel(vids[i], rt[i]) for i in range(3)) + "</div>\n", s, count=1, flags=re.S)

    # Betrieb
    house = pics[0]
    strip = "".join(f'<img src="{p}" alt="">' for p in pics[1:4])
    facts = "".join(f'<div><b>{e(f.get("wert"))}</b><span>{e(f.get("text"))}</span></div>' for f in (g.get("fakten") or [])[:2] if f.get("wert"))
    letter = f'''<section class="sec g letter">
  <div class="wrap">
    <div class="house rv"><img src="{house}" alt="{N}">{'<span class="ex real">Euer Lokal</span>' if isreal(house) else '<span class="ex">Beispiel</span>'}</div>
    <div class="rv">
      <div class="geid"><img src="{logo}" alt="Logo {N}"><div><b>{N}</b><span>{e(g.get("typ_zeile"))}</span></div></div>
      <h2 class="gh m">{e(g.get("betrieb_headline"))}</h2>
      <p class="gs">{e(g.get("betrieb_sub"))}</p>
      <p class="gt">{e(g.get("betrieb_text"))}</p>
      <div class="strip">{strip}</div>
      {('<div class="facts">' + facts + '</div>') if facts else ''}
    </div>
  </div>
</section>'''
    s = re.sub(r'<section class="sec g letter">.*?\n</section>', lambda m: letter, s, count=1, flags=re.S)

    # Warum + Generation + Zahlen
    s = s.replace('<p class="gs">wer euch nicht kennt, schaut zuerst aufs profil.</p>', f'<p class="gs">{e(g.get("warum_sub") or "wer euch nicht kennt, schaut zuerst aufs profil.")}</p>')
    sl = [pics[min(i, len(pics) - 1)] for i in (4, 5, 6, 7)]
    for old, new in zip(["img2/gruppe.jpg", "img2/saal-bild.jpg", "img2/steak-wein.jpg", "img2/gambas.jpg"], sl):
        s = s.replace(f'class="slide on" style="background-image:url({old})"', f'class="slide on" style="background-image:url({new})"', 1)
        s = s.replace(f'class="slide" style="background-image:url({old})"', f'class="slide" style="background-image:url({new})"', 1)
    q = [x.lower() for x in (g.get("suchbegriffe") or [])][:4] or [f"restaurant {ort.lower()}"]
    s = s.replace('<b id="sq">restaurant brühl</b>', f'<b id="sq">{e(q[0])}</b>')
    s = re.sub(r'qs=\[[^\]]*\]', "qs=" + json.dumps(q, ensure_ascii=False), s, count=1)
    sg = "".join(f'<div style="background-image:url({p})"></div>' for p in ni[:6])
    s = re.sub(r'<div class="sgrid">.*?</div></div>', f'<div class="sgrid">{sg}</div>', s, count=1, flags=re.S)
    s = s.replace("<b>Brühler Hof?</b>", f"<b>{N}?</b>")
    tz = lambda v: f"{int(v):,}".replace(",", ".") if str(v or "").isdigit() else str(v or "")
    bento = f'''<div class="bento">
      <div class="bx dark rv"><span class="pill">Euer Profil heute</span><b class="big">{e(tz(bei))}</b><p>Beiträge auf @{e(handle)}. So viel sieht ein Gast, der euch zum ersten Mal sucht.</p></div>
      <div class="bx light wide rv"><div><span class="lbl">Eure Follower</span><b class="mid"><span class="count" data-to="{e(fol or 0)}">{e(tz(fol))}</span> Menschen</b></div></div>
      <div class="bx white rv"><b class="mid">{e(ort)}</b><span class="lbl">dort sucht euer Gast</span></div>
      <div class="bx light rv"><span class="ic"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="4"/><path d="M10 9l5 3-5 3z"/></svg></span><div><b class="sm">Reels zuerst</b><span class="lbl2">bewegte Bilder zeigt Instagram auch Fremden</span></div></div>
    </div>
    <p class="srcline">Stand {e(stand)} aus dem öffentlichen Profil @{e(handle)}.</p>'''
    s = re.sub(r'<div class="bento">.*?<p class="srcline">Ausgezählt.*?</p>', lambda m: bento, s, count=1, flags=re.S)

    # Speisekarte
    ger = [x for x in (g.get("gerichte") or []) if x.get("name") and x.get("preis")]
    kar = [k for k in (g.get("karte") or []) if k.get("items")]
    if len(ger) >= 3:
        items = []
        for i, x in enumerate(ger[:8]):
            p = pics[i % len(pics)] if i < len(real) else ni[i % len(ni)]
            items.append({"tag": "#" + (kar[0]["tab"] if kar else "Karte"), "t1": x["name"], "t2": x.get("info") or "", "desc": x["preis"], "img": p, "cta": "Zur Karte", "real": isreal(p)})
        s = re.sub(r"var items=\[.*?\];", "var items=" + json.dumps(items, ensure_ascii=False) + ";", s, count=1, flags=re.S)
        s = s.replace('src="img2/steak-wein.jpg" alt=""></div>', f'src="{items[0]["img"]}" alt=""></div>', 1)
        s = re.sub(r'(<div class="cf-label"><i></i><span class="menu-h"[^>]*>).*?(</span>)', lambda m: m.group(1) + e(g.get("karte_sub") or "") + m.group(2), s, count=1)
        s = s.replace('<p class="gs">eine karte, die man sehen will. jeden tag.</p>', f'<p class="gs">{e(g.get("karte_sub") or "eine karte, die man sehen will.")}</p>')
        if kar:
            K = [{"t": e(k["tab"]), "tab": "", "s": "Laut Speisekarte auf " + e(web), "d": [[e(i["name"]), "", e(i.get("preis"))] for i in k["items"][:6]]} for k in kar[:4]]
            s = re.sub(r"var K=\[.*?\];", "var K=" + json.dumps(K, ensure_ascii=False) + ";", s, count=1, flags=re.S)
            tabs = "".join(f'<button role="tab" aria-selected="{"true" if i == 0 else "false"}" data-k="{i}">{k["t"]}</button>' for i, k in enumerate(K))
            s = re.sub(r'<div class="ktabs" role="tablist" aria-label="Speisekarten">.*?</div>', f'<div class="ktabs" role="tablist" aria-label="Speisekarten">{tabs}</div>', s, count=1, flags=re.S)
            s = s.replace("Euer Brühler-Hof-Team", "Euer Team von " + e(name))
        else:
            s = re.sub(r'\n    <div class="karte" id="karte">.*?\n    </div>\n', "\n", s, count=1, flags=re.S)
            s = re.sub(r"\n  /\* Speisekarte \*/.*?kshow\(0\);\n", "\n", s, count=1, flags=re.S)
    else:
        s = re.sub(r'<section class="sec g" id="karte-sec">.*?\n</section>\n*', "", s, count=1, flags=re.S)
        s = re.sub(r"\(function\(\)\{\n  var items=\[.*?\n\}\)\(\);\n\n", "", s, count=1, flags=re.S)
        s = re.sub(r"\n  /\* Speisekarte \*/.*?kshow\(0\);\n", "\n", s, count=1, flags=re.S)
        s = s.replace('href="#karte-sec">Eure Karte ansehen', 'href="#shooting">Ein Shooting ansehen')

    # Shooting
    s = re.sub(r'(<section class="sec g" id="shooting">.*?<p class="gs">).*?(</p>)', lambda m: m.group(1) + e(g.get("shooting_sub")) + m.group(2), s, count=1, flags=re.S)
    fig = []
    vv = vids[3:] if len(vids) > 3 else vids
    for i in range(6):
        v = vv[i % len(vv)]
        fig.append(f'<figure><video src="{v[0]}" poster="{v[1]}" autoplay muted loop playsinline preload="metadata"></video><figcaption>Reel · Beispiel</figcaption></figure>')
        p = pics[(i + 1) % len(pics)]
        fig.append(f'<figure class="w"><img src="{p}" alt=""><figcaption>Foto · {"Euer Lokal" if isreal(p) else "Beispiel"}</figcaption></figure>')
    s = re.sub(r'<div class="track" id="track">.*?</div>\n  </div>', '<div class="track" id="track">' + "".join(fig) + "</div>\n  </div>", s, count=1, flags=re.S)
    s = re.sub(r'<p class="srcline center">.*?</p>', f'<p class="srcline center">{"Fotos mit „Euer Lokal“ stammen von " + e(web) + ". " if real else ""}Alle anderen Fotos und alle Videos sind Beispiele.</p>', s, count=1)

    # Ablauf, Abschluss, Quellen
    s = s.replace("Ein Gespräch bei euch in der Uhlstraße, gern am Nachmittag. Wir hören zu, was euch wichtig ist.", e(g.get("kennenlernen_text") or "Ein Gespräch bei euch im Lokal. Wir hören zu, was euch wichtig ist."))
    s = s.replace("was ihr mit dem Brühler Hof vorhabt", f"was ihr mit {N} vorhabt")
    s = re.sub(r"Quellen: Instagram @bruehlerhof, bruehlerhof.com inkl. Speisekarte, abgerufen am [0-9.]+", f"Quellen: Instagram @{e(handle)}, {e(web)}, abgerufen am {e(stand)}", s)
    # Reste des Vorlagen-Kunden: Plan-Text und sonstige Erwaehnungen
    s = s.replace("passend zu Wochenkarte und Saison", "passend zu Karte und Saison").replace("Wir posten Wochenkarte, Fotos", "Wir posten Gerichte, Fotos")
    for a, b2 in [("Brühler Hof", N), ("bruehlerhof", e(handle)), ("Uhlstraße", ""), ("uhlstraße", ""), ("Brühl", e(ort))]:
        s = s.replace(a, b2)
    return s


LEFT = ["Brühler", "bruehler", "Uhlstr", "uhlstr", "Gänse", "Gambas", "Black Angus", "Entenpfuhl"]


def leftovers(s):
    return [w for w in LEFT if w in s]
