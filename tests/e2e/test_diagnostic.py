"""
Simulateur / diagnostic accessibilite EAA (/diagnostic-eaa/) : tous les champs,
toutes les combinaisons de reponses, navigation, erreurs, resultat, e-mail.

REGLE ABSOLUE DE NATHAN (25 decembre 2026) : a chaque mise a jour du site, on
rejoue les tests E2E. Si un test echoue, interdiction de modifier le test
automatiquement : diagnostiquer d'abord si le probleme vient du code ou du test ;
corriger le code si c'est un bug applicatif ; si c'est le test, expliquer le
probleme a Nathan et attendre sa validation avant de modifier le test.
"""
import itertools
from urllib.parse import parse_qs, unquote, urlparse

import pytest

DIAG = "/diagnostic-eaa/"

OPTIONS = {
    "effectif": ["lt10", "mid", "ge250"],
    "ca": ["lt2", "mid", "gt50"],
    "b2c": ["oui", "non"],
    "plateforme": ["shopify", "prestashop", "woocommerce", "magento", "autre"],
    "declaration": ["oui", "partiel", "non"],
}
NAMES = list(OPTIONS)
LABELS = {
    "effectif": {"lt10": "Moins de 10 salariés", "mid": "10 à 249 salariés", "ge250": "250 salariés et plus"},
    "ca": {"lt2": "Moins de 2 M€", "mid": "Entre 2 M€ et 50 M€", "gt50": "Plus de 50 M€"},
    "b2c": {"oui": "Oui", "non": "Non, uniquement B2B"},
    "plateforme": {"shopify": "Shopify", "prestashop": "PrestaShop", "woocommerce": "WooCommerce", "magento": "Magento ou Adobe Commerce", "autre": "Sur-mesure ou autre"},
    "declaration": {"oui": "Oui, tout est à jour", "partiel": "Partiellement ou en cours", "non": "Non, pas encore"},
}
QUESTIONS = {
    "effectif": "Effectif",
    "ca": "Chiffre d’affaires annuel",
    "b2c": "Vente en ligne aux particuliers (B2C)",
    "plateforme": "Plateforme principale",
    "declaration": "Déclaration d’accessibilité et audit depuis juin 2025",
}
ALL_COMBOS = list(itertools.product(*OPTIONS.values()))


def expected_status(a):
    """Regle metier du diagnostic, reimplementee independamment du code du site."""
    if a["b2c"] == "non":
        return "b2b"
    if a["effectif"] == "lt10" and a["ca"] == "lt2":
        return "exempte"
    if a["effectif"] == "ge250" or a["ca"] == "gt50":
        return "grand"
    return "soumis"


STATUS_TITLE = {
    "b2b": "En principe hors champ : vente uniquement B2B",
    "exempte": "Exempté : microentreprise de moins de 10 salariés et de moins de 2 M€",
    "grand": "Soumis aux obligations d’accessibilité et au contrôle de la DGCCRF (grande entreprise)",
    "soumis": "Soumis aux obligations d’accessibilité et au contrôle de la DGCCRF",
}
DECL_SNIPPET = {
    "oui": "votre déclaration et votre audit sont à jour",
    "partiel": "une démarche en cours",
    "non": "ne pas encore avoir publié de déclaration",
}


def open_diag(page, base_url):
    resp = page.goto(base_url + DIAG, wait_until="load")
    assert resp.status == 200
    page.wait_for_selector("#diag-form", state="visible")


def current_step(page):
    return page.evaluate("[...document.querySelectorAll('.diag-step')].findIndex(s => !s.hidden)")


def choose(page, name, value):
    page.check(f'input[name="{name}"][value="{value}"]')


def answer_all(page, answers, stop_before_result=False):
    for i, n in enumerate(NAMES):
        assert current_step(page) == i
        choose(page, n, answers[n])
        if stop_before_result and i == len(NAMES) - 1:
            return
        page.click("#diag-next")


def combo_dict(combo):
    return dict(zip(NAMES, combo))


def test_etat_initial(page, base_url):
    open_diag(page, base_url)
    assert current_step(page) == 0
    assert page.locator("#diag-progress").inner_text() == "Question 1 sur 5"
    assert page.locator("#diag-prev").is_hidden()
    assert page.locator("#diag-next").inner_text() == "Question suivante"
    assert page.locator("#diag-result").is_hidden()
    assert page.locator(".diag-step").count() == 5
    for i in range(5):
        assert page.locator(f"#err-{i}").is_hidden()
    checked = page.locator('#diag-form input[type="radio"]:checked').count()
    assert checked == 0, "aucune reponse ne doit etre pre-cochee"
    for n, vals in OPTIONS.items():
        got = page.eval_on_selector_all(f'input[name="{n}"]', "els => els.map(e => e.value)")
        assert got == vals, f"{n} : options {got} != {vals}"
    page.errors.assert_clean(DIAG)


@pytest.mark.parametrize("step", range(5))
def test_erreur_si_aucune_reponse_a_chaque_etape(page, base_url, step):
    open_diag(page, base_url)
    answers = {"effectif": "mid", "ca": "mid", "b2c": "oui", "plateforme": "shopify", "declaration": "non"}
    for i in range(step):
        choose(page, NAMES[i], answers[NAMES[i]])
        page.click("#diag-next")
    assert current_step(page) == step
    page.click("#diag-next")
    assert current_step(page) == step, "on ne doit pas avancer sans reponse"
    err = page.locator(f"#err-{step}")
    assert err.is_visible()
    assert "Choisissez une réponse" in err.inner_text()
    assert page.evaluate("document.activeElement && document.activeElement.type") == "radio"
    # choisir une reponse efface l'erreur
    choose(page, NAMES[step], answers[NAMES[step]])
    assert err.is_hidden()
    page.click("#diag-next")
    if step < 4:
        assert current_step(page) == step + 1
    else:
        assert page.locator("#diag-result").is_visible()
    page.errors.assert_clean(DIAG)


def test_navigation_precedent_conserve_les_reponses(page, base_url):
    open_diag(page, base_url)
    choose(page, "effectif", "ge250")
    page.click("#diag-next")
    assert page.locator("#diag-progress").inner_text() == "Question 2 sur 5"
    assert page.locator("#diag-prev").is_visible()
    choose(page, "ca", "gt50")
    page.click("#diag-next")
    choose(page, "b2c", "oui")
    page.click("#diag-next")
    assert current_step(page) == 3
    for expected in [2, 1, 0]:
        page.click("#diag-prev")
        assert current_step(page) == expected
        assert page.evaluate("document.activeElement && document.activeElement.tagName") == "LEGEND"
    assert page.locator("#diag-prev").is_hidden()
    assert page.is_checked('input[name="effectif"][value="ge250"]')
    page.click("#diag-next")
    assert page.is_checked('input[name="ca"][value="gt50"]')
    page.click("#diag-next")
    assert current_step(page) == 2
    assert page.is_checked('input[name="b2c"][value="oui"]')
    # changer une reponse sans revenir en arriere : la nouvelle valeur doit compter
    choose(page, "b2c", "non")
    page.click("#diag-next")
    choose(page, "plateforme", "magento")
    page.click("#diag-next")
    assert page.locator("#diag-next").inner_text() == "Voir mon résultat"
    assert page.locator("#diag-progress").inner_text() == "Question 5 sur 5"
    choose(page, "declaration", "partiel")
    page.click("#diag-next")
    assert page.locator("#res-status").get_attribute("class").split()[-1] == "b2b"
    page.errors.assert_clean(DIAG)


def test_barre_de_progression(page, base_url):
    open_diag(page, base_url)
    answers = ["mid", "mid", "oui", "autre", "oui"]
    for i, (n, v) in enumerate(zip(NAMES, answers)):
        pct = page.evaluate("getComputedStyle(document.getElementById('diag-bar')).getPropertyValue('--p').trim()")
        assert pct == f"{(i + 1) / 5 * 100:g}%", f"etape {i} : progression {pct}"
        choose(page, n, v)
        if i < 4:
            page.click("#diag-next")
            live = page.locator("#diag-live").inner_text()
            assert live == f"Question {i + 2} sur 5", f"annonce lecteur d'ecran : {live!r}"


def test_clavier_uniquement(page, base_url):
    open_diag(page, base_url)
    for n in NAMES:
        page.focus(f'input[name="{n}"]')
        page.keyboard.press("Space")
        assert page.is_checked(f'input[name="{n}"]'), f"{n} : selection clavier impossible"
        page.focus("#diag-next")
        page.keyboard.press("Enter")
    assert page.locator("#diag-result").is_visible()
    assert page.evaluate("document.activeElement && document.activeElement.id") == "res-titre"
    page.errors.assert_clean(DIAG)


@pytest.mark.parametrize("combo", ALL_COMBOS, ids=["-".join(c) for c in ALL_COMBOS])
def test_toutes_les_combinaisons_de_reponses(page, base_url, combo):
    a = combo_dict(combo)
    open_diag(page, base_url)
    answer_all(page, a)
    assert page.locator("#diag-form").is_hidden()
    assert page.locator("#diag-result").is_visible()
    k = expected_status(a)
    classes = page.locator("#res-status").get_attribute("class").split()
    assert k in classes, f"{a} : statut affiche {classes}, attendu {k}"
    assert page.locator("#res-titre").inner_text().strip() == STATUS_TITLE[k]
    assert page.locator("#res-statut-txt").inner_text().strip()

    risque = page.locator("#res-risque").inner_text()
    if k in ("b2b", "exempte"):
        assert "ne s’appliquent en principe pas" in risque
    else:
        assert "7 500 € par infraction constatée" in risque
        assert "15 000 € en cas de récidive" in risque

    prio = page.locator("#res-prio li")
    assert prio.count() == 3, f"{a} : {prio.count()} priorites"
    assert LABELS["plateforme"][a["plateforme"]] in page.locator("#res-prio-titre").inner_text()
    assert DECL_SNIPPET[a["declaration"]] in page.locator("#res-decl").inner_text()

    rows = page.eval_on_selector_all("#res-recap tr", "els => els.map(tr => [tr.querySelector('th').textContent, tr.querySelector('td').textContent])")
    assert rows == [[QUESTIONS[n], LABELS[n][a[n]]] for n in NAMES], f"{a} : recap {rows}"

    text = page.locator("#diag-result").inner_text()
    for bad in ["NaN", "undefined", "null", "[object Object]"]:
        assert bad not in text, f"{a} : '{bad}' affiche dans le resultat"
    assert page.locator("#diag-live").inner_text().startswith("Résultat : ")
    href = page.locator("#res-mailto").get_attribute("href")
    assert href.startswith("mailto:nathan.bonelli@nexussaudit.fr?")
    body = parse_qs(urlparse(href).query)["body"][0]
    for n in NAMES:
        assert f"{QUESTIONS[n]} : {LABELS[n][a[n]]}" in body
    assert "Statut indicatif : " + STATUS_TITLE[k] in body
    page.errors.assert_clean(DIAG)


def _finish(page, base_url, plateforme="shopify"):
    open_diag(page, base_url)
    answer_all(page, {"effectif": "mid", "ca": "mid", "b2c": "oui", "plateforme": plateforme, "declaration": "non"})
    assert page.locator("#diag-result").is_visible()


def test_priorites_differentes_par_plateforme(page, base_url):
    seen = {}
    for pf in OPTIONS["plateforme"]:
        _finish(page, base_url, pf)
        seen[pf] = page.locator("#res-prio").inner_text()
    assert len(set(seen.values())) == len(seen), f"priorites identiques entre plateformes : {seen}"


def test_champ_url_met_a_jour_le_mailto(page, base_url):
    _finish(page, base_url)
    href = page.locator("#res-mailto").get_attribute("href")
    assert "Boutique : (à préciser)" in unquote(href)
    for value in ["https://www.ma-boutique.fr", "  boutique.fr/chemin?x=1&y=é  ", "<script>alert(1)</script>.fr"]:
        page.fill("#res-url", value)
        href = page.locator("#res-mailto").get_attribute("href")
        body = parse_qs(urlparse(href).query)["body"][0]
        assert f"Boutique : {value.strip()}" in body, f"{value!r} absent du mailto : {body}"
        assert href.startswith("mailto:nathan.bonelli@nexussaudit.fr?")
    page.fill("#res-url", "")
    assert "Boutique : (à préciser)" in unquote(page.locator("#res-mailto").get_attribute("href"))
    subject = parse_qs(urlparse(page.locator("#res-mailto").get_attribute("href")).query)["subject"][0]
    assert "pré-audit" in subject
    page.errors.assert_clean(DIAG)


def test_mailto_resultat_n_envoie_rien_et_ne_navigue_pas(page, base_url):
    _finish(page, base_url)
    before = page.url
    page.click("#res-mailto")
    page.wait_for_timeout(400)
    assert page.url == before
    assert page.locator("#diag-result").is_visible()
    page.errors.assert_clean(DIAG)


def test_copier_adresse_email(new_page, base_url):
    page = new_page()
    page.context.grant_permissions(["clipboard-read", "clipboard-write"], origin=base_url)
    _finish(page, base_url)
    page.click("#res-copy")
    page.wait_for_function("document.getElementById('res-copy-status').textContent.length > 0")
    assert page.locator("#res-copy-status").inner_text() == "Adresse e-mail copiée."
    assert page.evaluate("navigator.clipboard.readText()") == "nathan.bonelli@nexussaudit.fr"
    page.errors.assert_clean(DIAG)


def test_copier_adresse_email_sans_api_clipboard(new_page, base_url):
    page = new_page()
    page.add_init_script("Object.defineProperty(Navigator.prototype, 'clipboard', {get: () => undefined});")
    _finish(page, base_url)
    page.click("#res-copy")
    page.wait_for_function("document.getElementById('res-copy-status').textContent.length > 0")
    assert page.locator("#res-copy-status").inner_text() in (
        "Adresse e-mail copiée.",
        "Copie impossible : sélectionnez l’adresse affichée et copiez-la.",
    )
    assert page.locator("textarea").count() == 0, "le textarea temporaire doit etre retire"
    page.errors.assert_clean(DIAG)


def test_refaire_le_diagnostic(page, base_url):
    _finish(page, base_url, "woocommerce")
    page.click("#diag-restart")
    assert page.locator("#diag-result").is_hidden()
    assert page.locator("#diag-form").is_visible()
    assert current_step(page) == 0
    assert page.locator("#diag-progress").inner_text() == "Question 1 sur 5"
    # nouveau parcours avec d'autres reponses : le resultat doit refleter les nouvelles reponses
    answer_all(page, {"effectif": "lt10", "ca": "lt2", "b2c": "oui", "plateforme": "prestashop", "declaration": "oui"})
    assert "exempte" in page.locator("#res-status").get_attribute("class").split()
    assert "PrestaShop" in page.locator("#res-prio-titre").inner_text()
    rows = page.eval_on_selector_all("#res-recap tr", "els => els.map(tr => tr.querySelector('td').textContent)")
    assert rows[3] == "PrestaShop"
    page.errors.assert_clean(DIAG)


def test_sans_javascript_message_noscript(new_page, base_url):
    page = new_page(java_script_enabled=False)
    resp = page.goto(base_url + DIAG, wait_until="load")
    assert resp.status == 200
    assert page.locator("#diag-form").is_hidden()
    assert page.locator("noscript .noscript-note, .noscript-note").count() >= 1
    assert "JavaScript" in page.content()
    assert page.locator("h1").is_visible()


def test_aucune_donnee_envoyee_ni_stockee(page, base_url):
    requests = []
    page.on("request", lambda r: requests.append((r.method, r.url)))
    _finish(page, base_url)
    page.fill("#res-url", "https://www.confidentiel.fr")
    bad = [r for r in requests if r[0] != "GET" or not r[1].startswith(base_url)]
    assert not bad, f"requetes inattendues : {bad}"
    assert not any("confidentiel" in r[1] for r in requests)
    storage = page.evaluate("({ls: localStorage.length, ss: sessionStorage.length, cookie: document.cookie})")
    assert storage == {"ls": 0, "ss": 0, "cookie": ""}, f"stockage non vide : {storage}"


def test_faq_du_diagnostic(page, base_url):
    open_diag(page, base_url)
    faqs = page.locator(".faq details")
    assert faqs.count() >= 1
    for i in range(faqs.count()):
        d = faqs.nth(i)
        assert not d.evaluate("e => e.open")
        d.locator("summary").click()
        assert d.evaluate("e => e.open"), f"FAQ {i} ne s'ouvre pas"
        assert d.locator("p").first.is_visible()
        d.locator("summary").click()
        assert not d.evaluate("e => e.open"), f"FAQ {i} ne se ferme pas"
    page.errors.assert_clean(DIAG)
