"""
Coherence de l'architecture du site nexussaudit.fr (26 decembre 2026).

- Toutes les pages internes partagent le meme en-tete (Barometre, Guides,
  Diagnostic en 60 s, Comparatif gratuit) et le meme pied de page, sans
  debordement horizontal ni chevauchement dans l'en-tete a 360 px et 1280 px.
- Les FAQ des 13 pages du barometre sont des <details><summary> replies par
  defaut, qui s'ouvrent et se referment reellement au clic.
- Le terme interne "Option A" n'apparait plus dans aucun fichier servi
  publiquement par le site.

REGLE ABSOLUE DE NATHAN (25 decembre 2026) : a chaque mise a jour du site, on
rejoue les tests E2E. Si un test echoue, interdiction de modifier le test
automatiquement : diagnostiquer d'abord si le probleme vient du code ou du test ;
corriger le code si c'est un bug applicatif ; si c'est le test, expliquer le
probleme a Nathan et attendre sa validation avant de modifier le test.
"""
import re
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import pytest

from conftest import PAGES, ROOT

SITE = "https://nexussaudit.fr"

EXPECTED_HEADER = [
    ("Baromètre", "/barometre/"),
    ("Guides", "/guides/"),
    ("Diagnostic en 60 s", "/diagnostic-eaa/"),
    ("Comparatif gratuit", "/#contact"),
]
EXPECTED_FOOTER = [
    ("Accueil", "/"),
    ("Baromètre", "/barometre/"),
    ("Guides", "/guides/"),
    ("Diagnostic accessibilité", "/diagnostic-eaa/"),
    ("Accessibilité", "/accessibilite.html"),
    ("Mentions légales", "/mentions-legales.html"),
    ("CGU & Confidentialité", "/cgu.html"),
    ("CGV", "/cgv.html"),
]

# Pages internes = toutes les pages publiques sauf l'accueil (navigation par ancres propre a la landing).
INTERNAL_PAGES = [(rel, url) for rel, url in PAGES if url != "/"]
INTERNAL_IDS = [u for _, u in INTERNAL_PAGES]

BAROMETRE_PAGES = [(rel, url) for rel, url in PAGES if url.startswith("/barometre/")]
BAROMETRE_IDS = [u for _, u in BAROMETRE_PAGES]

WIDTHS = [360, 1280]


def _norm_text(t):
    return re.sub(r"\s+", " ", t.replace("\u00a0", " ")).strip()


def _site_path(page_url, href):
    absolute = urljoin(SITE + page_url, href)
    parts = urlsplit(absolute)
    return parts.path + (f"#{parts.fragment}" if parts.fragment else "")


LINKS_JS = """(sel) => [...document.querySelectorAll(sel)].map(a => {
  const r = a.getBoundingClientRect();
  const cs = getComputedStyle(a);
  return {text: a.textContent, href: a.getAttribute('href'), current: a.getAttribute('aria-current'),
          visible: cs.display !== 'none' && cs.visibility !== 'hidden' && r.width > 0 && r.height > 0,
          x: r.x, y: r.y, right: r.right, bottom: r.bottom};
})"""


def test_le_jeu_de_pages_internes_est_complet():
    assert len(INTERNAL_PAGES) == 28, f"28 pages internes attendues, trouvees {len(INTERNAL_PAGES)} : {INTERNAL_IDS}"
    assert len(BAROMETRE_PAGES) == 13, f"13 pages barometre attendues, trouvees {len(BAROMETRE_PAGES)} : {BAROMETRE_IDS}"


@pytest.mark.parametrize("width", WIDTHS)
@pytest.mark.parametrize("rel,url", INTERNAL_PAGES, ids=INTERNAL_IDS)
def test_header_et_footer_internes_identiques_sans_debordement(new_page, base_url, rel, url, width):
    page = new_page(width=width, height=900)
    resp = page.goto(base_url + url, wait_until="load")
    assert resp.status == 200, f"{url} : statut {resp.status}"

    header = page.evaluate(LINKS_JS, "header.site-header nav.nav a")
    got_header = [(_norm_text(a["text"]), _site_path(url, a["href"])) for a in header]
    assert got_header == EXPECTED_HEADER, f"{url} : en-tete different de l'en-tete interne commun : {got_header}"

    footer = page.evaluate(LINKS_JS, "footer nav.footer-links a")
    got_footer = [(_norm_text(a["text"]), _site_path(url, a["href"])) for a in footer]
    assert got_footer == EXPECTED_FOOTER, f"{url} : pied de page different du pied de page interne commun : {got_footer}"

    overflow = page.evaluate(
        "() => ({sw: document.documentElement.scrollWidth, bw: document.body.scrollWidth, iw: window.innerWidth})"
    )
    assert overflow["sw"] <= overflow["iw"] and overflow["bw"] <= overflow["iw"], (
        f"{url} en {width} px : debordement horizontal {overflow}"
    )

    visible = [a for a in header if a["visible"]]
    assert len(visible) == 4, f"{url} en {width} px : {len(visible)} entrees d'en-tete visibles sur 4"
    for a in visible:
        assert a["x"] >= -0.5 and a["right"] <= width + 0.5, (
            f"{url} en {width} px : entree « {_norm_text(a['text'])} » hors ecran ({a['x']:.1f} a {a['right']:.1f})"
        )
        assert a["bottom"] - a["y"] >= 24, f"{url} en {width} px : cible « {_norm_text(a['text'])} » trop petite"

    brand = page.locator("header.site-header .brand").bounding_box()
    boxes = [("logo", brand["x"], brand["y"], brand["x"] + brand["width"], brand["y"] + brand["height"])]
    boxes += [(_norm_text(a["text"]), a["x"], a["y"], a["right"], a["bottom"]) for a in visible]
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            n1, l1, t1, r1, b1 = boxes[i]
            n2, l2, t2, r2, b2 = boxes[j]
            overlap = l1 < r2 - 0.5 and r1 > l2 + 0.5 and t1 < b2 - 0.5 and b1 > t2 + 0.5
            assert not overlap, f"{url} en {width} px : « {n1} » et « {n2} » se chevauchent dans l'en-tete"
    page.errors.assert_clean(url)


@pytest.mark.parametrize("width", WIDTHS)
@pytest.mark.parametrize("rel,url", BAROMETRE_PAGES, ids=BAROMETRE_IDS)
def test_faq_barometre_en_details_repliables(new_page, base_url, rel, url, width):
    source = (ROOT / rel).read_text(encoding="utf-8")
    faq_src = re.search(r'<section class="faq".*?</section>', source, re.S)
    assert faq_src, f"{rel} : section FAQ introuvable"
    assert "<details" in faq_src.group(0) and "<summary" in faq_src.group(0), f"{rel} : FAQ sans <details><summary>"

    page = new_page(width=width, height=900)
    resp = page.goto(base_url + url, wait_until="load")
    assert resp.status == 200
    items = page.locator("section.faq details")
    n = items.count()
    assert n >= 3, f"{url} : {n} questions <details> dans la FAQ"
    # Chaque enfant direct de la FAQ (hors titre) est un <details><summary>.
    structure = page.evaluate(
        """() => [...document.querySelector('section.faq').children]
             .filter(e => e.tagName !== 'H2')
             .map(e => e.tagName + (e.tagName === 'DETAILS' && e.querySelector(':scope > summary') ? '>SUMMARY' : ''))"""
    )
    assert structure and all(s == "DETAILS>SUMMARY" for s in structure), f"{url} : structure FAQ {structure}"

    for i in range(n):
        d = items.nth(i)
        summary = d.locator(":scope > summary")
        answer = d.locator(":scope > p")
        assert not d.evaluate("e => e.open"), f"{url} : question {i + 1} ouverte par defaut"
        assert not answer.is_visible(), f"{url} : reponse {i + 1} visible alors que la question est fermee"

        summary.scroll_into_view_if_needed()
        summary.click()
        assert d.evaluate("e => e.open"), f"{url} : question {i + 1} ne s'ouvre pas au clic"
        assert answer.is_visible() and answer.inner_text().strip(), f"{url} : reponse {i + 1} non affichee apres ouverture"
        # Les autres questions restent fermees.
        for k in range(n):
            if k != i:
                assert not items.nth(k).evaluate("e => e.open"), f"{url} : ouvrir la question {i + 1} a ouvert la {k + 1}"

        summary.click()
        assert not d.evaluate("e => e.open"), f"{url} : question {i + 1} ne se referme pas au second clic"
        assert not answer.is_visible(), f"{url} : reponse {i + 1} encore visible apres fermeture"

    overflow = page.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth")
    assert overflow, f"{url} en {width} px : debordement horizontal avec la FAQ"
    page.errors.assert_clean(url)


PUBLIC_SUFFIXES = {".html", ".txt", ".xml", ".json", ".js", ".css", ".svg", ".webmanifest"}
SKIP_DIRS = {".git", "node_modules", ".venv", ".venv-e2e", "__pycache__", ".pytest_cache", "tests"}
OPTION_A = re.compile(r"option[\s\u00a0\u202f]+a\b", re.I)


def public_files():
    out = []
    for p in sorted(ROOT.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in PUBLIC_SUFFIXES:
            continue
        parts = p.relative_to(ROOT).parts[:-1]
        if any(part in SKIP_DIRS or part.startswith(".") for part in parts):
            continue
        out.append(p)
    return out


def test_aucune_occurrence_publique_de_option_a():
    files = public_files()
    assert any(p.name == "llms.txt" for p in files), "llms.txt introuvable"
    problems = []
    for p in files:
        text = p.read_text(encoding="utf-8", errors="replace")
        for m in OPTION_A.finditer(text):
            line = text.count("\n", 0, m.start()) + 1
            problems.append(f"{p.relative_to(ROOT)}:{line}")
    assert not problems, "terme interne « Option A » encore present dans des fichiers publics : " + ", ".join(problems)


def test_llms_txt_cite_le_protocole_d_audit_nexuss():
    text = (ROOT / "llms.txt").read_text(encoding="utf-8")
    assert "protocole d’audit NEXUSS" in text or "protocole d'audit NEXUSS" in text
