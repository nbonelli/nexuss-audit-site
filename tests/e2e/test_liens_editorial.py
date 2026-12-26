"""
Liens internes, ancres, pages reliees et garde-fous editoriaux de nexussaudit.fr.

REGLE ABSOLUE DE NATHAN (25 decembre 2026) : a chaque mise a jour du site, on
rejoue les tests E2E. Si un test echoue, interdiction de modifier le test
automatiquement : diagnostiquer d'abord si le probleme vient du code ou du test ;
corriger le code si c'est un bug applicatif ; si c'est le test, expliquer le
probleme a Nathan et attendre sa validation avant de modifier le test.
"""
import re
from urllib.parse import unquote, urljoin, urlparse

import pytest

from conftest import PAGES, PAGE_IDS, ROOT

FORBIDDEN = [
    ("tiret cadratin", re.compile("\u2014")),
    ("Bpifrance", re.compile(r"bpifrance", re.I)),
    ("BPI", re.compile(r"\bBPI\b", re.I)),
    ("50 000 €", re.compile(r"50[\s\u00a0\u202f]*000[\s\u00a0\u202f]*(€|euros?)", re.I)),
    ("6 mois", re.compile(r"\b6[\s\u00a0\u202f]*mois\b", re.I)),
]


def collect_links(page, base_url):
    return page.evaluate("""() => [...document.querySelectorAll('[href], [src]')].map(e => ({
        tag: e.tagName.toLowerCase(),
        attr: e.hasAttribute('href') ? 'href' : 'src',
        value: e.getAttribute(e.hasAttribute('href') ? 'href' : 'src'),
        rel: e.getAttribute('rel') || ''
    }))""")


@pytest.fixture(scope="session")
def crawl(browser, base_url):
    """Charge chaque page une fois et collecte liens, ids et texte visible."""
    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
    page = ctx.new_page()
    data = {}
    for rel, url in PAGES:
        resp = page.goto(base_url + url, wait_until="load")
        assert resp.status == 200, url
        data[url] = {
            "links": collect_links(page, base_url),
            "ids": page.evaluate("[...document.querySelectorAll('[id]')].map(e => e.id).concat([...document.querySelectorAll('a[name]')].map(e => e.getAttribute('name')))"),
            "text": page.evaluate("document.body.innerText"),
            "base": page.url,
        }
    ctx.close()
    return data


def internal_targets(crawl, base_url):
    out = []
    for url, d in crawl.items():
        for l in d["links"]:
            v = (l["value"] or "").strip()
            if not v or v.startswith(("mailto:", "tel:", "javascript:", "data:")):
                continue
            absolute = urljoin(d["base"], v)
            p = urlparse(absolute)
            if p.netloc == urlparse(base_url).netloc:
                out.append((url, v, p.path or "/", unquote(p.fragment)))
            elif p.netloc in ("nexussaudit.fr", "www.nexussaudit.fr"):
                out.append((url, v, p.path or "/", unquote(p.fragment)))
    return out


def test_liens_internes_sans_404_ni_ancre_orpheline(crawl, base_url, page):
    targets = internal_targets(crawl, base_url)
    assert targets
    problems = []
    cache = {}
    for src, raw, path, frag in targets:
        if path not in cache:
            cache[path] = page.request.get(base_url + path)
        r = cache[path]
        if r.status != 200:
            problems.append(f"{src} -> {raw} : HTTP {r.status}")
            continue
        if frag:
            local_url = "/" if path in ("/", "/index.html") else path
            ids = crawl.get(local_url, {}).get("ids")
            if ids is None:
                # ressource non HTML (txt, xml...) : pas d'ancre possible
                if not path.endswith((".txt", ".xml", ".svg", ".png")):
                    problems.append(f"{src} -> {raw} : page cible non repertoriee")
                continue
            if frag not in ids:
                problems.append(f"{src} -> {raw} : ancre #{frag} absente")
    assert not problems, "liens internes casses :\n" + "\n".join(problems)


def test_chaque_page_est_atteignable_depuis_l_accueil(crawl, base_url):
    graph = {}
    for src, raw, path, frag in internal_targets(crawl, base_url):
        target = "/" if path == "/index.html" else path
        graph.setdefault(src, set()).add(target)
    seen, stack = {"/"}, ["/"]
    while stack:
        cur = stack.pop()
        for nxt in graph.get(cur, ()):
            if nxt in PAGE_IDS and nxt not in seen:
                seen.add(nxt)
                stack.append(nxt)
    missing = set(PAGE_IDS) - seen
    assert not missing, f"pages orphelines (non atteignables depuis l'accueil) : {sorted(missing)}"


def test_liens_externes_bien_formes_et_securises(crawl):
    problems = []
    for url, d in crawl.items():
        for l in d["links"]:
            v = (l["value"] or "").strip()
            if l["tag"] != "a" or not v.startswith(("http://", "https://")):
                continue
            p = urlparse(v)
            if p.netloc in ("nexussaudit.fr", "www.nexussaudit.fr"):
                continue
            if p.scheme != "https":
                problems.append(f"{url} -> {v} : lien externe non HTTPS")
            if not p.netloc or "." not in p.netloc:
                problems.append(f"{url} -> {v} : domaine invalide")
    assert not problems, "\n".join(problems)


def test_liens_externes_ouvrent_sans_fuite_si_nouvel_onglet(browser, base_url):
    ctx = browser.new_context()
    page = ctx.new_page()
    problems = []
    for rel, url in PAGES:
        page.goto(base_url + url)
        bad = page.evaluate("""() => [...document.querySelectorAll('a[target="_blank"]')].filter(a => !/noopener/.test(a.rel)).map(a => a.href)""")
        problems += [f"{url} -> {b}" for b in bad]
    ctx.close()
    assert not problems, "liens target=_blank sans rel=noopener : " + ", ".join(problems)


@pytest.mark.parametrize("rel,url", PAGES, ids=PAGE_IDS)
def test_garde_fous_editoriaux_texte_visible(crawl, rel, url):
    text = crawl[url]["text"]
    hits = [name for name, rx in FORBIDDEN if rx.search(text)]
    assert not hits, f"{url} : mentions interdites dans le texte visible : {hits}"


def test_garde_fous_editoriaux_sources_et_fichiers():
    problems = []
    files = [ROOT / rel for rel, _ in PAGES] + [ROOT / f for f in ["llms.txt", "robots.txt", "sitemap.xml", "app.js"]]
    files += sorted(ROOT.glob("*/diagnostic.js")) + sorted((ROOT / "assets").glob("*.html"))
    for f in files:
        if not f.exists():
            continue
        s = f.read_text(encoding="utf-8")
        for name, rx in FORBIDDEN:
            for m in rx.finditer(s):
                line = s.count("\n", 0, m.start()) + 1
                problems.append(f"{f.relative_to(ROOT)}:{line} : {name}")
    assert not problems, "mentions interdites :\n" + "\n".join(problems)


def test_montants_sanctions_exacts():
    """Les sanctions citees doivent rester 7 500 € par infraction et 15 000 € en recidive."""
    problems = []
    for rel, url in PAGES:
        s = (ROOT / rel).read_text(encoding="utf-8")
        text = re.sub(r"<[^>]+>", " ", s)
        for m in re.finditer(r"(\d[\d\s\u00a0\u202f]*)\s*€\s*(?:d’amende\s*)?par infraction", text):
            amount = re.sub(r"[\s\u00a0\u202f]", " ", m.group(1)).strip()
            if amount != "7 500":
                problems.append(f"{url} : montant par infraction '{amount}'")
        for m in re.finditer(r"(\d[\d\s\u00a0\u202f]*)\s*€\s*en (?:cas de )?récidive", text):
            amount = re.sub(r"[\s\u00a0\u202f]", " ", m.group(1)).strip()
            if amount != "15 000":
                problems.append(f"{url} : montant recidive '{amount}'")
    sanctions = (ROOT / "sanctions-accessibilite-dgccrf-ecommerce/index.html").read_text(encoding="utf-8")
    assert "7 500 €" in sanctions and "15 000 €" in sanctions, "la page sanctions doit citer 7 500 € et 15 000 €"
    assert not problems, "\n".join(problems)


def test_clic_reel_sur_chaque_lien_interne_de_navigation(page, base_url, crawl):
    """Suit reellement les liens de navigation (en-tete, pied de page, guides lies)."""
    problems = []
    checked = set()
    for url, d in crawl.items():
        page.goto(base_url + url, wait_until="load")
        nav_links = page.eval_on_selector_all(
            "header a[href], footer a[href], nav.related a[href], .guides-band a[href], nav.breadcrumb a[href]",
            "els => els.map(e => e.getAttribute('href'))")
        for href in nav_links:
            if href.startswith(("mailto:", "#")):
                continue
            key = (url, href)
            if key in checked:
                continue
            checked.add(key)
            page.goto(base_url + url, wait_until="load")
            loc = page.locator(f'a[href="{href}"]').first
            if not loc.is_visible():
                continue
            loc.click()
            page.wait_for_load_state("load")
            target = urlparse(page.url)
            if not target.path or page.locator("h1").count() != 1:
                problems.append(f"{url} -> {href} : page cible anormale ({page.url})")
    assert checked
    assert not problems, "\n".join(problems)
    page.errors.assert_clean("navigation")
