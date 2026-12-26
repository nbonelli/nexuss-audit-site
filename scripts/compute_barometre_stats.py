#!/usr/bin/env python3
"""Calcule les statistiques du Baromètre Accessibilité E-commerce FR 2026 (vagues 1 à 15).

Sources (lecture seule) :
- Vagues 1 à 15 : /workspace/nexuss-audit/studio/data/campaigns.json (clé active_prospects, 650 fiches)
- Vagues 12 à 15 : recoupées avec /workspace/nexuss-audit/campaign_2026_12_25_wave{12,13,14,15}/waveNN_selected.json
  (37, 60, 72 et 79 fiches).
Chaque fiche renvoie à son fichier de duel (détail des contrôles de la page d'accueil, mesurés sur mobile).

Règles :
- Dédoublonnage strict par domaine (minuscules, sans « www. »).
- Un relevé est écarté des calculs quand la page mesurée n'est pas la boutique :
  page de vérification anti-robot (« Verifying your connection ») ou page « JavaScript is disabled ».
- Regroupement en 12 secteurs à partir du libellé de secteur de la fiche ; quand un libellé de campagne
  mélange plusieurs activités, ou range une boutique hors de son activité, la boutique est rattachée
  à son activité réelle (table REAFFECTATIONS, par slug, jamais publié).

Sortie : scripts/barometre_stats.json (agrégats anonymes, aucun nom de marque).
Usage : python3 scripts/compute_barometre_stats.py [--check]
  --check : recalcule et compare au JSON enregistré, sans l'écrire.
"""
import json
import os
import statistics
import sys
from collections import Counter, OrderedDict
from decimal import Decimal, ROUND_HALF_UP
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_ROOT = os.environ.get("NEXUSS_DATA_ROOT", "/workspace/nexuss-audit")
CAMPAIGNS = os.path.join(DATA_ROOT, "studio/data/campaigns.json")
WAVES = OrderedDict([
    ("vague5", "campaign_2026_12_24_wave5"),
    ("vague6", "campaign_2026_12_24_wave6"),
    ("vague7", "campaign_2026_12_24_wave7"),
    ("vague8", "campaign_2026_12_24_wave8"),
])
OUT = os.path.join(HERE, "barometre_stats.json")

# Regroupement transparent des libellés de secteur en 12 groupes.
GROUPS = OrderedDict([
    ("mode-accessoires", {
        "label": "Mode & Accessoires",
        "sectors": ["Mode homme", "Mode féminine", "Prêt-à-porter féminin", "Maille & mode marine bretonne",
                    "Sous-vêtements & mode homme", "Mode marine & marinières", "Lingerie & maillots", "Mode",
                    "Bérets & chapellerie", "Chaussettes", "Chaussettes françaises", "Gants en cuir",
                    "Parapluies français", "Mode & prêt-à-porter", "Lunettes françaises",
                    "Optique et lunettes françaises", "Optique & lunetterie", "Bérets & accessoires", "Ceintures", "Chemises", "Chemises & mode homme", "Collants & chaussettes", "Costume sur mesure", "Lingerie", "Lunetterie", "Lunettes", "Maille", "Maillots de bain", "Mode femme", "Mode marine", "Parapluies", "Vêtements de travail"],
    }),
    ("chaussures-maroquinerie", {
        "label": "Chaussures, Maroquinerie & Bagagerie",
        "sectors": ["Mode & chaussures", "Chaussures françaises (souliers cousus)", "Chaussures françaises",
                    "Sneakers & chaussures", "Chaussures femme", "Chaussures & maroquinerie", "Bagagerie & sacs", "Bagagerie & valises", "Chaussons", "Chaussures", "Chaussures homme", "Maroquinerie", "Sacs & accessoires", "Sneakers"],
    }),
    ("bijoux-horlogerie", {
        "label": "Bijoux & Horlogerie",
        "sectors": ["Joaillerie française", "Joaillerie française en ligne", "Bijoux fantaisie", "Bijoux & joaillerie", "Bijouterie", "Bijoux", "Horlogerie", "Joaillerie", "Joaillerie & horlogerie"],
    }),
    ("beaute-cosmetiques", {
        "label": "Beauté & Cosmétiques",
        "sectors": ["Savonnerie & cosmétiques", "Savonnerie de Marseille", "Parfumerie de Grasse", "Cosmétiques bio",
                    "Cosmétique marine", "Cosmétiques naturels et soins à l'argile", "Parfumerie française",
                    "Argile et soins naturels", "Compléments alimentaires", "Nutrition & cosmétiques bio",
                    "Cosmétiques & parfumerie", "Aromathérapie", "Compléments sportifs", "Cosmétique", "Cosmétique bio", "Cosmétique institut", "Cosmétique naturelle", "Cosmétique solide", "Cosmétiques", "Cosmétiques naturels", "Dermocosmétique", "Parfum"],
    }),
    ("maison-deco", {
        "label": "Maison & Déco",
        "sectors": ["Mobilier & déco", "Luminaires design", "Linge de maison",
                    "Linge de maison et tissus d'ameublement", "Literie et matelas", "Mobilier et décoration design",
                    "Mobilier design", "Linge basque tissé en France", "Papier peint panoramique",
                    "Papiers peints & papiers dominotés", "Linge de maison & linge de table",
                    "Linge de lit & linge de maison", "Linge de maison haut de gamme",
                    "Parfumerie d'intérieur et bougies", "Literie & linge de maison", "Décoration & mobilier", "Cadeaux & art de vivre", "Cheminées", "Cheminées & poêles", "Linge basque", "Linge de maison en lin", "Linge de table", "Literie", "Luminaires", "Mobilier", "Papier peint", "Stores", "Tissus & papier peint", "Tissus d'ameublement", "Tissus enduits & linge de table", "Tissus provençaux"],
    }),
    ("cuisine-arts-de-la-table", {
        "label": "Cuisine & Arts de la table",
        "sectors": ["Poterie & céramique culinaire", "Céramique culinaire", "Coutellerie artisanale",
                    "Coutellerie française", "Coutellerie et couteaux de poche", "Ustensiles et articles de cuisine",
                    "Céramique et art de la table", "Cuisine & arts de la table", "Arts de la table", "Céramique", "Coutellerie", "Coutellerie & couverts", "Pianos de cuisson", "Porcelaine", "Ustensiles de cuisine", "Émaux & arts de la table"],
    }),
    ("epicerie-boissons", {
        "label": "Épicerie fine, Café & Douceurs",
        "sectors": ["Épicerie fine & boissons", "Haute chocolaterie", "Café de spécialité", "Thé & infusions",
                    "Épicerie fine", "Biscuiterie patrimoniale", "Confiserie artisanale",
                    "Saumon fumé et épicerie fine", "Biscuits et chocolats bretons", "Caviar",
                    "Café, thé, chocolat & douceurs", "Café, thé & épicerie fine", "Biscuits", "Biscuits & cadeaux gourmands", "Boulangerie", "Boulangerie & biscuits", "Café", "Chocolat", "Chocolaterie", "Confiserie", "Confitures & épicerie fine", "Conserves de la mer", "Foie gras", "Huile d'olive", "Huiles", "Miel", "Moutarde", "Moutardes & vinaigres", "Nougat & confiserie", "Pâtisserie", "Pâtisserie & thé", "Thé", "Thé & café", "Torréfacteur", "Épices"],
    }),
    ("vins-spiritueux", {
        "label": "Vins & Spiritueux",
        "sectors": ["Liqueurs et spiritueux", "Armagnac", "Calvados", "Liqueurs et spiritueux français",
                    "Liqueurs et crèmes de fruits", "Liqueurs et sirops", "Vins, spiritueux & bières",
                    "Vins & spiritueux", "Bière artisanale", "Champagne", "Cidre", "Cognac", "Eaux-de-vie", "Liqueurs", "Liqueurs & spiritueux", "Pastis", "Rhum", "Spiritueux artisanaux", "Vermouth & apéritifs", "Vin de Bandol", "Vin de Bordeaux", "Vin en ligne", "Vins", "Vins en ligne"],
    }),
    ("sport-outdoor", {
        "label": "Sport, Outdoor & Vélo",
        "sectors": ["Sport & outdoor", "Compression running et trail", "Nautisme et cirés marins",
                    "Trail running et montagne", "Plongée et chasse sous-marine", "Vélo & cycle", "Vélo électrique",
                    "Accessoires et bagagerie vélo", "Vélo & mobilité", "Accastillage", "Armes de chasse", "Chasse", "Chasse & pêche", "Compression sportive", "Matériel de pêche", "Outdoor", "Sports nautiques", "Surf & nautisme", "Trottinettes électriques", "Vélo en ligne", "Vélos", "Vélos cargo", "Vélos électriques"],
    }),
    ("enfant-puericulture", {
        "label": "Enfant & Puériculture",
        "sectors": ["Puériculture & jouets", "Puériculture (repas bébé)", "Jouets en bois",
                    "Jouets & jeux en bois pour enfants", "Puériculture & enfant", "Mobilier bébé", "Mode bébé & puériculture", "Peluches", "Puériculture", "Soins bébé"],
    }),
    ("jardin-animalerie", {
        "label": "Jardinage, Animalerie & Équitation",
        "sectors": ["Jardinage", "Pépinière et jardinage en ligne", "Graines et semences de jardin",
                    "Jardinage & outillage", "Animalerie & équitation", "Animalerie (alimentation naturelle)",
                    "Animalerie (croquettes sur mesure)", "Équipement du cavalier",
                    "Vêtements techniques d'équitation", "Animalerie", "Accessoires pour animaux", "Alimentation animale", "Fleurs", "Matériel piscine", "Rosiers & jardin", "Sellerie équitation", "Équitation"],
    }),
    ("loisirs-culture", {
        "label": "Loisirs créatifs, Jeux, Papeterie & Audio",
        "sectors": ["Fils à tricoter et loisirs créatifs", "Loisirs créatifs & jeux", "Papeterie & librairie",
                    "Musique, audio, photo & vinyles", "Audio", "Audio hi-fi", "Filtres photo", "Guitares", "Instruments à vent", "Jeux de société", "Musique", "Papeterie", "loisirs", "papeterie"],
    }),
])

# Libellés de campagne qui mélangent plusieurs activités : rattachement par boutique (slug -> groupe).
MIXED_LABELS = {"Audio, horlogerie & bagagerie"}
REAFFECTATIONS = {
    # libellé mixte « Audio, horlogerie & bagagerie »
    "atoll": "loisirs-culture", "davis-acoustics": "loisirs-culture", "focal": "loisirs-culture", "micromega": "loisirs-culture",
    "briston": "bijoux-horlogerie", "march-lab": "bijoux-horlogerie", "yema": "bijoux-horlogerie",
    "herbelin": "bijoux-horlogerie",
    "l-uniform": "chaussures-maroquinerie", "le-tanneur": "chaussures-maroquinerie", "mila-louise": "chaussures-maroquinerie",
    # libellé « Épicerie fine & boissons » : une maison de champagne et une distillerie de whisky
    "champagne-drappier": "vins-spiritueux", "rozelieures": "vins-spiritueux",
    # libellé « Sport & outdoor » : un sellier
    "devoucoux": "jardin-animalerie",
    # libellé « Décoration & mobilier » : des marques d'ustensiles et d'appareils de cuisine
    "baumalu": "cuisine-arts-de-la-table", "peugeot-saveurs": "cuisine-arts-de-la-table",
    "moulinex": "cuisine-arts-de-la-table", "thiers-issard": "cuisine-arts-de-la-table",
    "culinarion": "cuisine-arts-de-la-table",
}

CHECKS = OrderedDict([
    ("accessibility_declaration", "Aucun lien vers une déclaration d'accessibilité détecté"),
    ("interactive_names", "Au moins un bouton ou un lien sans intitulé accessible"),
    ("wcag_contrast", "Au moins un texte ou bouton sous le seuil de contraste WCAG AA"),
    ("img_alt", "Au moins une image sans alternative textuelle"),
    ("skip_link", "Aucun lien d'évitement (« Aller au contenu »)"),
    ("form_labels", "Au moins un champ de formulaire sans étiquette"),
    ("landmarks", "Au moins une zone repère manquante (main, nav, header, footer)"),
    ("heading_hierarchy", "Au moins un saut dans la hiérarchie des titres"),
    ("h1_count", "Aucun titre principal h1, ou plusieurs h1"),
    ("html_lang", "Langue de la page non déclarée (attribut lang)"),
])

BANDS = [("0-29", 0, 29), ("30-49", 30, 49), ("50-69", 50, 69), ("70-100", 70, 100)]


def r1(x):
    return float(Decimal(str(x)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def base_domain(host):
    """Domaine sans sous-domaine (eu.butet.fr -> butet.fr)."""
    return ".".join(host.split(".")[-2:])


def domain_of(url):
    if "://" not in url:
        url = "https://" + url
    host = urlparse(url).netloc.lower().split(":")[0]
    return host[4:] if host.startswith("www.") else host


def describe(values):
    if not values:
        return None
    return {
        "n": len(values),
        "moyenne": r1(statistics.mean(values)),
        "mediane": r1(statistics.median(values)),
        "min": min(values),
        "max": max(values),
    }


def bands(values):
    out = OrderedDict()
    for name, lo, hi in BANDS:
        out[name] = sum(1 for v in values if lo <= v <= hi)
    assert sum(out.values()) == len(values)
    return out


def defect(check):
    """Un contrôle compte comme défaut s'il n'est pas au statut pass."""
    return check is not None and check.get("status") != "pass"


def exclusion_reason(pr, checks):
    """Renvoie la raison d'exclusion si la page mesurée n'est pas la boutique, sinon None."""
    geo = {c["id"]: c for c in pr["pillars"]["geo"]["checks"]}
    title = str(geo.get("title", {}).get("value", ""))
    h1 = str(checks.get("h1_count", {}).get("value", ""))
    if "Verifying your connection" in title or "verified before" in h1:
        assert pr.get("http_status") == 429, pr.get("http_status")
        return "verification_anti_robot"
    if "JavaScript is disabled" in h1:
        return "javascript_desactive"
    assert pr.get("http_status") != 429, "429 sans page de vérification identifiée"
    return None


LATE_WAVES = OrderedDict([
    ("vague12", ("campaign_2026_12_25_wave12", 37)),
    ("vague13", ("campaign_2026_12_25_wave13", 60)),
    ("vague14", ("campaign_2026_12_25_wave14", 72)),
    ("vague15", ("campaign_2026_12_25_wave15", 79)),
])


def load_fiches():
    """Les 650 fiches des vagues 1 à 15, lues dans campaigns.json (active_prospects), recoupées avec
    les fichiers waveNN_selected.json des vagues 12 à 15."""
    fiches = []
    data = json.load(open(CAMPAIGNS, encoding="utf-8"))
    prospects = data["active_prospects"]
    assert len(prospects) == 650, len(prospects)
    for p in prospects:
        avant = p.get("duel_source_avant_option_a") or p["duel_source"]
        scores_avant = p.get("scores_avant_option_a") or p["scores"]
        fiches.append({"vague": p["wave"], "slug": p["slug"], "sector": p["sector"], "site": p["site"],
                       "duel": p["duel_source"], "duel_avant": avant,
                       "global": p["scores"]["prospect_global"],
                       "global_avant": scores_avant["prospect_global"],
                       "acc": p["scores"].get("prospect_accessibilite"),
                       "option_a": bool(p.get("option_a"))})
    by_slug = {f["slug"]: f for f in fiches}
    assert len(by_slug) == len(fiches), "slug en double dans campaigns.json"
    for vague, (folder, expected) in LATE_WAVES.items():
        selected = json.load(open(os.path.join(DATA_ROOT, folder, f"wave{vague[5:]}_selected.json"), encoding="utf-8"))
        assert len(selected) == expected, (folder, len(selected))
        in_campaign = {f["slug"] for f in fiches if f["vague"] == vague}
        assert in_campaign == {x["slug"] for x in selected}, vague
        for x in selected:
            f = by_slug[x["slug"]]
            assert os.path.basename(f["duel_avant"]) == x["duel_file"], (x["slug"], f["duel_avant"], x["duel_file"])
            assert domain_of(f["site"]) == domain_of(x["url"]), x["slug"]
            assert f["sector"] == x["sector"], x["slug"]
            assert f["global_avant"] == x["global_prospect"], x["slug"]
    return fiches


def compute():
    fiches = load_fiches()
    n_avant_dedoublonnage = len(fiches)

    # Dédoublonnage strict par domaine : on garde la première fiche rencontrée (ordre des vagues).
    seen = {}
    uniques = []
    doublons = []
    for fch in fiches:
        d = domain_of(fch["site"])
        if d in seen:
            doublons.append(d)
            continue
        seen[d] = fch["slug"]
        fch["domaine"] = d
        uniques.append(fch)

    sector_to_group = {}
    for gid, g in GROUPS.items():
        g["file"] = "barometre-" + gid + ".html"
        for s in g["sectors"]:
            assert s not in sector_to_group, s
            sector_to_group[s] = gid
    for slug, gid in REAFFECTATIONS.items():
        assert gid in GROUPS, gid

    rows = []
    used_overrides = set()
    for fch in uniques:
        if not fch["option_a"]:
            # Mesure du protocole d’audit NEXUSS impossible (site injoignable). On garde la fiche dans la base,
            # sans reprendre l'ancien relevé, pour ne pas mélanger deux méthodes.
            sector = fch["sector"]
            if fch["slug"] in REAFFECTATIONS:
                group = REAFFECTATIONS[fch["slug"]]
                used_overrides.add(fch["slug"])
            else:
                assert sector not in MIXED_LABELS, fch["slug"]
                assert sector in sector_to_group, sector
                group = sector_to_group[sector]
            rows.append({
                "vague": fch["vague"], "group": group, "sector": sector,
                "global": None, "acc": None,
                "exclu": "mesure_option_a_indisponible", "checks": {},
                "date": None,
                "comp_acc": None, "comp_global": None,
                "comp_blocked": True,
            })
            continue
        duel = json.load(open(os.path.join(DATA_ROOT, fch["duel"]), encoding="utf-8"))
        pr = duel["prospect"]
        assert pr["global_score"] == fch["global"], fch["slug"]
        acc = pr["pillars"]["accessibility"]["score"]
        if fch["acc"] is not None:
            assert acc == fch["acc"], fch["slug"]
        # Le domaine relevé peut être celui de la redirection (ex. treca.com -> treca-paris.com) :
        # on compare l'adresse demandée, qui correspond au site de la fiche.
        cands = {domain_of(pr.get("domain") or pr["url"]), domain_of(pr["url"])}
        assert any(base_domain(c) == base_domain(fch["domaine"]) for c in cands), \
            (fch["slug"], pr.get("domain"), pr["url"], fch["site"])
        checks = {c["id"]: c for c in pr["pillars"]["accessibility"]["checks"]}
        reason = exclusion_reason(pr, checks)
        cp = duel["competitor"]
        c_checks = {c["id"]: c for c in cp["pillars"]["accessibility"]["checks"]}
        c_geo = {c["id"]: c for c in cp["pillars"]["geo"]["checks"]}
        c_title = str(c_geo.get("title", {}).get("value", ""))
        c_h1 = str(c_checks.get("h1_count", {}).get("value", ""))
        comp_blocked = "Verifying your connection" in c_title or "verified before" in c_h1
        sector = fch["sector"]
        if fch["slug"] in REAFFECTATIONS:
            group = REAFFECTATIONS[fch["slug"]]
            used_overrides.add(fch["slug"])
            if sector not in MIXED_LABELS:
                assert sector in sector_to_group, sector
        else:
            assert sector not in MIXED_LABELS, fch["slug"]
            assert sector in sector_to_group, sector
            group = sector_to_group[sector]
        paris = pr["scanned_at_paris"][:10]  # jj/mm/aaaa
        rows.append({
            "vague": fch["vague"], "group": group, "sector": sector,
            "global": pr["global_score"], "acc": acc,
            "exclu": reason, "checks": checks,
            "date": paris[6:] + "-" + paris[3:5] + "-" + paris[:2],
            "comp_acc": cp["pillars"]["accessibility"]["score"], "comp_global": cp["global_score"],
            "comp_blocked": comp_blocked,
        })
    assert used_overrides == set(REAFFECTATIONS), set(REAFFECTATIONS) - used_overrides

    usable = [r for r in rows if not r["exclu"]]
    excluded = [r for r in rows if r["exclu"]]
    raisons = Counter(r["exclu"] for r in excluded)

    def block(sel):
        sel = [r for r in sel if r["acc"] is not None and r["global"] is not None]
        return {
            "n": len(sel),
            "accessibilite": describe([r["acc"] for r in sel]),
            "global": describe([r["global"] for r in sel]),
            "tranches_accessibilite": bands([r["acc"] for r in sel]),
            "tranches_global": bands([r["global"] for r in sel]),
            "accessibilite_sous_50": sum(1 for r in sel if r["acc"] < 50),
            "accessibilite_sous_70": sum(1 for r in sel if r["acc"] < 70),
            "accessibilite_sous_80": sum(1 for r in sel if r["acc"] < 80),
            "accessibilite_sous_90": sum(1 for r in sel if r["acc"] < 90),
        }

    def defects(sel):
        out = []
        for cid, label in CHECKS.items():
            measured = [r for r in sel if cid in r["checks"]]
            fails = sum(1 for r in measured if defect(r["checks"][cid]))
            st = Counter(r["checks"][cid]["status"] for r in measured)
            out.append({
                "id": cid, "label": label, "sites_en_defaut": fails, "sites_mesures": len(measured),
                "statuts": dict(st),
                "part_pct": r1(100 * fails / len(measured)) if measured else None,
            })
        out.sort(key=lambda d: (-d["sites_en_defaut"] / max(d["sites_mesures"], 1), d["id"]))
        return out

    sectors = []
    for gid, g in GROUPS.items():
        all_g = [r for r in rows if r["group"] == gid]
        use_g = [r for r in all_g if not r["exclu"]]
        labels = sorted({r["sector"] for r in all_g})
        sectors.append({
            "id": gid,
            "label": g["label"],
            "file": g["file"],
            "n_fiches": len(all_g),
            "n_ecartes": len(all_g) - len(use_g),
            "n": len(use_g),
            "libelles_source": labels,
            "stats": block(use_g),
            "stats_fiches": block(all_g),
            "defauts": defects(use_g),
        })
    assert sum(s["n_fiches"] for s in sectors) == len(rows)
    assert sum(s["n"] for s in sectors) == len(usable)

    par_vague = OrderedDict()
    for r in rows:
        v = par_vague.setdefault(r["vague"], {"fiches": 0, "exploitables": 0})
        v["fiches"] += 1
        v["exploitables"] += 0 if r["exclu"] else 1

    decl_all = sum(1 for r in rows if r["exclu"] != "mesure_option_a_indisponible" and defect(r["checks"].get("accessibility_declaration")))

    # Écart avec le concurrent direct : duels où la boutique ET le concurrent ont été mesurés sur leur vraie page.
    comparable = [r for r in usable if not r["comp_blocked"]]
    gaps = [r["comp_acc"] - r["acc"] for r in comparable]
    ggaps = [r["comp_global"] - r["global"] for r in comparable]
    ecart = OrderedDict([
        ("n_duels", len(comparable)),
        ("n_ecartes_concurrent_verification", len(usable) - len(comparable)),
        ("ecart_accessibilite_moyen", r1(statistics.mean(gaps))),
        ("ecart_accessibilite_median", r1(statistics.median(gaps))),
        ("ecart_accessibilite_min", min(gaps)),
        ("ecart_accessibilite_max", max(gaps)),
        ("boutiques_derriere_concurrent", sum(1 for g in gaps if g > 0)),
        ("boutiques_devant_concurrent", sum(1 for g in gaps if g < 0)),
        ("egalites", sum(1 for g in gaps if g == 0)),
        ("accessibilite_moyenne_concurrents", r1(statistics.mean(r["comp_acc"] for r in comparable))),
        ("accessibilite_moyenne_boutiques_memes_duels", r1(statistics.mean(r["acc"] for r in comparable))),
        ("ecart_global_moyen", r1(statistics.mean(ggaps))),
        ("ecart_global_median", r1(statistics.median(ggaps))),
    ])
    n_doublons_slug = len(fiches) - len({f["slug"] for f in fiches})
    dates = sorted(r["date"] for r in rows if r["date"])

    return OrderedDict([
        ("source", "studio/data/campaigns.json (active_prospects, vagues 1 à 15), duels du protocole d’audit NEXUSS dans option_a_reaudit/all/duels/, recoupé avec campaign_2026_12_25_wave{12,13,14,15}/waveNN_selected.json pour l'identité des fiches"),
        ("collecte", {"debut": dates[0], "fin": dates[-1], "libelle": "décembre 2026", "fuseau": "dates en heure de Paris"}),
        ("n_fiches_avant_dedoublonnage", n_avant_dedoublonnage),
        ("n_doublons_domaine", len(doublons)),
        ("n_doublons_slug", n_doublons_slug),
        ("n_fiches", len(rows)),
        ("n_ecartes_page_verification", raisons.get("verification_anti_robot", 0)),
        ("n_ecartes_javascript_desactive", raisons.get("javascript_desactive", 0)),
        ("n_ecartes", len(excluded)),
        ("n_exploitables", len(usable)),
        ("par_vague", par_vague),
        ("ensemble_fiches", block(rows)),
        ("ensemble_exploitable", block(usable)),
        ("declaration_absente_fiches", decl_all),
        ("ecart_concurrent_direct", ecart),
        ("secteurs", sectors),
        ("defauts", defects(usable)),
        ("regle_defaut", "Un contrôle compte comme défaut quand son statut n'est pas « pass » (fail ou warn)."),
        ("regle_exclusion", "Un relevé est écarté quand la page mesurée n'est pas la boutique : page de vérification anti-robot (HTTP 429, « Verifying your connection ») ou page « JavaScript is disabled »."),
    ])


def main():
    stats = compute()
    text = json.dumps(stats, ensure_ascii=False, indent=2) + "\n"
    if "--check" in sys.argv:
        old = open(OUT, encoding="utf-8").read()
        if old != text:
            print("ÉCART entre barometre_stats.json et le recalcul")
            sys.exit(1)
        print("barometre_stats.json identique au recalcul")
        return
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(text)
    e = stats["ensemble_exploitable"]
    print(f"fiches={stats['n_fiches']} doublons={stats['n_doublons_domaine']} écartées={stats['n_ecartes']} "
          f"(vérification={stats['n_ecartes_page_verification']}, js={stats['n_ecartes_javascript_desactive']}) exploitables={stats['n_exploitables']}")
    print("collecte", stats["collecte"])
    print("par vague", json.dumps(stats["par_vague"]))
    print("accessibilité exploitable:", e["accessibilite"], "global:", e["global"], "sous 50:", e["accessibilite_sous_50"])
    print("tranches accessibilité:", dict(e["tranches_accessibilite"]))
    print("fiches brutes accessibilité:", stats["ensemble_fiches"]["accessibilite"], "déclaration absente fiches:", stats["declaration_absente_fiches"])
    for s in stats["secteurs"]:
        a = s["stats"]["accessibilite"]
        print(f"  {s['label']}: fiches={s['n_fiches']} écartées={s['n_ecartes']} n={s['n']} moy={a['moyenne']} med={a['mediane']} min={a['min']} max={a['max']} sous50={s['stats']['accessibilite_sous_50']}")
    for d in stats["defauts"]:
        print(f"  {d['sites_en_defaut']}/{d['sites_mesures']} ({d['part_pct']} %) {d['label']}")


if __name__ == "__main__":
    main()
