/* Diagnostic dirigeant EAA : 100 % côté client, aucune donnée envoyée. */
(function () {
  "use strict";
  var form = document.getElementById("diag-form");
  if (!form) return;
  form.hidden = false;
  var steps = Array.prototype.slice.call(form.querySelectorAll(".diag-step"));
  var names = ["effectif", "ca", "b2c", "plateforme", "declaration"];
  var labels = {
    effectif: { q: "Effectif", lt10: "Moins de 10 salariés", mid: "10 à 249 salariés", ge250: "250 salariés et plus" },
    ca: { q: "Chiffre d’affaires annuel", lt2: "Moins de 2 M€", mid: "Entre 2 M€ et 50 M€", gt50: "Plus de 50 M€" },
    b2c: { q: "Vente en ligne aux particuliers (B2C)", oui: "Oui", non: "Non, uniquement B2B" },
    plateforme: { q: "Plateforme principale", shopify: "Shopify", prestashop: "PrestaShop", woocommerce: "WooCommerce", magento: "Magento ou Adobe Commerce", autre: "Sur-mesure ou autre" },
    declaration: { q: "Déclaration d’accessibilité et audit depuis juin 2025", oui: "Oui, tout est à jour", partiel: "Partiellement ou en cours", non: "Non, pas encore" }
  };
  var cur = 0;
  var prev = document.getElementById("diag-prev");
  var next = document.getElementById("diag-next");
  var prog = document.getElementById("diag-progress");
  var bar = document.getElementById("diag-bar");
  var result = document.getElementById("diag-result");
  var live = document.getElementById("diag-live");
  var answers = {};

  function value(name) {
    var el = form.querySelector('input[name="' + name + '"]:checked');
    return el ? el.value : null;
  }
  function show(i, focus) {
    cur = i;
    steps.forEach(function (s, k) { s.hidden = k !== i; });
    prev.hidden = i === 0;
    next.textContent = i === steps.length - 1 ? "Voir mon résultat" : "Question suivante";
    prog.textContent = "Question " + (i + 1) + " sur " + steps.length;
    bar.style.setProperty("--p", ((i + 1) / steps.length * 100) + "%");
    if (focus) steps[i].querySelector("legend").focus();
  }
  function announce(t) { live.textContent = t; }

  prev.addEventListener("click", function () { if (cur > 0) show(cur - 1, true); });

  form.addEventListener("submit", function (e) {
    e.preventDefault();
    var v = value(names[cur]);
    var err = document.getElementById("err-" + cur);
    if (!v) {
      err.hidden = false;
      var first = steps[cur].querySelector("input");
      first.focus();
      return;
    }
    err.hidden = true;
    answers[names[cur]] = v;
    if (cur < steps.length - 1) { show(cur + 1, true); announce("Question " + (cur + 1) + " sur " + steps.length); }
    else renderResult();
  });
  form.addEventListener("change", function (e) {
    if (e.target && e.target.type === "radio") document.getElementById("err-" + cur).hidden = true;
  });

  var P = {
    shopify: ["Les applications ajoutées au thème (avis, chat, pop-in, sélecteur de devise), qui introduisent souvent des boutons sans intitulé ou des fenêtres impossibles à fermer au clavier.", "Les sélecteurs de variantes (taille, couleur) et le panier latéral, à rendre utilisables au clavier et compréhensibles par un lecteur d’écran.", "L’information sur l’accessibilité, à publier et à lier depuis le pied de page, en décrivant l’état réel de la boutique."],
    prestashop: ["Le tunnel de commande : étiquettes de champs, messages d’erreur lisibles et étapes annoncées clairement.", "Les modules tiers de paiement, de livraison et d’avis, qui ajoutent leur propre code dans les pages.", "Les menus, filtres à facettes et le bandeau cookies, à rendre utilisables au clavier, puis l’information sur l’accessibilité en pied de page."],
    woocommerce: ["Les extensions et le constructeur de pages, qui créent souvent des titres dans le désordre et des boutons sans intitulé.", "Les formulaires de commande et de compte client : étiquettes liées, erreurs écrites près du champ.", "La vitesse mobile, à corriger en même temps que l’accessibilité, puis l’information sur l’accessibilité en pied de page."],
    magento: ["Les composants dynamiques du thème (mini-panier, filtres, fenêtres), souvent difficiles à utiliser au clavier.", "Le tunnel de commande en plusieurs étapes : champs, erreurs et changements d’étape annoncés.", "Les extensions de la marketplace et l’information sur l’accessibilité, à publier en pied de page."],
    autre: ["La navigation au clavier sur tout le parcours, de la page d’accueil au paiement.", "Les formulaires du panier, du compte client et du paiement : étiquettes, erreurs et focus visibles.", "Les contrastes, les textes alternatifs des images produit et l’information sur l’accessibilité en pied de page."]
  };
  var DECL = {
    oui: "Vous indiquez que votre déclaration et votre audit sont à jour. Le pré-audit vérifie que la déclaration décrit bien l’état réel de la boutique, parce qu’un écart entre les deux se constate facilement lors d’un contrôle.",
    partiel: "Vous indiquez une démarche en cours. Gardez une trace datée des corrections déjà faites, et vérifiez que la déclaration publiée décrit l’état réel de la boutique.",
    non: "Vous indiquez ne pas encore avoir publié de déclaration ni réalisé d’audit. C’est l’un des premiers points qu’un contrôle peut constater, et il se règle en même temps que les corrections."
  };

  function statut() {
    var a = answers;
    if (a.b2c === "non") return { k: "b2b", t: "En principe hors champ : vente uniquement B2B",
      d: "Les obligations d’accessibilité de la directive (UE) 2019/882 visent les services de commerce électronique fournis aux consommateurs. Si vous vendez uniquement à des professionnels, votre boutique n’entre en principe pas dans ce champ. Si une partie de vos ventes s’adresse aussi à des particuliers, l’obligation peut s’appliquer." };
    if (a.effectif === "lt10" && a.ca === "lt2") return { k: "exempte", t: "Exempté : microentreprise de moins de 10 salariés et de moins de 2 M€",
      d: "Les microentreprises de moins de 10 salariés et dont le chiffre d’affaires ou le total du bilan annuel ne dépasse pas 2 M€ sont exemptées des obligations d’accessibilité applicables aux services. Si votre effectif ou votre chiffre d’affaires dépasse ces seuils plus tard, l’obligation s’appliquera." };
    if (a.effectif === "ge250" || a.ca === "gt50") return { k: "grand", t: "Soumis aux obligations d’accessibilité et au contrôle de la DGCCRF (grande entreprise)",
      d: "Votre entreprise dépasse les seuils de la microentreprise. Les services de commerce électronique vendus aux particuliers doivent donc être accessibles depuis le 28 juin 2025, conformément à l’article L. 412-13 du Code de la consommation. En cas de manquement, l’article R. 451-4 du même code prévoit 7 500 € par infraction constatée pour une personne morale, et 15 000 € en récidive dans le délai d’un an. Dans un groupe de cette taille, la conformité concerne souvent plusieurs sites ou marques, à vérifier un par un." };
    return { k: "soumis", t: "Soumis aux obligations d’accessibilité et au contrôle de la DGCCRF",
      d: "Votre entreprise n’entre pas dans l’exemption des microentreprises, qui exige à la fois moins de 10 salariés et moins de 2 M€ de chiffre d’affaires ou de bilan. Les services de commerce électronique vendus aux particuliers doivent être accessibles depuis le 28 juin 2025, conformément à l’article L. 412-13 du Code de la consommation. En cas de manquement, l’article R. 451-4 du même code prévoit 7 500 € par infraction constatée pour une personne morale, et 15 000 € en récidive dans le délai d’un an." };
  }

  function risque(k) {
    if (k === "b2b" || k === "exempte") return "<p>Dans votre situation déclarée, les sanctions prévues pour les services de commerce électronique ne s’appliquent en principe pas. Une boutique accessible reste utile pour vos clients et pour votre référencement, et la situation peut changer si vous ouvrez la vente aux particuliers ou si vous dépassez les seuils.</p>";
    return "<p>L’article R. 451-4 du Code de la consommation prévoit, pour une personne morale, une amende de <strong>7 500 € par infraction constatée</strong>, portée à <strong>15 000 € en cas de récidive</strong>. Les amendes sont cumulatives par service et par obligation. La DGCCRF peut aussi imposer une mise en conformité dans un délai fixé, sous peine de pénalités journalières, et rendre la sanction publique.</p>";
  }

  function buildMailto() {
    var s = statut();
    var url = document.getElementById("res-url").value.trim() || "(à préciser)";
    var lines = ["Bonjour Nathan,", "", "Je souhaite recevoir mon pré-audit PDF personnalisé de 2 pages sous 24 h.", "", "Boutique : " + url, ""];
    names.forEach(function (n) { lines.push(labels[n].q + " : " + labels[n][answers[n]]); });
    lines.push("", "Statut indicatif : " + s.t, "", "Merci,");
    return "mailto:nathan.bonelli@nexussaudit.fr?subject=" + encodeURIComponent("Demande de pré-audit PDF (diagnostic accessibilité)") + "&body=" + encodeURIComponent(lines.join("\n"));
  }
  function refreshMail() { document.getElementById("res-mailto").href = buildMailto(); }

  function renderResult() {
    var s = statut();
    form.hidden = true;
    result.hidden = false;
    var box = document.getElementById("res-status");
    box.className = "result-status " + s.k;
    document.getElementById("res-titre").textContent = s.t;
    document.getElementById("res-statut-txt").textContent = s.d;
    document.getElementById("res-risque").innerHTML = risque(s.k);
    var ol = document.getElementById("res-prio");
    ol.innerHTML = "";
    P[answers.plateforme].forEach(function (t) { var li = document.createElement("li"); li.textContent = t; ol.appendChild(li); });
    document.getElementById("res-prio-titre").textContent = "Les 3 priorités typiques : " + labels.plateforme[answers.plateforme];
    document.getElementById("res-decl").textContent = DECL[answers.declaration];
    var tb = document.getElementById("res-recap");
    tb.innerHTML = "";
    names.forEach(function (n) {
      var tr = document.createElement("tr"), th = document.createElement("th"), td = document.createElement("td");
      th.scope = "row"; th.textContent = labels[n].q; td.textContent = labels[n][answers[n]];
      tr.appendChild(th); tr.appendChild(td); tb.appendChild(tr);
    });
    refreshMail();
    document.getElementById("res-titre").focus();
    announce("Résultat : " + s.t);
  }

  document.getElementById("res-url").addEventListener("input", refreshMail);
  document.getElementById("diag-restart").addEventListener("click", function () {
    result.hidden = true;
    form.hidden = false;
    show(0, true);
  });
  document.getElementById("res-copy").addEventListener("click", function () {
    var addr = "nathan.bonelli@nexussaudit.fr";
    var st = document.getElementById("res-copy-status");
    function fallback() {
      var ta = document.createElement("textarea");
      ta.value = addr; ta.setAttribute("readonly", ""); ta.style.position = "fixed"; ta.style.opacity = "0";
      document.body.appendChild(ta); ta.select();
      var ok = false;
      try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
      document.body.removeChild(ta);
      st.textContent = ok ? "Adresse e-mail copiée." : "Copie impossible : sélectionnez l’adresse affichée et copiez-la.";
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(addr).then(function () { st.textContent = "Adresse e-mail copiée."; }, fallback);
    } else fallback();
  });

  show(0, false);
})();
