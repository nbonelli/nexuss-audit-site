"""
Page d'accueil : releve avant/objectif, benchmark, filtres des sources,
accordeons, ancres, lien d'evitement, formulaire de demande de comparatif.

REGLE ABSOLUE DE NATHAN (25 decembre 2026) : a chaque mise a jour du site, on
rejoue les tests E2E. Si un test echoue, interdiction de modifier le test
automatiquement : diagnostiquer d'abord si le probleme vient du code ou du test ;
corriger le code si c'est un bug applicatif ; si c'est le test, expliquer le
probleme a Nathan et attendre sa validation avant de modifier le test.
"""
from urllib.parse import parse_qs, urlparse

import pytest

SCORES = [50, 51, 52, 52, 52, 52, 54, 55, 55, 55, 56, 56, 56, 56, 57, 57, 57, 57, 57, 57, 57, 58, 58, 58, 58, 58, 59, 59, 59, 59, 59, 59, 59, 59, 59, 60, 60, 60, 60, 60, 60, 60, 60, 60, 60, 60, 61, 61, 61, 61, 61, 61, 61, 61, 61, 61, 62, 62, 62, 62, 62, 62, 62, 62, 62, 62, 62, 62, 62, 62, 62, 62, 63, 63, 63, 63, 63, 63, 63, 63, 63, 63, 63, 63, 63, 63, 63, 63, 63, 63, 63, 63, 63, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 65, 65, 65, 65, 65, 65, 65, 65, 65, 65, 65, 65, 65, 65, 65, 65, 65, 65, 65, 65, 65, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 69, 69, 69, 69, 69, 69, 69, 69, 69, 69, 69, 69, 69, 69, 69, 69, 69, 69, 69, 69, 69, 69, 69, 69, 69, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 77, 77, 77, 77, 77, 77, 77, 77, 77, 77, 77, 77, 77, 77, 77, 77, 77, 77, 77, 77, 77, 77, 77, 77, 77, 77, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 79, 79, 79, 79, 79, 79, 79, 79, 79, 79, 79, 79, 79, 79, 79, 79, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 81, 81, 81, 81, 81, 82, 82, 82, 82, 82, 82, 83, 83, 84, 84, 85, 86]


def open_home(page, base_url):
    resp = page.goto(base_url + "/", wait_until="load")
    assert resp.status == 200
    page.wait_for_timeout(100)


def sheet_state(page):
    return page.evaluate("""() => ({
      state: document.getElementById('releve').dataset.state,
      pressed: [...document.querySelectorAll('#releve .switch button')].map(b => b.dataset.view + ':' + b.getAttribute('aria-pressed')),
      bars: [...document.querySelectorAll('#releve .bar i')].map(b => b.style.transform),
    })""")


def test_releve_avant_objectif_bascule(page, base_url):
    open_home(page, base_url)
    s = sheet_state(page)
    assert s["state"] == "apres"
    assert s["pressed"] == ["avant:false", "apres:true"]
    bars = page.eval_on_selector_all("#releve .bar i", "els => els.map(e => [e.dataset.avant, e.dataset.apres])")
    assert len(bars) == 3

    def scale(vals, idx):
        return [f"scaleX({float(v[idx]) / 100:g})" for v in vals]

    assert s["bars"] == scale(bars, 1)

    page.click('#releve button[data-view="avant"]')
    s = sheet_state(page)
    assert s["state"] == "avant" and s["pressed"] == ["avant:true", "apres:false"]
    assert s["bars"] == scale(bars, 0)
    page.wait_for_timeout(700)
    assert page.locator("#releve td.v-obj .to").first.is_hidden(), "en vue Avant, les objectifs doivent etre masques"

    # recliquer sur le bouton actif revient a la comparaison
    page.click('#releve button[data-view="avant"]')
    s = sheet_state(page)
    assert s["state"] == "comparer" and s["pressed"] == ["avant:false", "apres:false"]
    assert s["bars"] == scale(bars, 1)
    page.wait_for_timeout(700)
    assert page.locator("#releve td.v-obj .to").first.is_visible()
    assert page.locator("#releve td.v-avant .from").first.is_visible()

    page.click('#releve button[data-view="apres"]')
    assert sheet_state(page)["state"] == "apres"
    page.click('#releve button[data-view="apres"]')
    assert sheet_state(page)["state"] == "comparer"
    page.click('#releve button[data-view="avant"]')
    assert sheet_state(page)["state"] == "avant"
    page.click('#releve button[data-view="apres"]')
    assert sheet_state(page)["state"] == "apres"
    page.errors.assert_clean("/")


def test_releve_valeurs_coherentes_avec_les_barres(page, base_url):
    open_home(page, base_url)
    rows = page.evaluate("""() => [...document.querySelectorAll('#releve .bar i')].map(b => {
        const tr = b.closest('tr');
        return {avant: b.dataset.avant, apres: b.dataset.apres,
                from: tr.querySelector('.from').textContent.trim(), to: tr.querySelector('.to').textContent.trim()};
    })""")
    for r in rows:
        assert 0 <= float(r["avant"]) <= 100 and 0 <= float(r["apres"]) <= 100, r
        if r["from"] == "79 / 646":
            assert r["avant"] == "12.2", r
            assert abs(79 / 646 * 100 - 12.2) < 0.05
            continue
        assert r["from"].replace(",", ".").startswith(str(float(r["avant"])).replace(".0", "").rstrip("0").rstrip(".") if "." in str(float(r["avant"])) else str(int(float(r["avant"])))), r


def test_benchmark_25_boutiques(page, base_url):
    open_home(page, base_url)
    bars = page.locator(".strip .bar-col")
    counts = {}
    for score in SCORES:
        counts[score] = counts.get(score, 0) + 1
    keys = sorted(counts)
    assert bars.count() == len(keys)
    assert sum(counts.values()) == 646
    classes = page.eval_on_selector_all(".strip .bar-col", "els => els.map(e => e.className)")
    for score, cls in zip(keys, classes):
        expected = "low" if score < 60 else "mid" if score < 85 else "ok"
        assert expected in cls.split(), f"score {score} : classe {cls}"
    xs = page.eval_on_selector_all(".strip .bar-col", "els => els.map(e => parseFloat(e.style.getPropertyValue('--x')))")
    for score, x in zip(keys, xs):
        assert abs(x - (score - 40) / 60 * 100) < 0.01, f"score {score} place a {x}%"
    d = page.locator("details.bench-data")
    assert not d.evaluate("e => e.open")
    d.locator("summary").click()
    assert d.evaluate("e => e.open")
    rows = page.eval_on_selector_all("#bench-tbody tr", "els => els.map(tr => [tr.children[0].textContent, tr.children[1].textContent])")
    assert rows == [[str(score), str(counts[score])] for score in keys]
    d.locator("summary").click()
    assert not d.evaluate("e => e.open")
    page.errors.assert_clean("/")


def visible_sources(page):
    return page.eval_on_selector_all("#liste-sources li", "els => els.filter(e => !e.hidden).map(e => e.dataset.cat)")


@pytest.mark.parametrize("f", ["all", "legal", "perf", "a11y", "ia"])
def test_filtres_des_sources(page, base_url, f):
    open_home(page, base_url)
    total = page.locator("#liste-sources li").count()
    assert total == 12
    assert len(visible_sources(page)) == 12
    btn = page.locator(f'.filters button[data-filter="{f}"]')
    btn.click()
    pressed = page.eval_on_selector_all(".filters button", "els => els.filter(b => b.getAttribute('aria-pressed') === 'true').map(b => b.dataset.filter)")
    assert pressed == [f]
    vis = visible_sources(page)
    if f == "all":
        assert len(vis) == 12
    else:
        assert vis and set(vis) == {f}, f"filtre {f} : {vis}"
        assert len(vis) == page.locator(f'#liste-sources li[data-cat="{f}"]').count()
    status = page.locator("#filtre-statut").inner_text()
    n = len(vis)
    assert status.startswith(f"{n} source" + ("s affichées" if n > 1 else " affichée")), status
    if f != "all":
        assert "pour le thème " + btn.inner_text().strip() in status
    # retour a toutes
    page.click('.filters button[data-filter="all"]')
    assert len(visible_sources(page)) == 12
    page.errors.assert_clean("/")


def test_accordeons_sources_et_faq_accueil(page, base_url):
    open_home(page, base_url)
    details = page.locator("main details")
    n = details.count()
    assert n >= 12
    for i in range(n):
        d = details.nth(i)
        before = d.evaluate("e => e.open")
        d.locator("summary").scroll_into_view_if_needed()
        d.locator("summary").click()
        assert d.evaluate("e => e.open") != before, f"details #{i} ne bascule pas"
        d.locator("summary").click()
        assert d.evaluate("e => e.open") == before, f"details #{i} ne revient pas"
    page.errors.assert_clean("/")


def test_accordeon_au_clavier(page, base_url):
    open_home(page, base_url)
    s = page.locator("details.bench-data summary")
    s.focus()
    page.keyboard.press("Enter")
    assert page.locator("details.bench-data").evaluate("e => e.open")
    page.keyboard.press("Enter")
    assert not page.locator("details.bench-data").evaluate("e => e.open")


@pytest.mark.parametrize("anchor", ["#pourquoi", "#comparatif", "#livrable", "#offre", "#sources", "#contact"])
def test_ancres_navigation_accueil(page, base_url, anchor):
    open_home(page, base_url)
    link = page.locator(f'a[href="{anchor}"]').first
    link.scroll_into_view_if_needed()
    link.click()
    page.wait_for_timeout(900)
    assert page.evaluate("location.hash") == anchor
    top = page.evaluate(f"document.querySelector('{anchor}').getBoundingClientRect().top")
    assert -5 <= top <= 200, f"{anchor} : cible a {top}px du haut (non visible ou masquee)"


def test_cta_hero_et_logo_retour_haut(page, base_url):
    open_home(page, base_url)
    page.click('.hero-actions a.btn-primary')
    page.wait_for_timeout(900)
    assert page.evaluate("location.hash") == "#contact"
    page.click("a.brand")
    page.wait_for_timeout(900)
    assert page.evaluate("window.scrollY") < 50


def test_lien_evitement_donne_le_focus_au_contenu(page, base_url):
    open_home(page, base_url)
    page.keyboard.press("Tab")
    assert page.evaluate("document.activeElement.classList.contains('skip')"), "le premier Tab doit atteindre le lien d'evitement"
    page.keyboard.press("Enter")
    page.wait_for_timeout(200)
    assert page.evaluate("document.activeElement.id") == "contenu"


def test_apparition_des_blocs_au_defilement(page, base_url):
    open_home(page, base_url)
    total = page.locator(".reveal").count()
    if total == 0:
        pytest.skip("aucun bloc .reveal")
    for _ in range(40):
        page.mouse.wheel(0, 600)
        page.wait_for_timeout(60)
    page.wait_for_timeout(1400)
    hidden = page.evaluate("[...document.querySelectorAll('.reveal')].filter(e => !e.classList.contains('in')).length")
    assert hidden == 0, f"{hidden}/{total} blocs .reveal restent invisibles apres defilement complet"
    page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(300)
    hidden = page.evaluate("[...document.querySelectorAll('.reveal')].filter(e => !e.classList.contains('in')).length")
    assert hidden == 0, "des blocs redeviennent invisibles en remontant"


def test_mouvement_reduit_affiche_tout(new_page, base_url):
    page = new_page(reduced_motion="reduce")
    open_home(page, base_url)
    page.wait_for_timeout(300)
    hidden = page.evaluate("[...document.querySelectorAll('.reveal')].filter(e => getComputedStyle(e).opacity === '0').length")
    assert hidden == 0


def mailto_parts(url):
    p = urlparse(url)
    q = parse_qs(p.query)
    return p.path, q.get("subject", [""])[0], q.get("body", [""])[0]


INVALID_EMPTY = ["", "   "]
INVALID_BAD = ["abc", "boutique", "http://localhost", "https://", "ftp://boutique.fr", "javascript:alert(1)"]
VALID = ["https://www.boutique.fr", "www.boutique.fr", "boutique.fr/produit?a=1", "http://boutique.fr", "xn--btique-dva.fr"]


@pytest.mark.parametrize("value", INVALID_EMPTY + INVALID_BAD)
def test_formulaire_refuse_adresse_invalide(page, base_url, value):
    open_home(page, base_url)
    page.fill("#boutique", value)
    page.click('#demande button[type="submit"]')
    page.wait_for_timeout(150)
    assert page.get_attribute("#boutique", "aria-invalid") == "true", f"{value!r} devrait etre refuse"
    err = page.locator("#boutique-erreur")
    assert err.is_visible()
    if value in INVALID_EMPTY:
        assert err.inner_text().startswith("Indiquez l’adresse de votre boutique")
    else:
        assert err.inner_text().startswith("Cette adresse ne semble pas valide")
    assert page.locator("#statut").inner_text() == ""
    assert page.evaluate("document.activeElement.id") == "boutique"
    assert not page.errors.mailto_requests
    # corriger la saisie efface l'erreur
    page.fill("#boutique", "https://www.boutique.fr")
    assert page.get_attribute("#boutique", "aria-invalid") is None
    assert err.is_hidden()
    page.errors.assert_clean("/")


@pytest.mark.parametrize("value", VALID)
def test_formulaire_accepte_adresse_valide_et_prepare_le_mailto(page, base_url, value):
    open_home(page, base_url)
    page.fill("#boutique", value)
    page.click('#demande button[type="submit"]')
    page.wait_for_timeout(400)
    assert page.get_attribute("#boutique", "aria-invalid") is None
    assert page.locator("#statut").inner_text() == "Votre messagerie s’ouvre avec la demande pré-remplie."
    assert len(page.errors.mailto_requests) == 1, page.errors.mailto_requests
    to, subject, body = mailto_parts(page.errors.mailto_requests[0])
    assert to == "nathan.bonelli@nexussaudit.fr"
    assert subject == "Comparatif gratuit (2 pages) : " + value
    assert f"comparatif gratuit de 2 pages pour ma boutique : {value}" in body
    assert "Concurrent direct" not in body
    assert page.url == base_url + "/"
    page.errors.assert_clean("/")


def test_formulaire_avec_tous_les_champs_facultatifs(page, base_url):
    open_home(page, base_url)
    page.fill("#boutique", " https://www.boutique.fr ")
    page.fill("#nom", "Marie Dupont")
    page.fill("#email", "marie@exemple.fr")
    page.fill("#concurrent", "https://www.concurrent.fr")
    page.locator("#boutique").press("Enter")
    page.wait_for_timeout(400)
    assert len(page.errors.mailto_requests) == 1
    to, subject, body = mailto_parts(page.errors.mailto_requests[0])
    assert subject == "Comparatif gratuit (2 pages) : https://www.boutique.fr"
    assert "Concurrent direct à comparer : https://www.concurrent.fr" in body
    assert "Marie Dupont" in body
    assert "E-mail : marie@exemple.fr" in body
    page.errors.assert_clean("/")


def test_formulaire_champs_et_labels(page, base_url):
    open_home(page, base_url)
    for fid in ["boutique", "nom", "email", "concurrent"]:
        assert page.locator(f'label[for="{fid}"]').count() == 1, f"label manquant pour {fid}"
    assert page.get_attribute("#boutique", "aria-required") == "true"
    assert page.get_attribute("#boutique", "aria-describedby") == "boutique-erreur"
    assert page.locator("#demande").get_attribute("action") is None, "le formulaire ne doit pas poster vers un serveur"
    assert "Rien n’est envoyé sans votre validation." in page.locator("#demande").inner_text()


def test_liens_mailto_directs(page, base_url):
    open_home(page, base_url)
    hrefs = page.eval_on_selector_all('a[href^="mailto:"]', "els => els.map(e => e.getAttribute('href'))")
    assert hrefs
    for h in hrefs:
        assert h.startswith("mailto:nathan.bonelli@nexussaudit.fr"), h
