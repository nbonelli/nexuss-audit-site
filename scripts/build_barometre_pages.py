#!/usr/bin/env python3
"""Génère les 13 pages du Baromètre Accessibilité E-commerce FR 2026 à partir de scripts/barometre_stats.json.

Tous les chiffres affichés viennent de ce JSON, lui-même produit par compute_barometre_stats.py.
Usage : python3 scripts/build_barometre_pages.py
"""
import html
import json
import os
import re
from html.parser import HTMLParser

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
S = json.load(open(os.path.join(HERE, "barometre_stats.json"), encoding="utf-8"))

BASE = "https://nexussaudit.fr/"
MAIN = "barometre-accessibilite-ecommerce-2026.html"
E = S["ensemble_exploitable"]
ALL = S["ensemble_fiches"]
N = S["n_exploitables"]
NF = S["n_fiches"]
NX = S["n_ecartes"]
NXV = S["n_ecartes_page_verification"]
NXJ = S["n_ecartes_javascript_desactive"]
NXU = NX - NXV - NXJ
DATES = "le 26 décembre 2026"
SECTORS = S["secteurs"]
NS = len(SECTORS)


def f(x):
    """Nombre au format français : 48.9 -> 48,9 ; 48.0 -> 48."""
    if isinstance(x, float) and x.is_integer():
        x = int(x)
    return str(x).replace(".", ",")


def e(t):
    return html.escape(str(t), quote=True)


def pct(a, b):
    from decimal import Decimal, ROUND_HALF_UP
    return f(float(Decimal(100 * a / b).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)))


def defect(lst, cid):
    return next(d for d in lst if d["id"] == cid)


# ---------- SVG ----------
NAVY = "#0F172A"
SLATE = "#475569"
GRID = "#CBD5E1"
AMBER = "#B45309"
AMBER_INK = "#92400E"


NBSP = "\u00a0"


def _font(size, weight):
    """Mesure la largeur du texte avec la police du site (Pillow), pour couper les libellés sans débordement."""
    try:
        from PIL import ImageFont
    except ImportError:
        return None
    path = os.path.join(SITE, "assets", "fonts", "ibm-plex-sans.ttf")
    if not os.path.exists(path):
        return None
    font = ImageFont.truetype(path, size)
    try:
        font.set_variation_by_name("SemiBold" if str(weight) == "600" else "Regular")
    except Exception:
        pass
    return font


def text_width(text, size, weight="400"):
    font = text_width.cache.get((size, str(weight)))
    if (size, str(weight)) not in text_width.cache:
        font = _font(size, weight)
        text_width.cache[(size, str(weight))] = font
    if font is None:
        # Estimation prudente si Pillow est absent (jamais plus étroit que la réalité).
        return len(text) * size * (0.62 if str(weight) == "600" else 0.58)
    return font.getlength(text.replace(NBSP, " "))


text_width.cache = {}


def wrap_label(text, max_w, size, weight="600"):
    """Coupe un libellé en lignes qui tiennent dans max_w. Le bloc « (n = XX) » reste insécable."""
    text = re.sub(r"\(n = (\d+)\)", lambda m: "(n" + NBSP + "=" + NBSP + m.group(1) + ")", text)
    lines, cur = [], ""
    for word in text.split(" "):
        cand = (cur + " " + word).strip()
        if cur and text_width(cand, size, weight) > max_w:
            lines.append(cur)
            cur = word
        else:
            cur = cand
    if cur:
        lines.append(cur)
    return lines


def f1(x):
    """Toujours une décimale : 1.0 -> 1,0."""
    return f"{x:.1f}".replace(".", ",")


def delta_label(v, mean):
    from decimal import Decimal, ROUND_HALF_UP
    d = float((Decimal(str(v)) - Decimal(str(mean))).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))
    if d > 0:
        return "(+" + f1(d) + ")"
    if d < 0:
        return "(−" + f1(abs(d)) + ")"
    return "(=)"


def _sectors_svg(variant):
    """variant = "wide" (ordinateur, libellés sur une ligne) ou "narrow" (mobile, libellés sur deux lignes au plus)."""
    rows = sorted(SECTORS, key=lambda s: -s["stats"]["accessibilite"]["moyenne"])
    mean = E["accessibilite"]["moyenne"]
    suffix = "" if variant == "wide" else "-m"
    if variant == "wide":
        W, fs, rh, bar_h = 560, 13, 27, 13
        label_w = max(text_width(f"{s['label']} (n = {s['n']})", fs, "600") for s in rows)
        P0 = label_w + 16
        P1 = W - 92
    else:
        W, fs, rh, bar_h = 340, 11, 34, 12
        P0 = 146
        P1 = W - 66
    A0, A1 = 60, 70
    top = 26
    plot_top = top
    plot_bottom = top + rh * len(rows)
    H = plot_bottom + 6

    def X(v):
        v = min(max(v, A0), A1)
        return P0 + (P1 - P0) * (v - A0) / (A1 - A0)

    cls = "baro-chart baro-chart-wide" if variant == "wide" else "baro-chart baro-chart-narrow"
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-labelledby="g1-t{suffix} g1-d{suffix}" class="{cls}" font-family="IBM Plex Sans, Arial, sans-serif">']
    desc = " ; ".join(f"{s['label']} {f(s['stats']['accessibilite']['moyenne'])} sur 100 (n = {s['n']})" for s in rows)
    out.append(f'<title id="g1-t{suffix}">Score moyen d’accessibilité par secteur</title>')
    out.append(f'<desc id="g1-d{suffix}">Échelle zoomée de {A0} à {A1} sur 100. Moyenne des {N} boutiques exploitables : {f(mean)} sur 100. {e(desc)}.</desc>')
    # graduation zoomée, au-dessus de la zone de tracé
    for tick in range(A0, A1 + 1, 2):
        x = X(tick)
        anchor = "start" if tick == A0 else "end" if tick == A1 else "middle"
        out.append(f'<text class="x-tick" x="{x:.1f}" y="15" font-size="{fs - 1}" fill="{SLATE}" text-anchor="{anchor}">{tick}</text>')
        out.append(f'<line x1="{x:.1f}" y1="{plot_top}" x2="{x:.1f}" y2="{plot_bottom}" stroke="#E2E8F0" stroke-width="1"/>')
    out.append(f'<text x="{W}" y="15" font-size="{fs - 1}" fill="{SLATE}" text-anchor="end">Score (écart)</text>')
    for i, s in enumerate(rows):
        y = top + i * rh
        cy = y + rh / 2
        v = s["stats"]["accessibilite"]["moyenne"]
        label = f"{s['label']} (n = {s['n']})"
        lines = [label] if variant == "wide" else wrap_label(label, P0 - 10, fs, "600")
        lh = fs + 5  # interligne suffisant pour que les boîtes des deux lignes ne se touchent pas
        first = cy + fs * 0.35 - (len(lines) - 1) * lh / 2
        for k, line in enumerate(lines):
            out.append(f'<text class="sector-label" x="0" y="{first + k * lh:.1f}" font-size="{fs}" font-weight="600" fill="{NAVY}">{e(line).replace(NBSP, "&#160;")}</text>')
        bh = bar_h
        out.append(f'<rect x="{P0:.1f}" y="{cy - bh / 2:.1f}" width="{P1 - P0:.1f}" height="{bh}" fill="#F1F5F9"/>')
        out.append(f'<rect class="sector-bar" x="{P0:.1f}" y="{cy - bh / 2:.1f}" width="{max(X(v) - P0, 0):.1f}" height="{bh}" fill="{NAVY}"/>')
        # score exact (élément texte séparé, contrôlé par validate_barometre.py) puis écart à la moyenne
        out.append(f'<text class="sector-score" x="{P1 + 10:.1f}" y="{cy + fs * 0.35:.1f}" font-size="{fs}" font-weight="600" fill="{NAVY}">{f(v)}</text>')
        dx = P1 + 10 + text_width(f(v), fs, "600") + 4
        out.append(f'<text class="sector-delta" x="{dx:.1f}" y="{cy + fs * 0.35:.1f}" font-size="{fs - 1}" fill="{SLATE}">{delta_label(v, mean)}</text>')
    # ligne moyenne : uniquement dans la zone de tracé, jamais sur un texte
    xm = X(mean)
    out.append(f'<line class="avg-line" x1="{xm:.1f}" y1="{plot_top}" x2="{xm:.1f}" y2="{plot_bottom}" stroke="{AMBER}" stroke-width="2" stroke-dasharray="5 4"/>')
    out.append("</svg>")
    return "\n".join(out)


def svg_sectors():
    return _sectors_svg("wide") + "\n" + _sectors_svg("narrow")


def nice_ticks(mx, max_ticks=8):
    """Graduations « rondes » (1, 2, 2,5 ou 5 × 10^k, entières) avec au plus max_ticks libellés."""
    import math
    mx = max(mx, 1)
    for step in [m * 10 ** k for k in range(0, 7) for m in (1, 2, 5)]:
        top = math.ceil(mx / step) * step
        if top / step + 1 <= max_ticks - 1:
            n = int(round(top / step))
            return [int(round(i * step)) for i in range(n + 1)], top
    return [0, mx], mx


def svg_bands(tr, n, title_id, title):
    W, H = 340, 250
    B = 200
    top = 26
    labels = [("0-29", "0 à 29"), ("30-49", "30 à 49"), ("50-69", "50 à 69"), ("70-100", "70 à 100")]
    mx = max(tr.values())
    ticks, scale_max = nice_ticks(mx)
    L = 12 + max(text_width(str(t), 11) for t in ticks) + 6
    plot_h = B - top
    slot = (W - L - 10) / 4
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-labelledby="{title_id}-t {title_id}-d" class="baro-chart" font-family="IBM Plex Sans, Arial, sans-serif">']
    out.append(f'<title id="{title_id}-t">{e(title)}</title>')
    out.append(f'<desc id="{title_id}-d">' + e(" ; ".join(f"{lab} : {tr[k]} boutiques" for k, lab in labels)) + f" ; total {n}.</desc>")
    for t in ticks:
        y = B - plot_h * t / scale_max
        out.append(f'<line x1="{L:.1f}" y1="{y:.1f}" x2="{W - 6}" y2="{y:.1f}" stroke="{GRID}" stroke-width="1"/>')
        out.append(f'<text class="y-tick" x="{L - 5:.1f}" y="{y + 4:.1f}" font-size="11" fill="{SLATE}" text-anchor="end">{t}</text>')
    for i, (k, lab) in enumerate(labels):
        v = tr[k]
        x = L + slot * i + slot * 0.18
        w = slot * 0.64
        h = plot_h * v / scale_max
        y = B - h
        out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{NAVY}"/>')
        out.append(f'<text x="{x + w / 2:.1f}" y="{y - 6:.1f}" font-size="15" font-weight="600" fill="{NAVY}" text-anchor="middle">{v}</text>')
        out.append(f'<text x="{x + w / 2:.1f}" y="{B + 20}" font-size="13" fill="{NAVY}" text-anchor="middle">{lab}</text>')
    out.append(f'<text x="{(L + W) / 2:.1f}" y="{H - 8}" font-size="12" fill="{SLATE}" text-anchor="middle">Score d’accessibilité sur 100</text>')
    out.append("</svg>")
    return "\n".join(out)


SHORT = {
    "interactive_names": "Boutons ou liens sans intitulé",
    "accessibility_declaration": "Déclaration d’accessibilité absente",
    "wcag_contrast": "Contrastes insuffisants",
    "img_alt": "Images sans alternative textuelle",
    "skip_link": "Lien d’évitement absent",
    "form_labels": "Champs de formulaire sans étiquette",
    "heading_hierarchy": "Sauts dans la hiérarchie des titres",
    "h1_count": "Titre h1 absent ou multiple",
    "landmarks": "Zones repères manquantes",
    "html_lang": "Langue de la page non déclarée",
}


def svg_defects():
    rows = S["defauts"]
    W, L = 340, 8
    top = 8
    rh = 50
    H = top + rh * len(rows) + 4
    bw = W - L - 8
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-labelledby="g3-t g3-d" class="baro-chart" font-family="IBM Plex Sans, Arial, sans-serif">']
    out.append('<title id="g3-t">Défauts d’accessibilité les plus fréquents</title>')
    out.append('<desc id="g3-d">' + e(" ; ".join(f"{SHORT[d['id']]} : {d['sites_en_defaut']} boutiques sur {d['sites_mesures']}" for d in rows)) + ".</desc>")
    for i, d in enumerate(rows):
        y = top + i * rh
        share = d["sites_en_defaut"] / d["sites_mesures"]
        out.append(f'<text x="{L}" y="{y + 14}" font-size="14" font-weight="600" fill="{NAVY}">{e(SHORT[d["id"]])}</text>')
        out.append(f'<rect x="{L}" y="{y + 21}" width="{bw}" height="20" fill="#F1F5F9"/>')
        out.append(f'<rect x="{L}" y="{y + 21}" width="{bw * share:.1f}" height="20" fill="{NAVY}"/>')
        lab = f"{d['sites_en_defaut']}/{d['sites_mesures']}"
        if share > 0.25:
            out.append(f'<text x="{L + bw * share - 6:.1f}" y="{y + 36}" font-size="13" font-weight="600" fill="#FFFFFF" text-anchor="end">{lab}</text>')
        else:
            out.append(f'<text x="{L + bw * share + 6:.1f}" y="{y + 36}" font-size="13" font-weight="600" fill="{NAVY}" text-anchor="start">{lab}</text>')
    out.append("</svg>")
    return "\n".join(out)


# ---------- Gabarit ----------
def head(title, desc, url, ld, og_type="article"):
    return f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta name="robots" content="index, follow">
<meta name="theme-color" content="#0F172A">
<meta property="og:type" content="{og_type}">
<meta property="og:locale" content="fr_FR">
<meta property="og:site_name" content="NEXUSS">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="https://nexussaudit.fr/assets/og-preview.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="NEXUSS, audit et correction de boutiques e-commerce en 3 semaines">
<meta property="og:image:type" content="image/png">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{e(title)}">
<meta name="twitter:description" content="{e(desc)}">
<meta name="twitter:image" content="https://nexussaudit.fr/assets/og-preview.png">
<meta name="twitter:image:alt" content="NEXUSS, audit et correction de boutiques e-commerce en 3 semaines">
<link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
<link rel="describedby" href="llms.txt">
<link rel="preload" href="assets/fonts/ibm-plex-sans.ttf" as="font" type="font/ttf" crossorigin>
<link rel="stylesheet" href="styles.css">
<script type="application/ld+json">
{json.dumps(ld, ensure_ascii=False, indent=2)}
</script>
</head>
<body>
<a class="skip" href="#contenu">Aller au contenu principal</a>
<header class="site-header"><div class="wrap">
  <a class="brand" href="./" aria-label="NEXUSS, retour à l’accueil"><img src="assets/nexuss-logo-dark.svg" alt="NEXUSS, audit et performance web" width="320" height="72"></a>
  <nav class="nav" aria-label="Navigation principale"><a class="nav-keep" href="{MAIN}" aria-current="page">Baromètre</a><a class="nav-keep" href="./guides/">Guides</a><a class="nav-keep" href="./diagnostic-eaa/">Diagnostic en 60&nbsp;s</a><a class="btn btn-primary btn-sm" href="./#contact">Comparatif gratuit</a></nav>
</div></header>
"""


FOOT = """<footer><div class="wrap"><img src="assets/nexuss-logo-light.svg" alt="NEXUSS, audit et performance web" width="320" height="72"><span>NEXUSS, auto-entreprise de Nathan Bonelli</span><nav class="footer-links" aria-label="Informations légales"><a href="./">Accueil</a><a href="barometre-accessibilite-ecommerce-2026.html">Baromètre</a><a href="guides/">Guides</a><a href="diagnostic-eaa/">Diagnostic accessibilité</a><a href="accessibilite.html">Accessibilité</a><a href="mentions-legales.html">Mentions légales</a><a href="cgu.html">CGU &amp; Confidentialité</a><a href="cgv.html">CGV</a></nav></div></footer>
<script>
  document.querySelector(".skip").addEventListener("click", function () {
    window.setTimeout(function () { document.getElementById("contenu").focus({ preventScroll: true }); }, 0);
  });
</script>
</body>
</html>
"""

ORG = [
    {"@type": "WebSite", "@id": "https://nexussaudit.fr/#site", "url": "https://nexussaudit.fr/", "name": "NEXUSS", "inLanguage": "fr-FR", "publisher": {"@id": "https://nexussaudit.fr/#nexuss"}},
    {"@type": "ProfessionalService", "@id": "https://nexussaudit.fr/#nexuss", "name": "NEXUSS", "url": "https://nexussaudit.fr/", "email": "nathan.bonelli@nexussaudit.fr"},
]


def faq_ld(url, faq):
    return {"@type": "FAQPage", "@id": url + "#faq", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}


def faq_html(faq):
    items = "\n".join(f"  <details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in faq)
    return f'<section class="faq" aria-labelledby="t-faq">\n  <h2 id="t-faq">Questions fréquentes</h2>\n{items}\n</section>'


def cta_box(sector=None):
    cible = f" pour votre boutique {sector}" if sector else ""
    return f"""<aside class="cta-box" aria-labelledby="t-cta">
  <h2 id="t-cta">Où se situe votre boutique&nbsp;?</h2>
  <p>Je mesure votre page d’accueil, une fiche produit et votre panier sur mobile, puis je vous envoie un pré-audit PDF de 2 pages{cible}, gratuit et sans engagement. Si vous voulez corriger, l’Offre Client Pilote coûte 2 500 € HT au lieu de 3 900 € HT, pour les 3 premières boutiques par secteur. L’intervention dure 3 semaines, sur une copie de préproduction. Le délai de 3 semaines démarre à réception de l’accès au code (ou au CMS) et de l’acompte de 40 %.</p>
  <div class="cta-row"><a class="btn btn-primary" href="./#contact">Demander mon pré-audit gratuit (2&nbsp;pages)</a><a class="btn btn-ghost" href="diagnostic-eaa/">Faire le diagnostic en 60&nbsp;secondes</a></div>
</aside>"""


def sector_table(caption_id, caption):
    rows = []
    for s in sorted(SECTORS, key=lambda s: -s["stats"]["accessibilite"]["moyenne"]):
        a = s["stats"]["accessibilite"]
        rows.append(f'    <tr><th scope="row"><a href="{s["file"]}">{e(s["label"])}</a></th><td class="num" data-label="Fiches">{s["n_fiches"]}</td><td class="num" data-label="Exploitables (n)">{s["n"]}</td><td class="num" data-label="Moyenne">{f(a["moyenne"])}</td><td class="num" data-label="Médiane">{f(a["mediane"])}</td><td class="num" data-label="Min">{a["min"]}</td><td class="num" data-label="Max">{a["max"]}</td></tr>')
    a = E["accessibilite"]
    rows.append(f'    <tr><th scope="row">Ensemble</th><td class="num" data-label="Fiches">{NF}</td><td class="num" data-label="Exploitables (n)">{N}</td><td class="num" data-label="Moyenne">{f(a["moyenne"])}</td><td class="num" data-label="Médiane">{f(a["mediane"])}</td><td class="num" data-label="Min">{a["min"]}</td><td class="num" data-label="Max">{a["max"]}</td></tr>')
    return f"""<div class="table-scroll" role="region" aria-labelledby="{caption_id}" tabindex="0">
<table class="baro-table stack">
  <caption id="{caption_id}">{caption}</caption>
  <thead><tr><th scope="col">Secteur</th><th scope="col">Fiches</th><th scope="col">Exploitables (n)</th><th scope="col">Moyenne</th><th scope="col">Médiane</th><th scope="col">Min</th><th scope="col">Max</th></tr></thead>
  <tbody>
{chr(10).join(rows)}
  </tbody>
</table>
</div>"""


def defects_table(lst, caption_id, caption):
    rows = "\n".join(
        f'    <tr><th scope="row">{e(d["label"])}</th><td class="num">{d["sites_en_defaut"]} / {d["sites_mesures"]}</td><td class="num">{f(d["part_pct"])} %</td></tr>'
        for d in lst)
    return f"""<div class="table-scroll" role="region" aria-labelledby="{caption_id}" tabindex="0">
<table class="baro-table">
  <caption id="{caption_id}">{caption}</caption>
  <thead><tr><th scope="col">Défaut relevé sur la page d’accueil mobile</th><th scope="col">Boutiques concernées</th><th scope="col">Part</th></tr></thead>
  <tbody>
{rows}
  </tbody>
</table>
</div>"""


def bands_table(tr, n, caption_id, caption):
    labels = [("0-29", "0 à 29"), ("30-49", "30 à 49"), ("50-69", "50 à 69"), ("70-100", "70 à 100")]
    rows = "\n".join(f'    <tr><th scope="row">{lab}</th><td class="num">{tr[k]}</td><td class="num">{pct(tr[k], n)} %</td></tr>' for k, lab in labels)
    return f"""<div class="table-scroll" role="region" aria-labelledby="{caption_id}" tabindex="0">
<table class="baro-table">
  <caption id="{caption_id}">{caption}</caption>
  <thead><tr><th scope="col">Tranche de score d’accessibilité</th><th scope="col">Nombre de boutiques</th><th scope="col">Part</th></tr></thead>
  <tbody>
{rows}
  </tbody>
</table>
</div>"""


def sector_links(exclude=None):
    lis = "\n".join(f'  <li><a href="{s["file"]}">{e(s["label"])} (n = {s["n"]})</a></li>' for s in SECTORS if s["id"] != exclude)
    return f'<ul class="baro-sectors">\n{lis}\n</ul>'


# ---------- Page principale ----------
def build_main():
    url = BASE + MAIN
    a = E["accessibilite"]
    g = E["global"]
    d_int = defect(S["defauts"], "interactive_names")
    d_decl = defect(S["defauts"], "accessibility_declaration")
    d_con = defect(S["defauts"], "wcag_contrast")
    d_alt = defect(S["defauts"], "img_alt")
    d_skip = defect(S["defauts"], "skip_link")
    d_form = defect(S["defauts"], "form_labels")
    sous50 = E["accessibilite_sous_50"]
    sous70 = E["accessibilite_sous_70"]
    sous80 = E["accessibilite_sous_80"]
    sous90 = E["accessibilite_sous_90"]
    EC = S["ecart_concurrent_direct"]
    title = "Baromètre accessibilité e-commerce France 2026 | NEXUSS"
    desc = (f"{NF} boutiques e-commerce françaises mesurées en décembre 2026 : score d’accessibilité moyen de "
            f"{f(a['moyenne'])}/100 sur les {N} relevés exploitables, résultats par secteur et défauts les plus fréquents.")
    faq = [
        ("Combien de boutiques ont été analysées ?",
         f"La base compte {NF} boutiques e-commerce françaises, remesurées {DATES} avec le protocole d’audit NEXUSS. {NXU} boutique n’a pas pu être remesurée, parce que son site a interrompu la connexion sécurisée. Parmi les remesures, {NXV} sites ont renvoyé une page de vérification anti-robot, et {NXJ} site une page « JavaScript is disabled ». Les statistiques publiées portent donc sur les {N} relevés exploitables."),
        ("Quel est le score moyen d’accessibilité ?",
         f"Sur les {N} boutiques exploitables, le score d’accessibilité moyen est de {f(a['moyenne'])}/100 et la médiane de {f(a['mediane'])}/100. {sous50} boutiques sur {N} sont sous 50/100."),
        ("Quel défaut revient le plus souvent ?",
         f"Des boutons ou des liens sans intitulé accessible : {d_int['sites_en_defaut']} boutiques sur {d_int['sites_mesures']} en ont au moins un. Juste derrière, {d_decl['sites_en_defaut']} boutiques sur {d_decl['sites_mesures']} n’affichent aucun lien vers une déclaration d’accessibilité."),
        ("Pourquoi aucune marque n’est-elle citée ?",
         "Le baromètre publie uniquement des résultats regroupés par secteur. Nommer une boutique dans une étude publique reviendrait à la désigner, alors que le but est de décrire l’état du marché."),
        ("Ce baromètre remplace-t-il un audit RGAA ?",
         "Non. C’est un pré-audit automatisé de la page d’accueil sur mobile. Il repère les défauts détectables par un programme, mais un audit RGAA complet demande aussi des tests manuels au clavier et au lecteur d’écran, sur plusieurs pages."),
        ("Que risque une boutique qui ne respecte pas ces obligations ?",
         "Pour une personne morale, l’amende peut atteindre 7 500 € par infraction constatée, et 15 000 € en cas de récidive. Les amendes se cumulent par service et par obligation."),
    ]
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "Article", "@id": url + "#page", "url": url, "headline": "Baromètre accessibilité e-commerce France 2026",
         "description": desc, "inLanguage": "fr-FR", "datePublished": "2026-12-24", "dateModified": "2026-12-26",
         "author": {"@type": "Person", "name": "Nathan Bonelli"}, "publisher": {"@id": "https://nexussaudit.fr/#nexuss"},
         "image": "https://nexussaudit.fr/assets/og-preview.png", "isPartOf": {"@id": "https://nexussaudit.fr/#site"},
         "breadcrumb": {"@id": url + "#fil"}, "mainEntityOfPage": url, "about": {"@id": url + "#donnees"}},
        {"@type": "Dataset", "@id": url + "#donnees", "name": "Baromètre Accessibilité E-commerce FR 2026",
         "description": (f"Scores d’accessibilité et score global NEXUSS de {NF} boutiques e-commerce françaises mesurées sur mobile en décembre 2026, "
                         f"regroupés en {NS} secteurs. {NX} fiches sont exclues des moyennes publiées, calculées sur {N} boutiques : {NXU} boutique non remesurée, {NXV} pages de vérification anti-robot et {NXJ} page « JavaScript is disabled ». "
                         "Données agrégées et anonymisées : aucune marque n’est citée."),
         "url": url, "inLanguage": "fr-FR", "creator": {"@id": "https://nexussaudit.fr/#nexuss"},
         "temporalCoverage": "2026-12-26", "spatialCoverage": "FR",
         "variableMeasured": ["Score d’accessibilité (pré-audit automatisé, sur 100)", "Score global NEXUSS (sur 100)", "Défauts d’accessibilité détectés sur la page d’accueil mobile"],
         "measurementTechnique": "Pré-audit automatisé avec navigateur mobile (Playwright), page d’accueil"},
        {"@type": "BreadcrumbList", "@id": url + "#fil", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Accueil", "item": "https://nexussaudit.fr/"},
            {"@type": "ListItem", "position": 2, "name": "Baromètre accessibilité e-commerce 2026", "item": url}]},
        faq_ld(url, faq),
    ] + ORG}

    best = max(SECTORS, key=lambda s: s["stats"]["accessibilite"]["moyenne"])
    worst = min(SECTORS, key=lambda s: s["stats"]["accessibilite"]["moyenne"])

    body = f"""<main id="contenu" class="wrap guide baro" tabindex="-1">
<nav class="breadcrumb" aria-label="Fil d’Ariane"><ol><li><a href="./">Accueil</a></li><li aria-current="page">Baromètre accessibilité e-commerce 2026</li></ol></nav>
<article class="doc">
  <h1>Baromètre accessibilité e-commerce France 2026</h1>
  <p class="chapo">Sur {N} boutiques e-commerce françaises mesurées sur mobile, le score d’accessibilité moyen est de {f(a['moyenne'])}/100, et {sous50} boutiques sur {N} sont sous 50/100. {d_decl['sites_en_defaut']} boutiques sur {N} n’affichent aucun lien vers une déclaration d’accessibilité.</p>
  <p class="maj">Par Nathan Bonelli, ingénieur web senior. Étude publiée le 24 décembre 2026, mesures {DATES}.</p>

<div class="bench-stats baro-kpis">
  <div><div class="v">{f(a['moyenne'])}<small>/100</small></div><div class="l">Score d’accessibilité moyen ({N} boutiques)</div></div>
  <div><div class="v">{f(a['mediane'])}<small>/100</small></div><div class="l">Médiane, de {a['min']} à {a['max']}/100</div></div>
  <div><div class="v">{d_decl['sites_en_defaut']}<small>/{N}</small></div><div class="l">Sans lien vers une déclaration d’accessibilité</div></div>
  <div><div class="v">{d_int['sites_en_defaut']}<small>/{N}</small></div><div class="l">Avec au moins un bouton ou lien sans intitulé</div></div>
</div>

<h2 id="secteurs">Scores moyens par secteur</h2>
<p>Les {N} boutiques exploitables (sur {NF} suivies) sont regroupées en {NS} secteurs. Le secteur le mieux noté en accessibilité est {e(best['label'])} ({f(best['stats']['accessibilite']['moyenne'])}/100, n = {best['n']}), et le moins bien noté est {e(worst['label'])} ({f(worst['stats']['accessibilite']['moyenne'])}/100, n = {worst['n']}). Les écarts entre secteurs restent modestes face à l’écart entre la meilleure et la moins bonne boutique ({a['min']} à {a['max']}/100).</p>
<figure class="baro-figure">
{svg_sectors()}
<figcaption>Échelle zoomée de 60 à 70/100 pour rendre lisibles les écarts entre secteurs ; trait pointillé : moyenne des {N} boutiques à {f(E["accessibilite"]["moyenne"])}/100. Entre parenthèses : écart du secteur à cette moyenne.</figcaption>
</figure>
{sector_table("cap-secteurs", "Score d’accessibilité par secteur (sur 100). « Fiches » : boutiques de la base. « Exploitables » : relevés retenus pour les calculs.")}
<p>Chaque secteur a sa page détaillée, avec ses défauts les plus fréquents et une checklist de conformité :</p>
{sector_links()}

<h2 id="repartition">Répartition des notes d’accessibilité</h2>
<p>{sous50} boutiques sur {N} obtiennent moins de 50/100 en accessibilité. Seulement {E['tranches_accessibilite']['70-100']} boutiques atteignent 70/100 ou plus.</p>
<figure class="baro-figure">
{svg_bands(E['tranches_accessibilite'], N, "g2", "Répartition des boutiques par tranche de score d’accessibilité")}
<figcaption>Nombre de boutiques par tranche de score d’accessibilité ({N} boutiques exploitables).</figcaption>
</figure>
{bands_table(E['tranches_accessibilite'], N, "cap-tranches", f"Répartition des {N} boutiques exploitables par tranche de score d’accessibilité")}
<p>Le score global NEXUSS, qui ajoute la performance mobile et la lisibilité pour Google et les IA, est plus élevé : {f(g['moyenne'])}/100 en moyenne (médiane {f(g['mediane'])}, de {g['min']} à {g['max']}).</p>

<h2 id="seuils">Combien de boutiques restent sous les seuils courants</h2>
<p>{sous70} boutiques sur {N} obtiennent moins de 70/100 en accessibilité, soit {pct(sous70, N)} %. {sous80} boutiques sur {N} restent sous 80/100 ({pct(sous80, N)} %), et {sous90} boutiques sur {N} sous 90/100 ({pct(sous90, N)} %). La meilleure note relevée est de {a['max']}/100.</p>

<h2 id="concurrent">L’écart avec le concurrent direct</h2>
<p>Chaque boutique a été mesurée face à un concurrent direct, sur la même page d’accueil mobile. Sur les {EC['n_duels']} duels où les deux pages ont bien été mesurées ({EC['n_ecartes_concurrent_verification']} duels écartés parce que le concurrent a renvoyé une page de vérification anti-robot), la boutique obtient en moyenne {f(EC['ecart_accessibilite_moyen'])} points de moins que son concurrent en accessibilité (médiane {f(EC['ecart_accessibilite_median'])} points). Les concurrents atteignent {f(EC['accessibilite_moyenne_concurrents'])}/100 en moyenne, contre {f(EC['accessibilite_moyenne_boutiques_memes_duels'])}/100 pour les boutiques de ces mêmes duels. {EC['boutiques_derriere_concurrent']} boutiques sur {EC['n_duels']} sont derrière leur concurrent, {EC['boutiques_devant_concurrent']} sont devant et {EC['egalites']} sont à égalité.</p>

<h2 id="defauts">Les défauts les plus fréquents</h2>
<p>Le défaut le plus répandu touche les boutons et les liens sans intitulé accessible, comme une icône de panier ou de recherche qu’un lecteur d’écran annonce seulement comme « lien ». Viennent ensuite la déclaration d’accessibilité absente et les images sans alternative textuelle.</p>
<figure class="baro-figure">
{svg_defects()}
<figcaption>Nombre de boutiques concernées par chaque défaut, sur les boutiques où le contrôle a pu être mesuré.</figcaption>
</figure>
{defects_table(S['defauts'], "cap-defauts", f"Défauts d’accessibilité relevés sur la page d’accueil mobile des {N} boutiques exploitables")}
<p>Pour les contrastes, {d_con['sites_mesures']} boutiques ont pu être mesurées : le contrôle n’a pas abouti sur {N - d_con['sites_mesures']} boutiques. Un contrôle compte comme défaut dès qu’il n’est pas réussi, y compris quand l’écart est partiel (par exemple quelques images sans alternative sur l’ensemble des images).</p>

<h2 id="methodologie">Méthodologie</h2>
<h3>Les boutiques mesurées</h3>
<p>La base réunit {NF} boutiques e-commerce françaises, issues de marques françaises qui vendent en ligne. Elles ont été remesurées {DATES} avec le protocole d’audit NEXUSS (Google Lighthouse mobile et axe-core). Quand aucun lien vers la déclaration d’accessibilité n’est visible depuis la page d’accueil, le score d’accessibilité est plafonné à 69/100 avant le calcul du score global. Chaque mesure porte sur la page d’accueil, chargée dans un navigateur mobile automatisé (format smartphone).</p>
<h3>Les scores</h3>
<p>Le score d’accessibilité est un pré-audit automatisé sur 100. Il additionne 10 contrôles : langue de la page, titre principal, hiérarchie des titres, alternatives des images, intitulés des boutons et liens, étiquettes des formulaires, lien d’évitement, zones repères, déclaration d’accessibilité et contrastes. Le score global NEXUSS combine ce score avec la performance mobile et la lisibilité pour Google et les IA. Les outils automatiques ne détectent qu’une partie des problèmes d’accessibilité, donc ces scores ne remplacent pas un audit RGAA manuel.</p>
<h3>Les {NX} relevés écartés</h3>
<p>Pour {NXV} boutiques sur {NF}, le site a répondu par une page de vérification anti-robot (code HTTP 429, « Verifying your connection ») au lieu de la page d’accueil. Pour une autre boutique, la page mesurée affichait seulement « JavaScript is disabled ». Dans ces deux cas, le score enregistré décrit cette page intermédiaire et non la boutique. Une boutique supplémentaire n’a pas pu être remesurée, parce que son site a interrompu la connexion sécurisée. Ces {NX} fiches sont comptées dans les {NF} fiches, mais exclues des moyennes, médianes et décomptes de défauts, qui portent sur {N} boutiques. À titre indicatif, sur les {ALL['n']} fiches remesurées, la moyenne d’accessibilité serait de {f(ALL['accessibilite']['moyenne'])}/100 et {S['declaration_absente_fiches']} fiches sur {ALL['n']} n’auraient pas de lien vers une déclaration d’accessibilité.</p>
<h3>Le regroupement en secteurs</h3>
<p>Chaque boutique a un libellé de secteur précis dans la base (par exemple « Haute chocolaterie » ou « Luminaires design »). Ces libellés sont regroupés en {NS} secteurs, et la somme des fiches fait {NF}. Quand un libellé de campagne mélange plusieurs activités, ou range une boutique hors de son activité, la boutique est rattachée à son activité réelle : c’est pourquoi certains libellés apparaissent dans plusieurs secteurs.</p>
<ul>
{chr(10).join(f'  <li><strong>{e(s["label"])}</strong> ({s["n_fiches"]} fiches, n = {s["n"]}) : {e(", ".join(x[0].lower() + x[1:] for x in s["libelles_source"]))}.</li>' for s in SECTORS)}
</ul>
<h3>Anonymat</h3>
<p>Aucune marque n’est citée. Tous les résultats sont agrégés par secteur, et aucun secteur ne compte moins de {min(s['n'] for s in SECTORS)} boutiques exploitables.</p>
<h3>Reproduire les calculs</h3>
<p>Les chiffres de ces pages sont calculés par un script Python à partir de la base des {NF} boutiques, puis injectés dans les pages. Moyenne, médiane, minimum, maximum, tranches et décomptes de défauts viennent tous de ce calcul.</p>

<h2 id="cadre-legal">Le cadre légal en bref</h2>
<p>Depuis le 28 juin 2025, la directive (UE) 2019/882 sur l’accessibilité (European Accessibility Act) s’applique aux sites de commerce électronique qui vendent aux particuliers. En France, l’article L. 412-13 du Code de la consommation pose cette obligation. Les microentreprises de moins de 10 salariés et de moins de 2 M€ de chiffre d’affaires ou de bilan annuel sont exemptées.</p>
<p>Le contrôle relève de la DGCCRF. Selon l’article R. 451-4-I du Code de la consommation, une personne morale risque jusqu’à 7 500 € d’amende par manquement constaté, et 15 000 € en cas de récidive. Le détail figure sur la page <a href="sanctions-accessibilite-dgccrf-ecommerce/">sanctions accessibilité e-commerce et DGCCRF</a>.</p>

{cta_box()}

{faq_html(faq)}

<nav class="related" aria-labelledby="t-rel"><h2 id="t-rel">À lire aussi</h2><ul><li><a href="diagnostic-eaa/">Diagnostic accessibilité EAA en 60 secondes</a></li><li><a href="sanctions-accessibilite-dgccrf-ecommerce/">Sanctions DGCCRF pour l’accessibilité e-commerce</a></li><li><a href="declaration-accessibilite-ecommerce/">Déclaration d’accessibilité e-commerce</a></li><li><a href="accessibilite-shopify-conformite-eaa/">Accessibilité Shopify</a></li><li><a href="accessibilite-prestashop-conformite-eaa/">Accessibilité PrestaShop</a></li><li><a href="accessibilite-woocommerce-conformite-eaa/">Accessibilité WooCommerce</a></li><li><a href="./#livrable">Aperçu du comparatif gratuit de 2 pages</a></li></ul></nav>
</article>
</main>
"""
    return head(title, desc, url, ld) + body + FOOT


# ---------- Pages sectorielles ----------
SECTOR_TEXT = {
    "mode-accessoires": {
        "court": "de mode et d’accessoires",
        "intro": "Ce secteur regroupe le prêt-à-porter, la lingerie, la maille, la lunetterie et les accessoires comme les chaussettes, les gants, les parapluies ou les bérets.",
        "metier": [
            "Les fiches produit de mode affichent beaucoup de visuels : photos portées, vues de détail, variantes de coloris. Quand ces images n’ont pas d’alternative textuelle, une personne aveugle ne sait pas quel coloris ou quel modèle est présenté.",
            "Les sélecteurs de taille et de couleur, les boutons « favoris » et l’icône du panier sont souvent des icônes seules. Sans intitulé accessible, ils restent muets pour un lecteur d’écran.",
            "Les textes gris clair sur fond blanc, fréquents dans les mises en page épurées, passent souvent sous le seuil de contraste, y compris sur le prix ou le bouton d’achat.",
        ],
        "checklist": [
            "Décrire chaque photo produit avec un attribut alt qui nomme le modèle et le coloris, et laisser alt=\"\" sur les images purement décoratives.",
            "Donner un nom accessible aux sélecteurs de taille et de couleur, au bouton « favoris », à la recherche et à l’icône du panier.",
            "Vérifier le contraste du prix, du bouton « Ajouter au panier » et des libellés de variantes (au moins 4,5:1 pour le texte courant).",
            "Indiquer la taille ou la couleur sélectionnée autrement que par la couleur seule, et rendre ce choix utilisable au clavier.",
            "Publier la déclaration d’accessibilité et placer son lien dans le pied de page de toutes les pages.",
        ],
    },
    "chaussures-maroquinerie": {
        "court": "de chaussures, de maroquinerie et de bagagerie",
        "intro": "Ce secteur regroupe les marques de chaussures, de sneakers, de maroquinerie et de sacs ou bagages vendus en ligne.",
        "metier": [
            "Les fiches de chaussures proposent souvent un choix de pointure et de coloris sous forme de boutons ou de vignettes. Sans nom accessible ni état annoncé, une personne qui utilise un lecteur d’écran ne sait pas quelle pointure est sélectionnée.",
            "Les guides de pointure sont souvent présentés en image ou dans une fenêtre qui s’ouvre par-dessus la page, et cette fenêtre doit pouvoir se parcourir et se fermer au clavier.",
            "Les photos de détail (coutures, cuir, doublure) portent une information sur la matière, qui doit être reprise en texte pour être lue.",
        ],
        "checklist": [
            "Donner un nom accessible à chaque bouton de pointure et de coloris, et annoncer l’option sélectionnée.",
            "Rendre le guide de pointure lisible en texte, dans un tableau avec en-têtes, et utilisable au clavier s’il s’ouvre en fenêtre.",
            "Décrire les photos produit avec un attribut alt qui nomme le modèle, le coloris et la matière quand elle est visible.",
            "Vérifier le contraste des prix, des pointures indisponibles et du bouton d’achat.",
            "Publier la déclaration d’accessibilité et placer son lien dans le pied de page de toutes les pages.",
        ],
    },
    "bijoux-horlogerie": {
        "court": "de bijoux et d’horlogerie",
        "intro": "Ce secteur regroupe les maisons de joaillerie, les marques de bijoux et les horlogers qui vendent en ligne.",
        "metier": [
            "Les bijoux et les montres sont présentés en gros plans très détaillés. Si la photo n’a pas d’alternative textuelle, la matière, la pierre ou le cadran ne sont pas décrits.",
            "Les configurateurs (taille de bague, gravure, bracelet) utilisent souvent des champs et des listes sans étiquette visible.",
            "Les mises en page haut de gamme utilisent parfois des textes fins ou dorés sur fond clair, qui passent sous le seuil de contraste.",
        ],
        "checklist": [
            "Décrire chaque photo produit avec un attribut alt qui nomme le bijou ou la montre, la matière et la pierre.",
            "Associer une étiquette visible à chaque champ de personnalisation, de gravure et de choix de taille.",
            "Vérifier le contraste des textes fins, des prix et des boutons, y compris sur les fonds colorés.",
            "Donner un nom accessible aux icônes de panier, de compte et de prise de rendez-vous.",
            "Publier la déclaration d’accessibilité et placer son lien dans le pied de page de toutes les pages.",
        ],
    },
    "beaute-cosmetiques": {
        "court": "de beauté et de cosmétiques",
        "intro": "Ce secteur regroupe les savonneries, les marques de cosmétiques et de soins, les parfumeries et les marques de compléments alimentaires ou de nutrition.",
        "metier": [
            "Les pages beauté misent sur des visuels de textures, de teintes et de packagings. Les nuanciers présentés uniquement par la couleur posent problème aux personnes daltoniennes si le nom de la teinte n’est pas écrit.",
            "Les listes d’ingrédients, les conseils d’utilisation et les précautions sont parfois placés dans des onglets ou des accordéons qui doivent rester utilisables au clavier.",
            "Les inscriptions à la newsletter et les formulaires de diagnostic de peau comportent souvent des champs repérés seulement par un texte indicatif.",
        ],
        "checklist": [
            "Écrire le nom de chaque teinte à côté de la pastille de couleur, et donner un nom accessible à chaque bouton de nuancier.",
            "Rendre les onglets et accordéons (ingrédients, utilisation, précautions) ouvrables au clavier, avec un état annoncé.",
            "Associer une étiquette visible à chaque champ de newsletter, de compte client et de diagnostic.",
            "Ajouter un lien d’évitement « Aller au contenu » en haut de chaque page.",
            "Publier la déclaration d’accessibilité et placer son lien dans le pied de page de toutes les pages.",
        ],
    },
    "maison-deco": {
        "court": "de maison et de décoration",
        "intro": "Ce secteur regroupe le mobilier, la décoration, les luminaires, le linge de maison, la literie, les papiers peints et les bougies.",
        "metier": [
            "Les boutiques de décoration présentent des ambiances en grandes photos et des configurateurs (dimensions, tissus, finitions). Ces options doivent être atteignables au clavier et annoncées avec leur nom.",
            "Les catalogues sont riches en vignettes produits avec des boutons d’ajout rapide au panier, souvent sous forme d’icône sans texte.",
            "Les fiches techniques (dimensions, matières, entretien) sont parfois affichées dans des tableaux ou des onglets dont la structure doit rester lisible par un lecteur d’écran.",
        ],
        "checklist": [
            "Donner un nom accessible à chaque bouton d’ajout rapide au panier, en y incluant le nom du produit.",
            "Rendre les configurateurs (dimensions, tissus, finitions) utilisables au clavier, avec l’option choisie annoncée.",
            "Décrire les photos d’ambiance qui portent une information produit, et marquer les images décoratives avec alt=\"\".",
            "Structurer les fiches techniques avec de vrais titres et des tableaux avec en-têtes.",
            "Publier la déclaration d’accessibilité et placer son lien dans le pied de page de toutes les pages.",
        ],
    },
    "cuisine-arts-de-la-table": {
        "court": "de cuisine et d’arts de la table",
        "intro": "Ce secteur regroupe la coutellerie, la céramique, les ustensiles de cuisine, les appareils culinaires et les arts de la table.",
        "metier": [
            "Les fiches de couteaux et d’ustensiles détaillent souvent les dimensions, les matériaux et l’entretien dans des tableaux ou des listes, qui doivent garder une structure lisible par un lecteur d’écran.",
            "Les services de table et les coffrets se vendent souvent par lot ou par composition, avec des sélecteurs de quantité et d’options qui doivent avoir une étiquette.",
            "Les photos de dressage et de mise en scène sont nombreuses, et les boutons d’ajout rapide au panier sont souvent des icônes seules.",
        ],
        "checklist": [
            "Structurer les caractéristiques techniques avec de vrais titres, et des tableaux avec en-têtes de colonnes et de lignes.",
            "Associer une étiquette aux sélecteurs de quantité, de composition et de coffret.",
            "Donner un nom accessible aux boutons d’ajout rapide, en y incluant le nom du produit.",
            "Décrire les photos produit qui montrent un modèle, une couleur ou une matière.",
            "Publier la déclaration d’accessibilité et placer son lien dans le pied de page de toutes les pages.",
        ],
    },
    "epicerie-boissons": {
        "court": "d’épicerie fine, de café et de douceurs",
        "intro": "Ce secteur regroupe les torréfacteurs, les maisons de thé, les chocolatiers, les confiseurs, les biscuiteries et l’épicerie fine.",
        "metier": [
            "Les coffrets, les assortiments et les abonnements (café, thé) multiplient les listes déroulantes et les champs de quantité, qui doivent avoir une étiquette.",
            "Les visuels d’emballages et de coffrets portent des informations (poids, composition, origine) qui doivent être reprises en texte.",
            "Les fenêtres d’inscription à la newsletter ou d’offre de bienvenue s’ouvrent souvent par-dessus la page et doivent placer le focus à l’intérieur, puis le rendre à la page.",
        ],
        "checklist": [
            "Associer une étiquette aux listes de coffrets, aux choix d’abonnement, aux champs de quantité et au champ de recherche.",
            "Reprendre en texte les informations utiles écrites sur les photos d’emballages et de coffrets.",
            "Vérifier que les fenêtres promotionnelles se parcourent au clavier, se ferment par Échap et rendent le focus à la page.",
            "Ajouter un lien d’évitement « Aller au contenu » et vérifier le contraste des prix et boutons d’achat.",
            "Publier la déclaration d’accessibilité et placer son lien dans le pied de page de toutes les pages.",
        ],
    },
    "vins-spiritueux": {
        "court": "de vins et de spiritueux",
        "intro": "Ce secteur regroupe les domaines viticoles, les maisons de champagne, les brasseries et les distilleries de spiritueux et de liqueurs.",
        "metier": [
            "Les sites de vins et de spiritueux affichent souvent une fenêtre de vérification de l’âge à l’arrivée. Si cette fenêtre ne reçoit pas le focus et ne se ferme pas au clavier, elle bloque tout le parcours.",
            "Les coffrets, les caisses et les ventes par lot multiplient les listes déroulantes et les champs de quantité, qui doivent avoir une étiquette.",
            "Les visuels d’étiquettes portent des informations (millésime, cépage, degré d’alcool) qui doivent être reprises en texte.",
        ],
        "checklist": [
            "Vérifier que la fenêtre de contrôle de l’âge place le focus sur son premier bouton, se parcourt au clavier et rend le focus à la page ensuite.",
            "Associer une étiquette aux listes de coffrets, aux champs de quantité et au champ de recherche.",
            "Reprendre en texte les informations utiles écrites sur les photos d’étiquettes.",
            "Ajouter un lien d’évitement « Aller au contenu » et vérifier le contraste des prix et boutons d’achat.",
            "Publier la déclaration d’accessibilité et placer son lien dans le pied de page de toutes les pages.",
        ],
    },
    "sport-outdoor": {
        "court": "de sport, d’outdoor et de vélo",
        "intro": "Ce secteur regroupe les marques de sport et de plein air, le trail, la compression, le nautisme, la plongée, ainsi que le vélo et la mobilité électrique.",
        "metier": [
            "Les fiches produit techniques comportent souvent des guides de taille, des tableaux de compatibilité et des comparateurs, qui doivent rester lisibles au clavier et au lecteur d’écran.",
            "Les filtres de catalogue (discipline, taille, niveau) sont souvent des panneaux qui s’ouvrent par-dessus la page et doivent gérer le focus.",
            "Les vidéos de démonstration et les carrousels de photos sont fréquents et doivent pouvoir être mis en pause et pilotés au clavier.",
        ],
        "checklist": [
            "Rendre les filtres et les panneaux latéraux utilisables au clavier, avec un focus visible et une fermeture par Échap.",
            "Structurer les guides de taille et tableaux de compatibilité avec des en-têtes de colonnes et de lignes.",
            "Donner un nom accessible aux boutons de carrousel, de lecture vidéo et d’ajout au panier.",
            "Associer une étiquette aux champs de recherche, de compte client et de formulaire de contact.",
            "Publier la déclaration d’accessibilité et placer son lien dans le pied de page de toutes les pages.",
        ],
    },
    "enfant-puericulture": {
        "court": "pour enfants et de puériculture",
        "intro": "Ce secteur regroupe les boutiques de puériculture, de vêtements pour enfants et de jouets.",
        "metier": [
            "Les boutiques de puériculture proposent souvent des listes de naissance et des abonnements, avec des formulaires à plusieurs étapes qui doivent garder des étiquettes et des messages d’erreur clairs.",
            "Les catalogues de jouets et de vêtements pour enfants affichent beaucoup de vignettes, de badges d’âge ou de taille, et des boutons d’ajout rapide au panier.",
            "Les parents achètent souvent sur mobile, parfois d’une seule main, donc les petits textes et les zones cliquables trop petites gênent directement l’achat.",
        ],
        "checklist": [
            "Associer une étiquette à chaque champ des listes de naissance, des abonnements et de la création de compte.",
            "Donner un nom accessible aux boutons d’ajout rapide, aux icônes de panier et de compte.",
            "Décrire les photos produits et écrire en texte les badges d’âge, de taille ou de poids.",
            "Garder des zones cliquables assez grandes et des textes lisibles sur mobile, sans bloquer le zoom.",
            "Publier la déclaration d’accessibilité et placer son lien dans le pied de page de toutes les pages.",
        ],
    },
    "jardin-animalerie": {
        "court": "de jardinage, d’animalerie et d’équitation",
        "intro": "Ce secteur regroupe les jardineries, les grainetiers et les pépinières, les marques d’alimentation et d’accessoires pour animaux, et l’équipement du cavalier.",
        "metier": [
            "Les catalogues de graines, de plantes et d’alimentation animale utilisent beaucoup de filtres (saison, espèce, conditionnement) qui doivent rester utilisables au clavier.",
            "Les produits vendus en plusieurs contenances ou poids ont des sélecteurs d’option qui doivent annoncer le choix retenu.",
            "Les conseils de culture ou d’utilisation sont parfois placés dans des onglets, et les tableaux de dosage doivent garder leurs en-têtes.",
        ],
        "checklist": [
            "Rendre les filtres de catalogue utilisables au clavier, avec un état annoncé quand un filtre est actif.",
            "Donner un nom accessible aux sélecteurs de contenance, de poids et de taille, et annoncer l’option choisie.",
            "Structurer les tableaux de dosage ou de semis avec des en-têtes de colonnes et de lignes.",
            "Associer une étiquette aux champs de recherche, de compte client et de formulaire de contact.",
            "Publier la déclaration d’accessibilité et placer son lien dans le pied de page de toutes les pages.",
        ],
    },
    "loisirs-culture": {
        "court": "de loisirs créatifs, de jeux, de papeterie et d’audio",
        "intro": "Ce secteur regroupe les marques de loisirs créatifs et de fils à tricoter, les jeux de société, la papeterie, ainsi que les fabricants d’enceintes, d’électronique audio et d’instruments.",
        "metier": [
            "Les fiches de laine, de papier ou de jeux proposent souvent des choix de coloris, de format ou d’édition sous forme de vignettes, qui doivent avoir un nom accessible.",
            "Les fiches audio et musicales comportent des caractéristiques techniques détaillées et des extraits sonores, qui doivent être lisibles et pilotables au clavier.",
            "Les tutoriels et les vidéos de démonstration doivent pouvoir être mis en pause, et leurs commandes doivent avoir un intitulé.",
        ],
        "checklist": [
            "Donner un nom accessible à chaque vignette de coloris, de format ou d’édition, et annoncer l’option sélectionnée.",
            "Structurer les caractéristiques techniques avec de vrais titres et des tableaux avec en-têtes.",
            "Donner un nom accessible aux commandes de lecture audio et vidéo, et permettre la mise en pause.",
            "Vérifier le contraste des prix, des mentions de stock et des boutons d’achat.",
            "Publier la déclaration d’accessibilité et placer son lien dans le pied de page de toutes les pages.",
        ],
    },
}


def build_sector(s):
    t = SECTOR_TEXT[s["id"]]
    url = BASE + s["file"]
    a = s["stats"]["accessibilite"]
    g = s["stats"]["global"]
    n = s["n"]
    top = s["defauts"][:3]
    title = f"Accessibilité e-commerce {s['label']} : baromètre 2026 | NEXUSS"
    desc = (f"Secteur {s['label']} : {n} boutiques exploitables sur {s['n_fiches']}, score d’accessibilité moyen "
            f"{f(a['moyenne'])}/100 (médiane {f(a['mediane'])}). Défauts fréquents et checklist de conformité.")
    faq = [
        (f"Quel est le score moyen d’accessibilité dans le secteur {s['label']} ?",
         f"Sur les {n} boutiques exploitables du secteur, le score d’accessibilité moyen est de {f(a['moyenne'])}/100 et la médiane de {f(a['mediane'])}/100, de {a['min']} à {a['max']}/100."),
        (f"Quel défaut revient le plus dans le secteur {s['label']} ?",
         f"{top[0]['label']} : {top[0]['sites_en_defaut']} boutiques sur {top[0]['sites_mesures']}."),
        ("Pourquoi aucune marque n’est-elle citée ?",
         "Les résultats sont regroupés par secteur pour décrire l’état du marché, sans désigner une boutique en particulier."),
    ]
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "Article", "@id": url + "#page", "url": url,
         "headline": f"Accessibilité e-commerce, secteur {s['label']} : baromètre 2026",
         "description": desc, "inLanguage": "fr-FR", "datePublished": "2026-12-24", "dateModified": "2026-12-26",
         "author": {"@type": "Person", "name": "Nathan Bonelli"}, "publisher": {"@id": "https://nexussaudit.fr/#nexuss"},
         "image": "https://nexussaudit.fr/assets/og-preview.png", "isPartOf": {"@id": BASE + MAIN + "#donnees"},
         "breadcrumb": {"@id": url + "#fil"}, "mainEntityOfPage": url},
        {"@type": "BreadcrumbList", "@id": url + "#fil", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Accueil", "item": "https://nexussaudit.fr/"},
            {"@type": "ListItem", "position": 2, "name": "Baromètre accessibilité e-commerce 2026", "item": BASE + MAIN},
            {"@type": "ListItem", "position": 3, "name": s["label"], "item": url}]},
        faq_ld(url, faq),
    ] + ORG}

    excl = ""
    if s["n_ecartes"]:
        plur = "s" if s["n_ecartes"] > 1 else ""
        excl = (f" Sur les {s['n_fiches']} fiches du secteur, {s['n_ecartes']} relevé{plur} ne portai{"ent" if s['n_ecartes'] > 1 else "t"} pas sur la boutique elle-même "
                f"(voir la méthodologie du baromètre complet), donc {"ils sont exclus" if s['n_ecartes'] > 1 else "il est exclu"} des calculs.")
    tr = s["stats"]["tranches_accessibilite"]
    sous50 = s["stats"]["accessibilite_sous_50"]
    body = f"""<main id="contenu" class="wrap guide baro" tabindex="-1">
<nav class="breadcrumb" aria-label="Fil d’Ariane"><ol><li><a href="./">Accueil</a></li><li><a href="{MAIN}">Baromètre 2026</a></li><li aria-current="page">{e(s['label'])}</li></ol></nav>
<article class="doc">
  <h1>Accessibilité e-commerce : secteur {e(s['label'])}</h1>
  <p class="chapo">Dans le secteur {e(s['label'])}, les {n} boutiques exploitables obtiennent un score d’accessibilité moyen de {f(a['moyenne'])}/100 (médiane {f(a['mediane'])}/100), et {sous50} d’entre elles sont sous 50/100.</p>
  <p class="maj">Par Nathan Bonelli, ingénieur web senior. Publié le 24 décembre 2026, mesures de décembre 2026. <a href="{MAIN}">Retour au baromètre complet</a>.</p>

<div class="bench-stats baro-kpis">
  <div><div class="v">{n}<small> / {s['n_fiches']}</small></div><div class="l">Boutiques exploitables (n) sur les fiches du secteur</div></div>
  <div><div class="v">{f(a['moyenne'])}<small>/100</small></div><div class="l">Score d’accessibilité moyen (médiane {f(a['mediane'])})</div></div>
  <div><div class="v">{a['min']}<small> à {a['max']}</small></div><div class="l">Score d’accessibilité le plus bas et le plus haut</div></div>
  <div><div class="v">{f(g['moyenne'])}<small>/100</small></div><div class="l">Score global NEXUSS moyen (médiane {f(g['mediane'])})</div></div>
</div>

<h2>Le secteur en bref</h2>
<p>{t['intro']}{excl}</p>
{bands_table(tr, n, "cap-tr", f"Répartition des {n} boutiques exploitables du secteur {s['label']} par tranche de score d’accessibilité")}
<figure class="baro-figure">
{svg_bands(tr, n, "gs", f"Répartition des scores d’accessibilité du secteur {s['label']}")}
<figcaption>Nombre de boutiques du secteur par tranche de score d’accessibilité (n = {n}).</figcaption>
</figure>
<p>Pour comparer, la moyenne d’accessibilité des {N} boutiques exploitables du baromètre est de {f(E['accessibilite']['moyenne'])}/100.{' Avec seulement ' + str(n) + ' boutiques, la moyenne de ce secteur reste indicative : une seule boutique peut la faire bouger de plusieurs points.' if n < 12 else ''}</p>

<h2>Les défauts relevés dans ce secteur</h2>
{defects_table(s['defauts'], "cap-def", f"Défauts d’accessibilité sur la page d’accueil mobile, secteur {s['label']} (n = {n})")}

<h2>Ce qui revient souvent sur ce type de boutique</h2>
{chr(10).join(f'<p>{p}</p>' for p in t['metier'])}

<h2>Checklist de conformité EAA et DGCCRF</h2>
<ol class="baro-check">
{chr(10).join(f'  <li>{c}</li>' for c in t['checklist'])}
  <li>Refaire une mesure après correction, sur mobile, pour vérifier que chaque point est bien réglé.</li>
</ol>
<p>Rappel : depuis le 28 juin 2025, les boutiques en ligne qui vendent aux particuliers sont soumises aux obligations d’accessibilité (article L. 412-13 du Code de la consommation), sauf microentreprises de moins de 10 salariés et de moins de 2 M€ de chiffre d’affaires ou de bilan. Un manquement peut coûter jusqu’à 7 500 € à une personne morale, et 15 000 € en cas de récidive (article R. 451-4-I du Code de la consommation). Pour savoir si votre boutique est concernée, <a href="diagnostic-eaa/">faites le diagnostic en 60 secondes</a>.</p>

{cta_box(t['court'])}

{faq_html(faq)}

<nav class="related" aria-labelledby="t-rel"><h2 id="t-rel">Les autres secteurs du baromètre</h2>
<p><a href="{MAIN}">Baromètre accessibilité e-commerce France 2026 (vue d’ensemble)</a></p>
{sector_links(exclude=s['id'])}
</nav>
</article>
</main>
"""
    return head(title, desc, url, ld) + body + FOOT


# ---------- URLs propres en dossiers (même format que les pages éditoriales de main) ----------
# Les pages sont d'abord générées comme si elles étaient à la racine, puis déplacées :
#   barometre-accessibilite-ecommerce-2026.html -> barometre/index.html            (/barometre/)
#   barometre-<secteur>.html                   -> barometre/<secteur>/index.html  (/barometre/<secteur>/)
import posixpath

MAIN_DIR = "barometre"


def slug_of(fname):
    return fname[len("barometre-"):-len(".html")]



NBSP_TAGS = {"h1", "h2", "h3", "p", "li", "summary"}
NBSP_SKIP = {"script", "style", "code", "pre", "textarea", "title", "svg"}
NBSP_VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


class _NbspParser(HTMLParser):
    """Insère &nbsp; avant : ? ! ; dans le texte des balises NBSP_TAGS, sans toucher aux attributs ni aux scripts."""

    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.stack = []
        self.out = []

    def _fix(self, data):
        if any(t in NBSP_SKIP for t in self.stack):
            return data
        if not any(t in NBSP_TAGS for t in self.stack):
            return data
        data = re.sub(r"(?: | )([:;?!])", r"&nbsp;\1", data)
        return data

    def handle_starttag(self, tag, attrs):
        self.out.append(self.get_starttag_text())
        if tag not in NBSP_VOID:
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        self.out.append(self.get_starttag_text())

    def handle_endtag(self, tag):
        self.out.append(f"</{tag}>")
        if tag in self.stack:
            while self.stack and self.stack.pop() != tag:
                pass

    def handle_data(self, data):
        self.out.append(self._fix(data))

    def handle_entityref(self, name):
        self.out.append(f"&{name};")

    def handle_charref(self, name):
        self.out.append(f"&#{name};")

    def handle_comment(self, data):
        self.out.append(f"<!--{data}-->")

    def handle_decl(self, decl):
        self.out.append(f"<!{decl}>")

    def handle_pi(self, data):
        self.out.append(f"<?{data}>")


def apply_nbsp(html):
    p = _NbspParser()
    p.feed(html)
    p.close()
    return "".join(p.out)

def target_dir(fname):
    if fname == MAIN:
        return MAIN_DIR
    return MAIN_DIR + "/" + slug_of(fname)


def relocate(fname, content):
    """Réécrit les URL absolues et les chemins relatifs pour une page placée dans target_dir(fname)."""
    here = target_dir(fname)
    depth = here.count("/") + 1
    up = "../" * depth
    names = [MAIN] + [s["file"] for s in SECTORS]

    def abs_url(n):
        return BASE + target_dir(n) + "/"

    for n in names:
        content = content.replace(BASE + n, abs_url(n))

    def rel_to(n):
        dest = target_dir(n)
        if dest == here:
            return "./"
        return posixpath.relpath(dest, here) + "/"

    def fix(m):
        attr, val = m.group(1), m.group(2)
        if re.match(r"^(https?:|mailto:|tel:|data:|#)", val):
            return m.group(0)
        frag = ""
        if "#" in val:
            val, frag = val.split("#", 1)
            frag = "#" + frag
        if val in names:
            new = rel_to(val)
            if frag and new == "./":
                new = ""
            return f'{attr}="{new}{frag}"'
        if val in ("./", ""):
            return f'{attr}="{up if val == "./" else ""}{frag}"'
        if val.startswith("./"):
            return f'{attr}="{up}{val[2:]}{frag}"'
        return f'{attr}="{up}{val}{frag}"'

    return re.sub(r'(href|src)="([^"]*)"', fix, content)


def main():
    pages = {MAIN: build_main()}
    for s in SECTORS:
        pages[s["file"]] = build_sector(s)
    for name, content in pages.items():
        out_dir = os.path.join(SITE, target_dir(name))
        os.makedirs(out_dir, exist_ok=True)
        out = os.path.join(out_dir, "index.html")
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(apply_nbsp(relocate(name, content)))
        print("écrit", os.path.relpath(out, SITE))


if __name__ == "__main__":
    main()
