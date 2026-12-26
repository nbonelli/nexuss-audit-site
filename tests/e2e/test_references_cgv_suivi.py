"""Suivi mensuel, CGV et références clients (26 déc. 2026)."""
from __future__ import annotations

import json


def test_references_section_hidden_when_empty(page, base_url):
    page.goto(base_url + "/")
    section = page.locator("#references")
    assert section.count() == 1
    assert not section.is_visible()
    assert page.locator("#references .ref-card").count() == 0
    src = page.request.get(base_url + "/references.js").text()
    assert "var NEXUSS_CLIENT_REFERENCES = [];" in src


def test_references_section_renders_when_populated(page, base_url):
    fake = ("var NEXUSS_CLIENT_REFERENCES = ["
            "{brand: 'Marque Test A', sector: 'Secteur A', quote: 'Témoignage A', author: 'A', role: 'Gérante'},"
            "{brand: 'Marque Test B', sector: 'Secteur B', quote: 'Témoignage B', author: 'B', role: 'Gérant'},"
            "{brand: 'Marque Test C', quote: 'Témoignage C'}];")

    def handler(route):
        body = route.fetch().text().replace("var NEXUSS_CLIENT_REFERENCES = [];", fake)
        route.fulfill(status=200, content_type="application/javascript", body=body)

    page.route("**/references.js", handler)
    page.set_viewport_size({"width": 360, "height": 800})
    page.goto(base_url + "/")
    section = page.locator("#references")
    assert section.is_visible()
    assert page.locator("#references .ref-card").count() == 3
    assert page.locator("#references .refs-controls").is_visible()
    assert page.locator("#refs-prev").get_attribute("aria-label") == "Témoignage précédent"
    page.locator("#refs-next").focus()
    page.keyboard.press("Enter")
    page.wait_for_timeout(600)
    assert page.locator("#refs-track").evaluate("el => el.scrollLeft") > 0
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")


def test_monthly_follow_up_and_single_cgv_page(page, base_url):
    page.goto(base_url + "/")
    follow = page.locator(".offer-follow")
    assert follow.is_visible()
    text = follow.inner_text()
    for needle in ("Suivi & Maintien en conformité continu", "350", "préavis d’un mois fin de mois civil", "3 heures par mois"):
        assert needle in text, needle
    for path in ("/cgv.html",):
        resp = page.goto(base_url + path)
        assert resp.status == 200, path
        body = page.locator("main").inner_text()
        for needle in ("350 € HT par mois", "3 500 € HT par an", "préavis d’un mois fin de mois civil", "1 560 €",
                       "2 340 €", "1 050 € HT", "Contrepartie Offre Pilote", "1 400 €", "D. 441-5",
                       "article 48 du Code de procédure civile", "L. 713-2"):
            assert needle in body, (path, needle)
        assert "\u2014" not in body
    assert page.request.get(base_url + "/cgv/").status == 404
    assert page.request.get(base_url + "/cgv/index.html").status == 404
    home = page.request.get(base_url + "/").text()
    assert 'href="cgv/"' not in home and 'href="cgv.html"' in home
