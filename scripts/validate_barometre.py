#!/usr/bin/env python3
"""Validation rédactionnelle et cohérence mathématique du Baromètre 2026.

1. Recalcule les statistiques (compute_barometre_stats.py --check).
2. Vérifie que chaque chiffre attendu apparaît dans les pages HTML.
3. Vérifie qu'aucune marque de active_prospects n'est citée (nom, slug, domaine).
4. Vérifie les motifs interdits (tiret cadratin, 50 000, #simulateur, Theodo, BPI, LinkedIn,
   parallélisme négatif, rallonges en -ant, buzzwords).
5. Vérifie les liens internes et ancres de toutes les pages, et la validité de sitemap.xml.
Sortie : code 0 si tout est vert.
"""
import json
import os
import re
import subprocess
import sys
import unicodedata
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from urllib.parse import unquote, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
CAMPAIGNS = os.environ.get("CAMPAIGNS_JSON", "/workspace/nexuss-audit/studio/data/campaigns.json")
S = json.load(open(os.path.join(HERE, "barometre_stats.json"), encoding="utf-8"))
MAIN = "barometre/index.html"  # URL publique : /barometre/


def page_of(fname):
    """Ancien nom de fichier -> chemin de la page en dossier propre."""
    if fname == "barometre-accessibilite-ecommerce-2026.html":
        return MAIN
    return "barometre/" + fname[len("barometre-"):-len(".html")] + "/index.html"


def url_of(page):
    return "https://nexussaudit.fr/" + page[:-len("index.html")]


NEW = [MAIN] + [page_of(s["file"]) for s in S["secteurs"]]
errors = []


def f(x):
    if isinstance(x, float) and x.is_integer():
        x = int(x)
    return str(x).replace(".", ",")


def text_of(path):
    t = open(os.path.join(SITE, path), encoding="utf-8").read()
    return t


def visible(t):
    t = re.sub(r"<script.*?</script>", " ", t, flags=re.S)
    t = re.sub(r"<[^>]+>", " ", t)
    import html
    return html.unescape(t)


# 1. recalcul
r = subprocess.run([sys.executable, os.path.join(HERE, "compute_barometre_stats.py"), "--check"], capture_output=True, text=True)
if r.returncode != 0:
    errors.append("recalcul: " + r.stdout + r.stderr)

# 2. chiffres
def expect(page, snippets):
    t = visible(text_of(page))
    t = re.sub(r"\s*/\s*", "/", re.sub(r"\s+", " ", t).replace(" ", " "))
    for s in snippets:
        if s not in t:
            errors.append(f"{page}: chiffre attendu absent : « {s} »")

E = S["ensemble_exploitable"]
A = E["accessibilite"]
N = S["n_exploitables"]
main_snips = [
    f"{f(A['moyenne'])}/100", f"médiane de {f(A['mediane'])}/100", f"de {A['min']} à {A['max']}/100",
    f"{S['n_fiches']} boutiques", f"{N} boutiques", f"{S['n_ecartes_page_verification']} boutiques sur {S['n_fiches']}", f"{S['n_ecartes']} relevés", "le 26 décembre 2026", f"regroupées en {len(S['secteurs'])} secteurs",
    f"{E['accessibilite_sous_50']} boutiques sur {N}",
    f"{f(E['global']['moyenne'])}/100 en moyenne (médiane {f(E['global']['mediane'])}, de {E['global']['min']} à {E['global']['max']})",
    f"{f(S['ensemble_fiches']['accessibilite']['moyenne'])}/100",
    f"{S['declaration_absente_fiches']} fiches sur {S['ensemble_fiches']['n']}",
]
for s in S["secteurs"]:
    a = s["stats"]["accessibilite"]
    main_snips.append(f"{s['label']} ({s['n_fiches']} fiches, n = {s['n']})")
expect(MAIN, main_snips)

# tableaux : lignes exactes
def rows(page):
    t = text_of(page)
    out = []
    for tr in re.findall(r"<tr>(.*?)</tr>", t, flags=re.S):
        cells = [re.sub(r"\s+", " ", visible(c)).strip() for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, flags=re.S)]
        out.append(cells)
    return out

mr = rows(MAIN)
for s in S["secteurs"]:
    a = s["stats"]["accessibilite"]
    want = [s["label"], str(s["n_fiches"]), str(s["n"]), f(a["moyenne"]), f(a["mediane"]), str(a["min"]), str(a["max"])]
    if want not in mr:
        errors.append(f"{MAIN}: ligne secteur absente ou fausse : {want}")
want = ["Ensemble", str(S["n_fiches"]), str(N), f(A["moyenne"]), f(A["mediane"]), str(A["min"]), str(A["max"])]
if want not in mr:
    errors.append(f"{MAIN}: ligne Ensemble absente ou fausse : {want}")


def check_defects(page, lst):
    rr = rows(page)
    for d in lst:
        want = [d["label"], f"{d['sites_en_defaut']} / {d['sites_mesures']}"]
        if not any(r[:2] == want for r in rr):
            errors.append(f"{page}: ligne défaut absente ou fausse : {want}")


def check_bands(page, tr, n):
    rr = rows(page)
    labels = {"0-29": "0 à 29", "30-49": "30 à 49", "50-69": "50 à 69", "70-100": "70 à 100"}
    for k, lab in labels.items():
        if not any(r[:2] == [lab, str(tr[k])] for r in rr):
            errors.append(f"{page}: tranche {lab} absente ou fausse ({tr[k]})")
    if sum(tr.values()) != n:
        errors.append(f"{page}: somme des tranches != n")

check_defects(MAIN, S["defauts"])
check_bands(MAIN, E["tranches_accessibilite"], N)

for s in S["secteurs"]:
    p = page_of(s["file"])
    a = s["stats"]["accessibilite"]
    g = s["stats"]["global"]
    expect(p, [f"{f(a['moyenne'])}/100 (médiane {f(a['mediane'])}/100)", f"{a['min']} à {a['max']}",
               f"{s['n']} boutiques exploitables",                f"{s['stats']['accessibilite_sous_50']} d’entre elles sont sous 50/100",
               f"{f(E['accessibilite']['moyenne'])}/100"])
    rr = rows(p)
    check_defects(p, s["defauts"])
    check_bands(p, s["stats"]["tranches_accessibilite"], s["n"])
    t = re.sub(r"\s*/\s*", "/", re.sub(r"\s+", " ", visible(text_of(p))).replace(" ", " "))
    if f"{f(g['moyenne'])}/100" not in t or f"médiane {f(g['mediane'])}" not in t:
        errors.append(f"{p}: score global moyen ou médiane absent")
    if f"{s['n_fiches']} fiches" not in t and f"{s['n']}/{s['n_fiches']}" not in t:
        errors.append(f"{p}: nombre de fiches du secteur absent")

# SVG : valeurs des barres présentes
svg_txt = " ".join(re.findall(r"<svg.*?</svg>", text_of(MAIN), flags=re.S))
for s in S["secteurs"]:
    if f">{f(s['stats']['accessibilite']['moyenne'])}<" not in svg_txt:
        errors.append(f"SVG secteurs : valeur {s['label']} absente")
for d in S["defauts"]:
    if f">{d['sites_en_defaut']}/{d['sites_mesures']}<" not in svg_txt:
        errors.append(f"SVG défauts : {d['id']} absent")

# 3. anonymisation : marques, domaines, raisons sociales et décideurs des vagues 1 à 15
DATA_ROOT = os.environ.get("NEXUSS_DATA_ROOT", "/workspace/nexuss-audit")
camp = json.load(open(CAMPAIGNS, encoding="utf-8"))
names = set()
persons = set()

def add_domain(site):
    site = (site or "").lower()
    if "://" in site:
        site = urlparse(site).netloc
    site = site.replace("www.", "").split("/")[0]
    if site:
        names.add(site)
        names.add(site.split(".")[0])

def add_person(n):
    if n and isinstance(n, str):
        persons.add(n.strip())

for p in camp["active_prospects"] + camp.get("excluded_prospects", []):
    for v in (p.get("company"), p.get("competitor"), p.get("legal_name")):
        if v and len(v) >= 4:
            names.add(v)
    add_domain(p.get("site"))
    names.add(p["slug"].replace("-", " "))
    add_person(p.get("decision_maker_name"))
    for dm in (p.get("enrichment") or {}).get("other_decision_makers") or []:
        add_person(dm.get("name") if isinstance(dm, dict) else dm)

for w in (5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15):
    folder = next(d for d in (os.path.join(DATA_ROOT, f"campaign_2026_12_24_wave{w}"), os.path.join(DATA_ROOT, f"campaign_2026_12_25_wave{w}")) if os.path.isdir(d))
    manifest_path = os.path.join(folder, "manifest.json")
    manifest_rows = json.load(open(manifest_path, encoding="utf-8"))["prospects"] if os.path.exists(manifest_path) else []
    for p in manifest_rows:
        for v in (p["prospect"].get("company"), p["competitor"].get("company"), p.get("legal_name")):
            if v and len(v) >= 4:
                names.add(v)
        add_domain(p["prospect"].get("url"))
        add_domain(p["competitor"].get("url"))
        names.add(p["slug"].replace("-", " "))
        for dm in p.get("decideurs") or []:
            add_person(dm.get("name") if isinstance(dm, dict) else dm)
    enr = json.load(open(os.path.join(folder, f"enrichment_wave{w}.json"), encoding="utf-8"))
    items = enr if isinstance(enr, list) else next((v for v in enr.values() if isinstance(v, list)), [])
    for it in items:
        if not isinstance(it, dict):
            continue
        for k in ("decideurs", "decision_makers", "other_decision_makers"):
            for dm in it.get(k) or []:
                add_person(dm.get("name") if isinstance(dm, dict) else dm)
        add_person(it.get("decision_maker_name"))
        for em in it.get("emails") or []:
            if isinstance(em, str) and "@" in em:
                names.add(em.lower())

def norm(x):
    x = unicodedata.normalize("NFKD", x.lower())
    return "".join(c for c in x if not unicodedata.combining(c))

# Mots courants du francais ou libelles de secteur, qui ne designent aucune marque meme s'ils servent de slug.
generic = {"mode", "nature", "paris", "france", "maison", "comptoir", "atelier", "laboratoire", "compagnie", "jardins", "origine",
           "huit", "maille", "sellerie", "focus", "avril"}
brand_hits = []
for page in NEW + ["llms.txt", "index.html", "guides/index.html"]:
    t = norm(visible(text_of(page)) if page.endswith(".html") else text_of(page))
    for n in names:
        nn = norm(n)
        if nn in generic or len(nn) < 4:
            continue
        if re.search(r"(?<![a-z0-9])" + re.escape(nn) + r"(?![a-z0-9])", t):
            brand_hits.append((page, n))
for h in brand_hits:
    errors.append(f"marque citée : {h}")

# décideurs : recherche du nom complet ; emails : toute adresse autre que le contact public NEXUSS
person_hits = []
all_public = NEW + ["llms.txt", "index.html", "guides/index.html"]
for page in all_public:
    raw = text_of(page)
    t = norm(visible(raw) if page.endswith(".html") else raw)
    for em in re.findall(r"[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}", t):
        if em != "nathan.bonelli@nexussaudit.fr":
            person_hits.append((page, em))
    for n in persons:
        nn = norm(n)
        if len(nn) >= 5 and re.search(r"(?<![a-z0-9])" + re.escape(nn) + r"(?![a-z0-9])", t):
            person_hits.append((page, n))
for h in person_hits:
    errors.append(f"donnée personnelle citée : {h}")

# 4. motifs interdits
forbidden = ["\u2014", "50 000", "50000", "#simulateur", "theodo", "bpifrance", "\bbpi\b", "linkedin",
             "montrant que", "permettant de", "garantissant", "offrant", "permettant", "garantit",
             "expérience", "levier", "propulser", "ce n’est pas juste", "ce n'est pas juste", "n’est pas seulement",
             "pas seulement"]
STYLE = ["montrant que", "permettant de", "garantissant", "offrant", "permettant", "garantit",
         "expérience", "levier", "propulser", "ce n’est pas juste", "ce n'est pas juste", "n’est pas seulement",
         "pas seulement"]
ALL_SITE = sorted(os.path.relpath(os.path.join(r_, fn), SITE) for r_, ds, fs in os.walk(SITE) if ".git" not in r_.split(os.sep) for fn in fs if fn.endswith((".html", ".txt", ".xml")))
for page in ALL_SITE:
    t = text_of(page)
    low = t.lower()
    for pat in forbidden:
        if pat in STYLE and page not in NEW + ["llms.txt", "sitemap.xml"]:
            continue
        if re.search(pat, low):
            errors.append(f"{page}: motif interdit « {pat} »")
    if page in NEW and "2 500 € HT" not in t:
        errors.append(f"{page}: mention 2 500 € HT absente")

# 5. liens internes et ancres
class P(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.ids = set()
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.add(a["id"])
        if tag == "a" and a.get("name"):
            self.ids.add(a["name"])
        for k in ("href", "src"):
            if k in a and a[k]:
                self.links.append(a[k])

parsed = {}
def parse(path):
    if path not in parsed:
        p = P()
        p.feed(open(path, encoding="utf-8").read())
        parsed[path] = p
    return parsed[path]

html_pages = []
for root, dirs, files in os.walk(SITE):
    if ".git" in root.split(os.sep) or os.path.basename(root) == "assets":
        continue
    for fn in files:
        if fn.endswith(".html"):
            html_pages.append(os.path.join(root, fn))
checked = 0
broken = []
for hp in html_pages:
    base = os.path.dirname(hp)
    for link in parse(hp).links:
        if re.match(r"^(https?:|mailto:|tel:|data:)", link):
            continue
        u = urlparse(link)
        target = unquote(u.path)
        if target == "":
            tp = hp
        else:
            tp = os.path.normpath(os.path.join(base, target))
            if os.path.isdir(tp):
                tp = os.path.join(tp, "index.html")
        checked += 1
        if not os.path.exists(tp):
            broken.append((os.path.relpath(hp, SITE), link))
            continue
        if u.fragment and tp.endswith(".html"):
            if u.fragment not in parse(tp).ids:
                broken.append((os.path.relpath(hp, SITE), link + " (ancre)"))
for b in broken:
    errors.append(f"lien cassé : {b}")

# sitemap
try:
    tree = ET.parse(os.path.join(SITE, "sitemap.xml"))
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    locs = [e.text for e in tree.getroot().findall("s:url/s:loc", ns)]
    for n in NEW:
        if url_of(n) not in locs:
            errors.append(f"sitemap : {n} absent")
    for loc in locs:
        rel = loc.replace("https://nexussaudit.fr/", "")
        tp = os.path.join(SITE, rel)
        if rel == "" or rel.endswith("/"):
            tp = os.path.join(tp, "index.html")
        if not os.path.exists(tp):
            errors.append(f"sitemap : URL sans fichier {loc}")
    if len(locs) != len(set(locs)):
        errors.append("sitemap : doublons")
except ET.ParseError as ex:
    errors.append(f"sitemap invalide : {ex}")
    locs = []

# JSON-LD valide
for n in NEW:
    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text_of(n), flags=re.S):
        try:
            ld = json.loads(block)
        except json.JSONDecodeError as ex:
            errors.append(f"{n}: JSON-LD invalide {ex}")
            continue
        types = {g["@type"] for g in ld["@graph"]}
        need = {"Article", "BreadcrumbList", "FAQPage"} | ({"Dataset"} if n == MAIN else set())
        if not need <= types:
            errors.append(f"{n}: JSON-LD incomplet {types}")

print(f"pages HTML du site : {len(html_pages)} ; liens internes/ancres vérifiés : {checked} ; cassés : {len(broken)}")
print(f"sitemap : {len(locs)} URL ; marques recherchées : {len(names)} ; citations trouvées : {len(brand_hits)}")
if errors:
    print("ERREURS :")
    for x in errors:
        print(" -", x)
    sys.exit(1)
print("VALIDATION VERTE")
