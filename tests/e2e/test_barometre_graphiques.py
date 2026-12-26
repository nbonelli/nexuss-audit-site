"""Graphiques SVG du baromètre : aucun texte superposé, axes lisibles.

REGLE ABSOLUE DE NATHAN (25 decembre 2026) : a chaque mise a jour du site, on
rejoue les tests E2E. Si un test echoue, interdiction de modifier le test
automatiquement : diagnostiquer d'abord si le probleme vient du code ou du test ;
corriger le code si c'est un bug applicatif ; si c'est le test, expliquer le
probleme a Nathan et attendre sa validation avant de modifier le test.

Ajouté le 26 décembre 2026 après deux défauts vus par Nathan sur /barometre/ :
l'axe vertical de « Répartition des notes d'accessibilité » empilait une
graduation tous les 10 jusqu'à 590 (libellés illisibles), et le trait pointillé
de la moyenne traversait les noms de secteurs.
"""
import pytest

BARO_PAGES = ["/barometre/"] + [
    f"/barometre/{s}/"
    for s in (
        "beaute-cosmetiques",
        "bijoux-horlogerie",
        "chaussures-maroquinerie",
        "cuisine-arts-de-la-table",
        "enfant-puericulture",
        "epicerie-boissons",
        "jardin-animalerie",
        "loisirs-culture",
        "maison-deco",
        "mode-accessoires",
        "sport-outdoor",
        "vins-spiritueux",
    )
]
VIEWPORTS = [(1280, 900), (360, 780)]

INSPECT = """() => {
  const visible = (el) => el.getClientRects().length > 0 && getComputedStyle(el).visibility !== 'hidden';
  const out = [];
  for (const svg of document.querySelectorAll('svg')) {
    if (!visible(svg) || svg.closest('header, footer')) continue;
    const title = (svg.querySelector('title') || {}).textContent || '';
    const texts = [...svg.querySelectorAll('text')].filter(visible);
    const boxes = texts.map(t => ({t: t.textContent.trim(), r: t.getBoundingClientRect()}));
    const overlaps = [];
    for (let i = 0; i < boxes.length; i++) {
      for (let j = i + 1; j < boxes.length; j++) {
        const a = boxes[i].r, b = boxes[j].r;
        const ox = Math.min(a.right, b.right) - Math.max(a.left, b.left);
        const oy = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
        if (ox > 1 && oy > 1) overlaps.push([boxes[i].t, boxes[j].t, +ox.toFixed(1), +oy.toFixed(1)]);
      }
    }
    const sr = svg.getBoundingClientRect();
    const clipped = boxes.filter(({r}) => r.left < sr.left - 1 || r.right > sr.right + 1 || r.top < sr.top - 1 || r.bottom > sr.bottom + 1).map(({t}) => t);
    const dashed = [...svg.querySelectorAll('line[stroke-dasharray]')].filter(visible);
    const dashedCross = [];
    for (const line of dashed) {
      const lr = line.getBoundingClientRect();
      for (const {t, r} of boxes) {
        const ox = Math.min(r.right, lr.right + 1) - Math.max(r.left, lr.left - 1);
        const oy = Math.min(r.bottom, lr.bottom) - Math.max(r.top, lr.top);
        if (ox > 1 && oy > 1) dashedCross.push(t);
      }
    }
    out.push({
      title,
      texts: texts.length,
      overlaps,
      clipped,
      dashedCross,
      yTicks: svg.querySelectorAll('text.y-tick').length,
      yTickLabels: [...svg.querySelectorAll('text.y-tick')].map(t => t.textContent.trim()),
    });
  }
  return out;
}"""


def _inspect(browser, base_url, path, w, h):
    page = browser.new_page(viewport={"width": w, "height": h})
    try:
        page.goto(base_url + path, wait_until="load")
        page.evaluate("document.fonts.ready")
        return page.evaluate(INSPECT)
    finally:
        page.close()


@pytest.mark.parametrize("w,h", VIEWPORTS, ids=[f"{w}x{h}" for w, h in VIEWPORTS])
@pytest.mark.parametrize("path", BARO_PAGES)
def test_graphiques_svg_sans_texte_superpose(browser, base_url, path, w, h):
    charts = _inspect(browser, base_url, path, w, h)
    assert charts, f"{path} : aucun graphique SVG visible"
    for c in charts:
        where = f"{path} ({w}x{h}) « {c['title']} »"
        assert c["texts"] > 0, f"{where} : graphique sans texte"
        assert not c["overlaps"], f"{where} : textes superposés (> 1 px) : {c['overlaps'][:5]}"
        assert not c["clipped"], f"{where} : textes coupés par le bord du SVG : {c['clipped']}"
        assert not c["dashedCross"], f"{where} : trait pointillé sur du texte : {c['dashedCross']}"


@pytest.mark.parametrize("w,h", VIEWPORTS, ids=[f"{w}x{h}" for w, h in VIEWPORTS])
def test_repartition_notes_graduations_lisibles(browser, base_url, w, h):
    charts = _inspect(browser, base_url, "/barometre/", w, h)
    repartition = [c for c in charts if c["title"].startswith("Répartition des boutiques par tranche")]
    assert len(repartition) == 1, f"graphique de répartition introuvable ou en double : {[c['title'] for c in charts]}"
    ticks = repartition[0]["yTickLabels"]
    assert 2 <= len(ticks) <= 8, f"({w}x{h}) {len(ticks)} graduations verticales : {ticks}"
    assert ticks == ["0", "100", "200", "300", "400", "500", "600"], f"graduations inattendues : {ticks}"


@pytest.mark.parametrize("w,h", VIEWPORTS, ids=[f"{w}x{h}" for w, h in VIEWPORTS])
@pytest.mark.parametrize("path", BARO_PAGES[1:])
def test_pages_secteur_graduations_lisibles(browser, base_url, path, w, h):
    charts = _inspect(browser, base_url, path, w, h)
    for c in charts:
        assert c["yTicks"] <= 8, f"{path} ({w}x{h}) : {c['yTicks']} graduations verticales {c['yTickLabels']}"


@pytest.mark.parametrize("w,h", VIEWPORTS, ids=[f"{w}x{h}" for w, h in VIEWPORTS])
def test_scores_par_secteur_compacts_et_ecarts_affiches(browser, base_url, w, h):
    page = browser.new_page(viewport={"width": w, "height": h})
    try:
        page.goto(base_url + "/barometre/", wait_until="load")
        page.evaluate("document.fonts.ready")
        info = page.evaluate("""() => {
          const svg = [...document.querySelectorAll('svg')].find(s => s.getClientRects().length && (s.querySelector('title') || {}).textContent === 'Score moyen d’accessibilité par secteur');
          if (!svg) return null;
          const r = svg.getBoundingClientRect();
          return {
            h: r.height,
            scores: [...svg.querySelectorAll('text.sector-score')].map(t => t.textContent.trim()),
            deltas: [...svg.querySelectorAll('text.sector-delta')].map(t => t.textContent.trim()),
            ticks: [...svg.querySelectorAll('text.x-tick')].map(t => t.textContent.trim()),
          };
        }""")
        caption = page.locator("#secteurs + p + figure figcaption").inner_text()
    finally:
        page.close()
    assert info, "graphique des scores par secteur introuvable"
    # Avant refonte : 1239 px de haut en 1280 px de large, 743 px en 360 px.
    limit = 620 if w == 1280 else 560
    assert info["h"] <= limit, f"({w}x{h}) graphique trop haut : {info['h']:.0f} px > {limit} px"
    assert len(info["scores"]) == 12 and len(info["deltas"]) == 12, info
    assert info["deltas"][0] == "(+1,2)" and info["deltas"][-1] == "(\u22122,2)", info["deltas"]
    assert info["ticks"] == ["60", "62", "64", "66", "68", "70"], info["ticks"]
    assert "Échelle zoomée de 60 à 70/100" in caption and "66,4/100" in caption, caption
