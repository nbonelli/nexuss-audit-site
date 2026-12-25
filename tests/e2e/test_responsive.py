"""
Responsive (desktop 1280x900 et mobile 360x780) et accessibilite de base.

REGLE ABSOLUE DE NATHAN (25 decembre 2026) : a chaque mise a jour du site, on
rejoue les tests E2E. Si un test echoue, interdiction de modifier le test
automatiquement : diagnostiquer d'abord si le probleme vient du code ou du test ;
corriger le code si c'est un bug applicatif ; si c'est le test, expliquer le
probleme a Nathan et attendre sa validation avant de modifier le test.

Le site n'a pas de menu burger : sous 860 px, les liens de section de l'accueil
sont masques et le bouton principal reste visible. Les tests verifient ce
comportement reel, et la navigation mobile des pages internes (lien nav-keep).
"""
import pytest

from conftest import PAGES, PAGE_IDS

VIEWPORTS = [(1280, 900), (360, 780)]
VP_IDS = [f"{w}x{h}" for w, h in VIEWPORTS]


def overflow(page):
    return page.evaluate("""() => {
      const iw = window.innerWidth;
      const sw = Math.max(document.documentElement.scrollWidth, document.body.scrollWidth);
      const offenders = [...document.querySelectorAll('body *')].filter(e => {
        const r = e.getBoundingClientRect();
        if (r.width === 0 || r.height === 0) return false;
        const cs = getComputedStyle(e);
        if (cs.position === 'fixed') return false;
        if (e.closest('.vh, .table-scroll, [aria-hidden="true"]')) return false;
        return r.right > iw + 1 && cs.overflowX !== 'auto' && cs.overflowX !== 'scroll';
      }).slice(0, 5).map(e => e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + (e.className && typeof e.className === 'string' ? '.' + e.className.trim().split(/\\s+/).join('.') : ''));
      return {iw, sw, offenders};
    }""")


@pytest.mark.parametrize("w,h", VIEWPORTS, ids=VP_IDS)
@pytest.mark.parametrize("rel,url", PAGES, ids=PAGE_IDS)
def test_pas_de_debordement_horizontal(new_page, base_url, rel, url, w, h):
    page = new_page(w, h)
    resp = page.goto(base_url + url, wait_until="load")
    assert resp.status == 200
    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    page.wait_for_timeout(300)
    o = overflow(page)
    assert o["sw"] <= o["iw"], f"{url} en {w}x{h} : scrollWidth {o['sw']} > innerWidth {o['iw']} ({o['offenders']})"
    # ouvrir tous les accordeons ne doit pas creer de debordement
    page.evaluate("document.querySelectorAll('details').forEach(d => d.open = true)")
    page.wait_for_timeout(100)
    o = overflow(page)
    assert o["sw"] <= o["iw"], f"{url} en {w}x{h}, accordeons ouverts : scrollWidth {o['sw']} > {o['iw']} ({o['offenders']})"
    page.errors.assert_clean(f"{url} {w}x{h}")


@pytest.mark.parametrize("w,h", VIEWPORTS, ids=VP_IDS)
def test_diagnostic_resultat_sans_debordement(new_page, base_url, w, h):
    page = new_page(w, h)
    page.goto(base_url + "/diagnostic-eaa/", wait_until="load")
    page.wait_for_selector("#diag-form", state="visible")
    for i, (n, v) in enumerate([("effectif", "ge250"), ("ca", "gt50"), ("b2c", "oui"), ("plateforme", "magento"), ("declaration", "non")]):
        o = overflow(page)
        assert o["sw"] <= o["iw"], f"diagnostic etape {i} en {w}x{h} : {o}"
        page.check(f'input[name="{n}"][value="{v}"]')
        page.click("#diag-next")
    assert page.locator("#diag-result").is_visible()
    o = overflow(page)
    assert o["sw"] <= o["iw"], f"resultat diagnostic en {w}x{h} : {o}"
    page.errors.assert_clean("diagnostic")


@pytest.mark.parametrize("rel,url", PAGES, ids=PAGE_IDS)
def test_navigation_mobile_visible_et_cliquable(new_page, base_url, rel, url):
    page = new_page(360, 780)
    page.goto(base_url + url, wait_until="load")
    nav = page.locator("header .nav")
    assert nav.is_visible()
    links = nav.locator("a")
    visible = [links.nth(i) for i in range(links.count()) if links.nth(i).is_visible()]
    assert visible, f"{url} : aucun lien de navigation visible sur mobile"
    for a in visible:
        box = a.bounding_box()
        assert box and box["width"] > 0 and box["height"] >= 24, f"{url} : cible tactile trop petite {box}"
        assert box["x"] >= 0 and box["x"] + box["width"] <= 360 + 1, f"{url} : lien de navigation hors ecran {box}"
        assert a.is_enabled()
    # le lien garde sur mobile mene bien quelque part
    keep = nav.locator("a.nav-keep")
    if keep.count():
        assert keep.first.is_visible(), f"{url} : lien nav-keep masque sur mobile"
        href = keep.first.get_attribute("href")
        keep.first.click()
        page.wait_for_load_state("load")
        assert page.locator("h1").count() == 1, f"{url} : nav-keep {href} ne mene pas a une page"
    hidden_sections = nav.locator("a:not(.btn):not(.nav-keep)")
    for i in range(hidden_sections.count()):
        assert not hidden_sections.nth(i).is_visible(), f"{url} : lien de section visible sur mobile alors que le CSS le masque"
    page.errors.assert_clean(url)


def test_navigation_desktop_complete(new_page, base_url):
    page = new_page(1280, 900)
    page.goto(base_url + "/", wait_until="load")
    links = page.locator("header .nav a")
    assert links.count() >= 6
    for i in range(links.count()):
        assert links.nth(i).is_visible(), f"lien de navigation {i} masque sur desktop"


@pytest.mark.parametrize("w,h", VIEWPORTS, ids=VP_IDS)
def test_elements_interactifs_accueil_visibles(new_page, base_url, w, h):
    page = new_page(w, h)
    page.goto(base_url + "/", wait_until="load")
    selectors = ['#releve button[data-view="avant"]', '#releve button[data-view="apres"]', '.filters button', '#demande input', '#demande button[type="submit"]', 'details.bench-data summary']
    for sel in selectors:
        loc = page.locator(sel)
        for i in range(loc.count()):
            el = loc.nth(i)
            el.scroll_into_view_if_needed()
            assert el.is_visible(), f"{sel} #{i} invisible en {w}x{h}"
            box = el.bounding_box()
            assert box["x"] >= -1 and box["x"] + box["width"] <= w + 1, f"{sel} #{i} hors ecran en {w}x{h} : {box}"
    page.click('#releve button[data-view="avant"]')
    assert page.get_attribute("#releve", "data-state") == "avant"
    page.click('.filters button[data-filter="ia"]')
    assert page.get_attribute('.filters button[data-filter="ia"]', "aria-pressed") == "true"
    page.locator("details.bench-data summary").click()
    assert page.locator("details.bench-data").evaluate("e => e.open")
    o = overflow(page)
    assert o["sw"] <= o["iw"], f"tableau benchmark ouvert en {w}x{h} : {o}"
    page.errors.assert_clean("/")


@pytest.mark.parametrize("w,h", VIEWPORTS, ids=VP_IDS)
def test_diagnostic_mobile_parcours_complet(new_page, base_url, w, h):
    page = new_page(w, h, has_touch=(w < 500))
    page.goto(base_url + "/diagnostic-eaa/", wait_until="load")
    page.wait_for_selector("#diag-form", state="visible")
    for n, v in [("effectif", "lt10"), ("ca", "lt2"), ("b2c", "oui"), ("plateforme", "woocommerce"), ("declaration", "oui")]:
        label = page.locator(f'label.choice:has(input[name="{n}"][value="{v}"])')
        label.scroll_into_view_if_needed()
        box = label.bounding_box()
        assert box["height"] >= 24, f"choix {n}={v} trop petit : {box}"
        label.click()
        assert page.is_checked(f'input[name="{n}"][value="{v}"]')
        page.click("#diag-next")
    assert page.locator("#diag-result").is_visible()
    assert "exempte" in page.locator("#res-status").get_attribute("class").split()
    for sel in ["#res-url", "#res-mailto", "#res-copy", "#diag-restart"]:
        el = page.locator(sel)
        el.scroll_into_view_if_needed()
        assert el.is_visible()
        box = el.bounding_box()
        assert box["x"] >= -1 and box["x"] + box["width"] <= w + 1, f"{sel} hors ecran : {box}"
    page.click("#diag-restart")
    assert page.locator("#diag-form").is_visible()
    page.errors.assert_clean("diagnostic")


@pytest.mark.parametrize("rel,url", PAGES, ids=PAGE_IDS)
def test_zoom_texte_200_pourcent_sans_debordement(new_page, base_url, rel, url):
    """Reflow WCAG 1.4.10 : equivalent d'un zoom 200 % sur desktop (640 px de large)."""
    page = new_page(640, 900)
    page.goto(base_url + url, wait_until="load")
    o = overflow(page)
    assert o["sw"] <= o["iw"], f"{url} a 640 px : scrollWidth {o['sw']} > {o['iw']} ({o['offenders']})"


@pytest.mark.parametrize("rel,url", PAGES, ids=PAGE_IDS)
def test_focus_visible_au_clavier(new_page, base_url, rel, url):
    page = new_page(1280, 900)
    page.goto(base_url + url, wait_until="load")
    seen = []
    for _ in range(12):
        page.keyboard.press("Tab")
        info = page.evaluate("""() => { const e = document.activeElement; if (!e || e === document.body) return null;
          const cs = getComputedStyle(e); return {tag: e.tagName, outline: cs.outlineStyle !== 'none' && parseFloat(cs.outlineWidth) > 0, shadow: cs.boxShadow !== 'none'}; }""")
        if info:
            seen.append(info)
    assert seen, f"{url} : aucun element focusable au clavier"
    no_focus = [s for s in seen if not (s["outline"] or s["shadow"])]
    assert not no_focus, f"{url} : elements sans indicateur de focus visible : {no_focus}"
