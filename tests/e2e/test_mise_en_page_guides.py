"""
Mise en page des guides, espaces insecables avant la ponctuation double et puces sans point-virgule final.

REGLE ABSOLUE DE NATHAN (25 decembre 2026) : a chaque mise a jour du site, on
rejoue les tests E2E. Si un test echoue, interdiction de modifier le test
automatiquement : diagnostiquer d'abord si le probleme vient du code ou du test ;
corriger le code si c'est un bug applicatif ; si c'est le test, expliquer le
probleme a Nathan et attendre sa validation avant de modifier le test.

Ajoute le 26 decembre 2026 apres deux remarques de Nathan sur
/sanctions-accessibilite-dgccrf-ecommerce/ : grand vide a droite de la colonne de
lecture, et deux-points du titre passe seul en debut de ligne.
"""
import re
from html.parser import HTMLParser

import pytest

from conftest import PAGES, PAGE_IDS, ROOT

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
SKIP = {"script", "style", "code", "pre", "textarea", "title"}
NBSP_TARGETS = {"h1", "h2", "h3", "p", "li"}
ASCII_SPACE_BEFORE_PUNCT = re.compile(r" [:?!;]")


class _TextCollector(HTMLParser):
    """Collecte le texte visible (entites decodees) situe dans les balises cibles."""

    def __init__(self, targets):
        super().__init__(convert_charrefs=True)
        self.targets = targets
        self.stack = []
        self.chunks = []

    def handle_starttag(self, tag, attrs):
        if tag not in VOID:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in self.stack:
            while self.stack and self.stack.pop() != tag:
                pass

    def handle_data(self, data):
        if any(t in SKIP for t in self.stack):
            return
        inside = [t for t in self.stack if t in self.targets]
        if inside:
            self.chunks.append((inside[-1], data))


def _read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


@pytest.mark.parametrize("rel,url", PAGES, ids=PAGE_IDS)
def test_pas_d_espace_secable_avant_ponctuation_double(rel, url):
    parser = _TextCollector(NBSP_TARGETS)
    parser.feed(_read(rel))
    bad = []
    for tag, text in parser.chunks:
        for m in ASCII_SPACE_BEFORE_PUNCT.finditer(text):
            bad.append(f"<{tag}> ...{text[max(0, m.start() - 40):m.end() + 20].strip()}...")
    assert not bad, (
        f"{rel} : espace secable avant : ? ! ou ; (utiliser &nbsp;) dans " + " | ".join(bad)
    )


@pytest.mark.parametrize("rel,url", PAGES, ids=PAGE_IDS)
def test_aucune_puce_ne_finit_par_un_point_virgule(rel, url):
    bad = []
    for m in re.finditer(r"<li\b[^>]*>(.*?)</li>", _read(rel), re.S):
        text = re.sub(r"<[^>]+>", "", m.group(1))
        text = text.replace("&nbsp;", "\u00a0").replace("&#160;", "\u00a0").strip()
        if text.endswith(";"):
            bad.append(text[-80:])
    assert not bad, f"{rel} : puce terminee par un point-virgule : " + " | ".join(bad)


GUIDE_PAGES = [
    "/sanctions-accessibilite-dgccrf-ecommerce/",
    "/guides/",
    "/diagnostic-eaa/",
    "/accessibilite-shopify-conformite-eaa/",
    "/accessibilite-prestashop-conformite-eaa/",
    "/accessibilite-woocommerce-conformite-eaa/",
    "/declaration-accessibilite-ecommerce/",
    "/cout-mise-en-conformite-eaa/",
    "/vitesse-mobile-conversion-ecommerce/",
    "/referencement-ia-ecommerce/",
    "/rgaa-5-wcag-2-2-ecommerce-2027/",
    "/barometre/",
    "/barometre/mode-accessoires/",
]


@pytest.mark.parametrize("width", [1280, 1440])
@pytest.mark.parametrize("url", GUIDE_PAGES)
def test_colonne_de_lecture_centree_sur_ordinateur(page, base_url, url, width):
    page.set_viewport_size({"width": width, "height": 800})
    page.goto(base_url + url, wait_until="load")
    box = page.locator(".guide .doc").first.bounding_box()
    assert box is not None, f"{url} : .guide .doc introuvable"
    left = box["x"]
    right = width - (box["x"] + box["width"])
    assert abs(left - right) <= 4, f"{url} a {width}px : marge gauche {left:.1f}, marge droite {right:.1f}"
    crumb = page.locator(".guide .breadcrumb").first
    if crumb.count():
        cb = crumb.bounding_box()
        assert abs(cb["x"] - left) <= 2, f"{url} : le fil d'Ariane n'est pas aligne sur la colonne"


@pytest.mark.parametrize("url", GUIDE_PAGES + ["/cgv.html", "/cgu.html", "/mentions-legales.html", "/accessibilite.html"])
def test_pas_de_debordement_horizontal_mobile_360(page, base_url, url):
    page.set_viewport_size({"width": 360, "height": 800})
    page.goto(base_url + url, wait_until="load")
    sw = page.evaluate("Math.max(document.documentElement.scrollWidth, document.body.scrollWidth)")
    assert sw <= 361, f"{url} : debordement horizontal a 360px ({sw})"
    box = page.locator(".doc").first.bounding_box()
    assert box["x"] >= 0 and box["x"] + box["width"] <= 360.5, f"{url} : .doc sort de l'ecran a 360px"


@pytest.mark.parametrize("width", [1280, 1440])
@pytest.mark.parametrize("url", ["/cgv.html", "/cgu.html", "/mentions-legales.html", "/accessibilite.html"])
def test_pages_legales_centrees(page, base_url, url, width):
    page.set_viewport_size({"width": width, "height": 800})
    page.goto(base_url + url, wait_until="load")
    box = page.locator("main.doc").bounding_box()
    left = box["x"]
    right = width - (box["x"] + box["width"])
    assert abs(left - right) <= 4, f"{url} a {width}px : marge gauche {left:.1f}, marge droite {right:.1f}"


def test_titre_sanctions_sans_deux_points_orphelin(page, base_url):
    """Le deux-points du h1 reste colle au mot qui le precede, a plusieurs largeurs."""
    for width in (360, 768, 1024, 1280, 1440):
        page.set_viewport_size({"width": width, "height": 800})
        page.goto(base_url + "/sanctions-accessibilite-dgccrf-ecommerce/", wait_until="load")
        lines = page.evaluate(
            """() => {
              const h = document.querySelector('h1');
              const walker = document.createTreeWalker(h, NodeFilter.SHOW_TEXT);
              const out = [];
              let node;
              while ((node = walker.nextNode())) {
                const t = node.textContent;
                for (let i = 0; i < t.length; i++) {
                  const r = document.createRange();
                  r.setStart(node, i); r.setEnd(node, i + 1);
                  const rect = r.getBoundingClientRect();
                  out.push([t[i], Math.round(rect.top)]);
                }
              }
              return out;
            }"""
        )
        tops = sorted({top for _, top in lines})
        for idx, (ch, top) in enumerate(lines):
            if ch == ":":
                # premier caractere visible de sa ligne => deux-points orphelin
                line_chars = [c for c, tp in lines if abs(tp - top) <= 2]
                first_visible = next(c for c in line_chars if not c.isspace())
                starts_line = all(c.isspace() for c, tp in lines[:idx] if abs(tp - top) <= 2)
                assert not (starts_line and len(tops) > 1), f"h1 a {width}px : deux-points seul en debut de ligne"
                assert first_visible != ":" or len(tops) == 1
