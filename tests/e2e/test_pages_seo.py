"""
Pages, routes et SEO technique de nexussaudit.fr.

REGLE ABSOLUE DE NATHAN (25 decembre 2026) : a chaque mise a jour du site, on
rejoue les tests E2E. Si un test echoue, interdiction de modifier le test
automatiquement : diagnostiquer d'abord si le probleme vient du code ou du test ;
corriger le code si c'est un bug applicatif ; si c'est le test, expliquer le
probleme a Nathan et attendre sa validation avant de modifier le test.
"""
import json
import re
import xml.etree.ElementTree as ET
from urllib.parse import urlparse

import pytest

from conftest import PAGES, PAGE_IDS, ROOT, SITE_ORIGIN, public_url


def goto_ok(page, base_url, url):
    resp = page.goto(base_url + url, wait_until="load")
    assert resp is not None and resp.status == 200, f"{url} : statut {resp and resp.status}"
    page.wait_for_timeout(150)
    return resp


def test_au_moins_les_pages_connues_sont_decouvertes():
    urls = set(PAGE_IDS)
    for u in ["/", "/diagnostic-eaa/", "/mentions-legales.html", "/cgu.html", "/cgv.html", "/accessibilite.html"]:
        assert u in urls, f"page attendue absente : {u}"


@pytest.mark.parametrize("rel,url", PAGES, ids=PAGE_IDS)
def test_page_charge_en_200_sans_erreur(page, base_url, rel, url):
    goto_ok(page, base_url, url)
    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    page.wait_for_timeout(300)
    page.errors.assert_clean(url)


@pytest.mark.parametrize("rel,url", PAGES, ids=PAGE_IDS)
def test_page_metadonnees_seo(page, base_url, rel, url):
    goto_ok(page, base_url, url)
    assert page.get_attribute("html", "lang") == "fr", f"{url} : lang doit etre fr"
    title = page.title().strip()
    assert title, f"{url} : <title> vide"
    desc = page.locator('meta[name="description"]')
    assert desc.count() == 1, f"{url} : meta description absente ou en double"
    assert (desc.get_attribute("content") or "").strip(), f"{url} : meta description vide"
    canon = page.locator('link[rel="canonical"]')
    assert canon.count() == 1, f"{url} : canonical absent ou en double"
    assert canon.get_attribute("href") == public_url(url), f"{url} : canonical {canon.get_attribute('href')} != {public_url(url)}"
    robots = page.locator('meta[name="robots"]')
    if robots.count():
        assert "noindex" not in (robots.first.get_attribute("content") or ""), f"{url} : page en noindex"
    assert page.locator('meta[name="viewport"]').count() == 1, f"{url} : viewport absent"
    assert page.locator("h1").count() == 1, f"{url} : {page.locator('h1').count()} h1 (attendu 1)"
    assert page.locator("main").count() == 1, f"{url} : un seul <main> attendu"


def test_titres_uniques():
    titles = {}
    for rel, url in PAGES:
        m = re.search(r"<title>(.*?)</title>", (ROOT / rel).read_text(encoding="utf-8"), re.S)
        assert m and m.group(1).strip(), f"{url} : title vide"
        titles.setdefault(m.group(1).strip(), []).append(url)
    dups = {t: u for t, u in titles.items() if len(u) > 1}
    assert not dups, f"titres en double : {dups}"


def test_descriptions_uniques():
    descs = {}
    for rel, url in PAGES:
        m = re.search(r'<meta name="description" content="([^"]*)"', (ROOT / rel).read_text(encoding="utf-8"))
        assert m, f"{url} : description absente"
        descs.setdefault(m.group(1).strip(), []).append(url)
    dups = {t: u for t, u in descs.items() if len(u) > 1}
    assert not dups, f"descriptions en double : {dups}"


@pytest.mark.parametrize("rel,url", PAGES, ids=PAGE_IDS)
def test_donnees_structurees_jsonld_valides(page, base_url, rel, url):
    goto_ok(page, base_url, url)
    blocks = page.locator('script[type="application/ld+json"]')
    assert blocks.count() >= 1, f"{url} : aucune donnee structuree JSON-LD"
    for i in range(blocks.count()):
        data = json.loads(blocks.nth(i).text_content())
        assert data.get("@context") == "https://schema.org", f"{url} : @context JSON-LD inattendu"
        graph = data.get("@graph", [data])
        assert graph, f"{url} : JSON-LD vide"
        urls = [n.get("url") for n in graph if isinstance(n, dict) and n.get("url")]
        assert public_url(url) in urls or url == "/", f"{url} : JSON-LD ne reference pas l'URL canonique ({urls})"


@pytest.mark.parametrize("rel,url", PAGES, ids=PAGE_IDS)
def test_open_graph_et_images_avec_alt(page, base_url, rel, url):
    goto_ok(page, base_url, url)
    for prop in ["og:title", "og:description", "og:url", "og:image"]:
        loc = page.locator(f'meta[property="{prop}"]')
        assert loc.count() == 1 and (loc.get_attribute("content") or "").strip(), f"{url} : {prop} absent ou vide"
    assert page.locator('meta[property="og:url"]').get_attribute("content") == public_url(url)
    missing = page.eval_on_selector_all("img", "els => els.filter(e => !e.hasAttribute('alt')).map(e => e.getAttribute('src'))")
    assert not missing, f"{url} : images sans attribut alt : {missing}"
    broken = page.eval_on_selector_all("img", "els => els.filter(e => e.complete && e.naturalWidth === 0).map(e => e.getAttribute('src'))")
    assert not broken, f"{url} : images non chargees : {broken}"


@pytest.mark.parametrize("rel,url", PAGES, ids=PAGE_IDS)
def test_identifiants_uniques(page, base_url, rel, url):
    goto_ok(page, base_url, url)
    dups = page.evaluate("""() => { const ids=[...document.querySelectorAll('[id]')].map(e=>e.id); return ids.filter((v,i)=>ids.indexOf(v)!==i); }""")
    assert not dups, f"{url} : id en double {dups}"


def _get(page, base_url, path):
    return page.request.get(base_url + path)


def test_sitemap_xml_coherent(page, base_url):
    r = _get(page, base_url, "/sitemap.xml")
    assert r.status == 200
    root = ET.fromstring(r.text())
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    locs = [e.text.strip() for e in root.findall(".//s:loc", ns)]
    assert len(locs) == len(set(locs)), "sitemap : URL en double"
    expected = {public_url(u) for u in PAGE_IDS}
    assert set(locs) == expected, f"sitemap different des pages : manque {expected - set(locs)}, en trop {set(locs) - expected}"
    for loc in locs:
        path = urlparse(loc).path
        assert _get(page, base_url, path).status == 200, f"sitemap : {loc} ne repond pas 200"


def test_robots_txt(page, base_url):
    r = _get(page, base_url, "/robots.txt")
    assert r.status == 200
    txt = r.text()
    assert f"Sitemap: {SITE_ORIGIN}/sitemap.xml" in txt
    assert not re.search(r"^Disallow:\s*/\s*$", txt, re.M), "robots.txt bloque tout le site"
    for bot in ["Googlebot", "GPTBot", "ClaudeBot", "PerplexityBot"]:
        assert bot in txt, f"robots.txt : {bot} non mentionne"


def test_llms_txt_liens_valides(page, base_url):
    r = _get(page, base_url, "/llms.txt")
    assert r.status == 200
    txt = r.text()
    assert txt.startswith("# "), "llms.txt : doit commencer par un titre #"
    links = re.findall(r"\]\((https://nexussaudit\.fr[^)]*)\)", txt)
    assert links, "llms.txt : aucun lien interne"
    for link in links:
        p = urlparse(link)
        resp = _get(page, base_url, p.path or "/")
        assert resp.status == 200, f"llms.txt : {link} -> {resp.status}"
        if p.fragment:
            assert f'id="{p.fragment}"' in resp.text(), f"llms.txt : ancre #{p.fragment} absente de {p.path}"
    for u in PAGE_IDS:
        assert public_url(u) in txt, f"llms.txt : la page {u} n'est pas listee"


def test_fichiers_techniques_et_404(page, base_url):
    for path in ["/CNAME", "/assets/favicon.svg", "/assets/og-preview.png", "/styles.css"]:
        assert _get(page, base_url, path).status == 200, path
    assert _get(page, base_url, "/CNAME").text().strip() == "nexussaudit.fr"
    assert _get(page, base_url, "/page-inexistante-e2e/").status == 404
    assert _get(page, base_url, "/index.html").status == 200
