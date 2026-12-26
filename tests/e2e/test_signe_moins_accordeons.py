"""
Anti-regression : signe moins des accordeons (FAQ et sources) de l'accueil.

Le 26 decembre 2026, styles.css contenait content:"\\\\2212" (antislash double) :
le navigateur affichait le texte litteral "\\2212" a droite des questions ouvertes
au lieu du signe moins U+2212. Ces tests bloquent le retour de ce defaut.

REGLE ABSOLUE DE NATHAN (25 decembre 2026) : a chaque mise a jour du site, on
rejoue les tests E2E. Si un test echoue, interdiction de modifier le test
automatiquement : diagnostiquer d'abord si le probleme vient du code ou du test ;
corriger le code si c'est un bug applicatif ; si c'est le test, expliquer le
probleme a Nathan et attendre sa validation avant de modifier le test.
"""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SKIP_DIRS = {".git", "node_modules", ".venv", ".venv-e2e"}

# content:"\\2212" ou content:'\\2212' : deux antislashs avant un code hexadecimal.
DOUBLE_ESCAPED = re.compile(r"""content\s*:\s*["']\\\\[0-9a-fA-F]""")


def css_files():
    return sorted(
        p for p in ROOT.rglob("*.css")
        if not (set(p.relative_to(ROOT).parts[:-1]) & SKIP_DIRS)
    )


def test_aucun_css_avec_echappement_unicode_double():
    files = css_files()
    assert files, "aucun fichier .css trouve dans le depot"
    problems = []
    for f in files:
        text = f.read_text(encoding="utf-8")
        for m in DOUBLE_ESCAPED.finditer(text):
            line = text.count("\n", 0, m.start()) + 1
            problems.append(f"{f.relative_to(ROOT)}:{line} : {m.group(0)}")
    assert not problems, "echappement CSS double (le navigateur affiche le code litteral) : " + " | ".join(problems)


def after_content(summary):
    return summary.evaluate("e => getComputedStyle(e, '::after').content")


@pytest.mark.parametrize("selector", [".faq details", ".sources details"])
@pytest.mark.parametrize("width", [1280, 360])
def test_signe_moins_accordeon_ouvert(new_page, base_url, selector, width):
    page = new_page(width=width, height=900)
    resp = page.goto(base_url + "/", wait_until="load")
    assert resp.status == 200
    details = page.locator(selector).first
    summary = details.locator("summary").first
    summary.scroll_into_view_if_needed()

    assert not details.evaluate("e => e.open")
    assert after_content(summary) == '"+"', f"{selector} ferme : attendu '+'"

    summary.click()
    assert details.evaluate("e => e.open"), f"{selector} ne s'ouvre pas au clic"
    content = after_content(summary)
    assert "2212" not in content, f"{selector} ouvert : code litteral affiche ({content!r})"
    assert content == '"\u2212"', f"{selector} ouvert : attendu le signe moins U+2212, obtenu {content!r}"

    summary.click()
    assert not details.evaluate("e => e.open")
    assert after_content(summary) == '"+"', f"{selector} referme : attendu '+'"
