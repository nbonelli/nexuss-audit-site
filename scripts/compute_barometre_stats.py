#!/usr/bin/env python3
"""Calcule les statistiques du Baromètre Accessibilité E-commerce FR 2026.

Source unique : /workspace/nexuss-audit/studio/data/campaigns.json (clé active_prospects,
122 PME françaises) et les fichiers de duel référencés par chaque fiche (détail des
contrôles d'accessibilité de la page d'accueil, mesurés sur mobile).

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

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
CAMPAIGNS = os.environ.get("CAMPAIGNS_JSON", "/workspace/nexuss-audit/studio/data/campaigns.json")
DATA_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(CAMPAIGNS)))  # /workspace/nexuss-audit
OUT = os.path.join(HERE, "barometre_stats.json")

# Regroupement transparent des libellés de secteur de campaigns.json en 6 groupes.
GROUPS = OrderedDict([
    ("mode-accessoires", {
        "label": "Mode & Accessoires",
        "file": "barometre-mode-accessoires.html",
        "sectors": ["Mode homme", "Mode féminine", "Prêt-à-porter féminin", "Mode & chaussures",
                    "Chaussures françaises (souliers cousus)", "Chaussures françaises", "Chaussettes françaises",
                    "Gants en cuir", "Parapluies français", "Joaillerie française", "Sneakers & chaussures",
                    "Chaussures femme", "Maille & mode marine bretonne", "Sous-vêtements & mode homme",
                    "Mode marine & marinières", "Lingerie & maillots", "Mode", "Bérets & chapellerie",
                    "Chaussettes", "Joaillerie française en ligne", "Bijoux fantaisie", "Lunettes françaises",
                    "Optique et lunettes françaises", "Optique & lunetterie"],
    }),
    ("beaute-cosmetiques", {
        "label": "Beauté & Cosmétiques",
        "file": "barometre-beaute-cosmetiques.html",
        "sectors": ["Savonnerie & cosmétiques", "Savonnerie de Marseille", "Parfumerie de Grasse", "Cosmétiques bio",
                    "Cosmétique marine", "Cosmétiques naturels et soins à l'argile", "Parfumerie française",
                    "Argile et soins naturels", "Compléments alimentaires"],
    }),
    ("maison-deco", {
        "label": "Maison & Déco",
        "file": "barometre-maison-deco.html",
        "sectors": ["Mobilier & déco", "Luminaires design", "Linge de maison",
                    "Linge de maison et tissus d'ameublement", "Literie et matelas", "Mobilier et décoration design",
                    "Linge basque tissé en France", "Papier peint panoramique", "Papiers peints & papiers dominotés",
                    "Linge de maison & linge de table", "Linge de lit & linge de maison",
                    "Linge de maison haut de gamme", "Poterie & céramique culinaire", "Céramique culinaire",
                    "Mobilier design", "Coutellerie artisanale", "Coutellerie française",
                    "Coutellerie et couteaux de poche", "Ustensiles et articles de cuisine",
                    "Céramique et art de la table", "Cuisine & arts de la table",
                    "Parfumerie d'intérieur et bougies"],
    }),
    ("epicerie-boissons", {
        "label": "Épicerie fine & Boissons",
        "file": "barometre-epicerie-boissons.html",
        "sectors": ["Épicerie fine & boissons", "Haute chocolaterie", "Café de spécialité", "Thé & infusions",
                    "Épicerie fine", "Biscuiterie patrimoniale", "Confiserie artisanale", "Liqueurs et spiritueux",
                    "Armagnac", "Calvados", "Saumon fumé et épicerie fine", "Biscuits et chocolats bretons",
                    "Liqueurs et spiritueux français", "Liqueurs et crèmes de fruits", "Caviar", "Liqueurs et sirops"],
    }),
    ("sport-outdoor", {
        "label": "Sport & Outdoor",
        "file": "barometre-sport-outdoor.html",
        "sectors": ["Sport & outdoor", "Vélo & cycle", "Vélo électrique", "Compression running et trail",
                    "Nautisme et cirés marins", "Trail running et montagne", "Plongée et chasse sous-marine",
                    "Accessoires et bagagerie vélo"],
    }),
    ("enfant-puericulture", {
        "label": "Enfant, Puériculture & Autres",
        "file": "barometre-enfant-puericulture.html",
        "sectors": ["Puériculture & jouets", "Puériculture (repas bébé)", "Jouets en bois",
                    "Jouets & jeux en bois pour enfants", "Animalerie & équitation",
                    "Animalerie (alimentation naturelle)", "Animalerie (croquettes sur mesure)",
                    "Équipement du cavalier", "Vêtements techniques d'équitation", "Jardinage",
                    "Pépinière et jardinage en ligne", "Graines et semences de jardin",
                    "Fils à tricoter et loisirs créatifs"],
    }),
])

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


def compute():
    data = json.load(open(CAMPAIGNS, encoding="utf-8"))
    prospects = data["active_prospects"]
    assert len(prospects) == 122, len(prospects)

    sector_to_group = {}
    for gid, g in GROUPS.items():
        for s in g["sectors"]:
            assert s not in sector_to_group, s
            sector_to_group[s] = gid

    rows = []
    for p in prospects:
        duel_path = os.path.join(DATA_ROOT, p["duel_source"])
        duel = json.load(open(duel_path, encoding="utf-8"))
        pr = duel["prospect"]
        assert pr["global_score"] == p["scores"]["prospect_global"], p["slug"]
        assert pr["pillars"]["accessibility"]["score"] == p["scores"]["prospect_accessibilite"], p["slug"]
        checks = {c["id"]: c for c in pr["pillars"]["accessibility"]["checks"]}
        # Page de vérification anti-robot servie à la place de la boutique (HTTP 429).
        interstitial = pr.get("http_status") == 429
        if interstitial:
            h1 = checks["h1_count"].get("value", "")
            assert "verified before" in h1, p["slug"]
        sector = p["sector"]
        assert sector in sector_to_group, sector
        rows.append({
            "group": sector_to_group[sector],
            "global": p["scores"]["prospect_global"],
            "acc": p["scores"]["prospect_accessibilite"],
            "interstitial": interstitial,
            "checks": checks,
            "date": pr["scanned_at_utc"][:10],
        })

    usable = [r for r in rows if not r["interstitial"]]
    excluded = [r for r in rows if r["interstitial"]]

    def block(sel):
        return {
            "n": len(sel),
            "accessibilite": describe([r["acc"] for r in sel]),
            "global": describe([r["global"] for r in sel]),
            "tranches_accessibilite": bands([r["acc"] for r in sel]),
            "tranches_global": bands([r["global"] for r in sel]),
            "accessibilite_sous_50": sum(1 for r in sel if r["acc"] < 50),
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
        use_g = [r for r in all_g if not r["interstitial"]]
        sectors.append({
            "id": gid,
            "label": g["label"],
            "file": g["file"],
            "n_fiches": len(all_g),
            "n_ecartes": len(all_g) - len(use_g),
            "n": len(use_g),
            "libelles_source": sorted(Counter(s for s in g["sectors"]).keys()),
            "stats": block(use_g),
            "stats_fiches": block(all_g),
            "defauts": defects(use_g),
        })
    assert sum(s["n_fiches"] for s in sectors) == 122
    assert sum(s["n"] for s in sectors) == len(usable)

    decl_122 = sum(1 for r in rows if defect(r["checks"].get("accessibility_declaration")))

    return OrderedDict([
        ("source", "studio/data/campaigns.json, clé active_prospects, et fichiers de duel associés"),
        ("collecte", {"debut": min(r["date"] for r in rows), "fin": max(r["date"] for r in rows), "libelle": "décembre 2026"}),
        ("n_fiches", len(rows)),
        ("n_ecartes_page_verification", len(excluded)),
        ("n_exploitables", len(usable)),
        ("ensemble_122_fiches", block(rows)),
        ("ensemble_exploitable", block(usable)),
        ("declaration_absente_122_fiches", decl_122),
        ("secteurs", sectors),
        ("defauts", defects(usable)),
        ("regle_defaut", "Un contrôle compte comme défaut quand son statut n'est pas « pass » (fail ou warn)."),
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
    print(f"fiches={stats['n_fiches']} écartées={stats['n_ecartes_page_verification']} exploitables={stats['n_exploitables']}")
    print("accessibilité exploitable:", e["accessibilite"], "global:", e["global"])
    print("tranches accessibilité:", dict(e["tranches_accessibilite"]))
    for s in stats["secteurs"]:
        a = s["stats"]["accessibilite"]
        print(f"  {s['label']}: fiches={s['n_fiches']} n={s['n']} moy={a['moyenne']} med={a['mediane']} min={a['min']} max={a['max']}")
    for d in stats["defauts"]:
        print(f"  {d['sites_en_defaut']}/{d['sites_mesures']} {d['label']}")


if __name__ == "__main__":
    main()
