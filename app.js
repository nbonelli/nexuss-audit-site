/* NEXUSS vitrine : interactions légères, sans dépendance. */
(function () {
  "use strict";
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var $ = function (id) { return document.getElementById(id); };

  /* Relevé avant / après */
  var sheet = $("releve");
  if (sheet) {
    var buttons = sheet.querySelectorAll(".switch button");
    var bars = sheet.querySelectorAll(".bar i");
    var setState = function (state) {
      sheet.dataset.state = state;
      buttons.forEach(function (b) { b.setAttribute("aria-pressed", String(b.dataset.view === state)); });
      bars.forEach(function (bar) {
        var v = state === "avant" ? bar.dataset.avant : bar.dataset.apres;
        bar.style.transform = "scaleX(" + (Number(v) / 100) + ")";
      });
    };
    buttons.forEach(function (b) {
      b.addEventListener("click", function () {
        setState(sheet.dataset.state === b.dataset.view ? "comparer" : b.dataset.view);
      });
    });
    setState("apres");
  }

  /* Benchmark : une barre par score global, axe de 40 à 100 */
  var strip = $("strip");
  if (strip) {
    var scores = [50, 51, 52, 52, 52, 52, 54, 55, 55, 55, 56, 56, 56, 56, 57, 57, 57, 57, 57, 57, 57, 58, 58, 58, 58, 58, 59, 59, 59, 59, 59, 59, 59, 59, 59, 60, 60, 60, 60, 60, 60, 60, 60, 60, 60, 60, 61, 61, 61, 61, 61, 61, 61, 61, 61, 61, 62, 62, 62, 62, 62, 62, 62, 62, 62, 62, 62, 62, 62, 62, 62, 62, 63, 63, 63, 63, 63, 63, 63, 63, 63, 63, 63, 63, 63, 63, 63, 63, 63, 63, 63, 63, 63, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 65, 65, 65, 65, 65, 65, 65, 65, 65, 65, 65, 65, 65, 65, 65, 65, 65, 65, 65, 65, 65, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 69, 69, 69, 69, 69, 69, 69, 69, 69, 69, 69, 69, 69, 69, 69, 69, 69, 69, 69, 69, 69, 69, 69, 69, 69, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 71, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 72, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 73, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 74, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 75, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 76, 77, 77, 77, 77, 77, 77, 77, 77, 77, 77, 77, 77, 77, 77, 77, 77, 77, 77, 77, 77, 77, 77, 77, 77, 77, 77, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 78, 79, 79, 79, 79, 79, 79, 79, 79, 79, 79, 79, 79, 79, 79, 79, 79, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 81, 81, 81, 81, 81, 82, 82, 82, 82, 82, 82, 83, 83, 84, 84, 85, 86];
    var pos = function (s) { return ((s - 40) / 60) * 100; };
    var counts = {};
    scores.forEach(function (s) { counts[s] = (counts[s] || 0) + 1; });
    var keys = Object.keys(counts).map(Number).sort(function (a, b) { return a - b; });
    var maxCount = Math.max.apply(null, keys.map(function (k) { return counts[k]; }));
    var tbody = $("bench-tbody");
    if (tbody) {
      keys.forEach(function (s) {
        var tr = document.createElement("tr");
        var th = document.createElement("th"); th.scope = "row"; th.textContent = String(s);
        var td = document.createElement("td"); td.textContent = String(counts[s]);
        tr.appendChild(th); tr.appendChild(td); tbody.appendChild(tr);
      });
    }
    var plot = strip.parentElement;
    keys.forEach(function (s) {
      var d = document.createElement("span");
      d.className = "dot bar-col";
      d.style.setProperty("--x", pos(s) + "%");
      d.style.setProperty("--h", Math.max(4, Math.round(counts[s] / maxCount * 140)) + "px");
      d.classList.add(s < 60 ? "low" : s < 85 ? "mid" : "ok");
      d.title = s + "/100 : " + counts[s] + (counts[s] > 1 ? " boutiques" : " boutique");
      plot.appendChild(d);
    });
  }

  /* Filtres des sources */
  var filters = document.querySelectorAll(".filters button");
  filters.forEach(function (btn) {
    btn.addEventListener("click", function () {
      filters.forEach(function (b) { b.setAttribute("aria-pressed", String(b === btn)); });
      var f = btn.dataset.filter;
      var shown = 0;
      document.querySelectorAll("#liste-sources li").forEach(function (li) {
        li.hidden = !(f === "all" || li.dataset.cat === f);
        if (!li.hidden) shown++;
      });
      var live = $("filtre-statut");
      if (live) live.textContent = shown + (shown > 1 ? " sources affichées" : " source affichée") + (f === "all" ? "" : " pour le thème " + btn.textContent.trim()) + ".";
      /* Un filtre change la hauteur de page : on revérifie les blocs à révéler. */
      window.dispatchEvent(new Event("resize"));
    });
  });

  /* Lien d’évitement : le focus arrive réellement dans le contenu principal */
  var skip = document.querySelector(".skip");
  var main = $("contenu");
  if (skip && main) {
    skip.addEventListener("click", function () {
      window.setTimeout(function () { main.focus({ preventScroll: true }); }, 0);
    });
  }

  /* Demande de comparatif : mailto pré-rempli */
  var form = $("demande");
  if (form) {
    $("boutique").addEventListener("input", function () {
      if (this.getAttribute("aria-invalid") === "true" && this.value.trim()) {
        this.removeAttribute("aria-invalid");
        var err = $("boutique-erreur"); if (err) { err.textContent = ""; err.hidden = true; }
      }
    });
    form.addEventListener("submit", function (ev) {
      ev.preventDefault();
      var shop = $("boutique").value.trim();
      var status = $("statut");
      var field = $("boutique"), err = $("boutique-erreur");
      var invalid = !shop;
      if (!invalid) {
        try { var u = new URL(/^https?:\/\//i.test(shop) ? shop : "https://" + shop); invalid = !/\./.test(u.hostname); } catch (e) { invalid = true; }
      }
      if (invalid) {
        var msg = !shop ? "Indiquez l’adresse de votre boutique, par exemple https://www.votre-boutique.fr." : "Cette adresse ne semble pas valide. Exemple attendu : https://www.votre-boutique.fr.";
        field.setAttribute("aria-invalid", "true");
        if (err) { err.textContent = msg; err.hidden = false; }
        status.textContent = "";
        field.focus();
        return;
      }
      field.removeAttribute("aria-invalid");
      if (err) { err.textContent = ""; err.hidden = true; }
      var lines = ["Bonjour,", "", "Je souhaite recevoir le comparatif gratuit de 2 pages pour ma boutique : " + shop];
      if ($("concurrent").value.trim()) lines.push("Concurrent direct à comparer : " + $("concurrent").value.trim());
      if ($("nom").value.trim()) lines.push("", $("nom").value.trim());
      if ($("email").value.trim()) lines.push("E-mail : " + $("email").value.trim());
      var href = "mailto:nathan.bonelli@nexussaudit.fr?subject=" + encodeURIComponent("Comparatif gratuit (2 pages) : " + shop) + "&body=" + encodeURIComponent(lines.join("\n"));
      status.textContent = "Votre messagerie s’ouvre avec la demande pré-remplie.";
      window.location.href = href;
    });
  }

  /* Apparition discrète des blocs, une seule fois.
     On mémorise le point le plus bas atteint par le défilement : un bloc déjà
     traversé (même lors d'un saut rapide ou d'un retour en haut) reste visible. */
  var reveals = Array.prototype.slice.call(document.querySelectorAll(".reveal"));
  if (!reduce && reveals.length) {
    var maxBottom = 0;
    var pending = false;
    var revealPassed = function () {
      pending = false;
      var y = window.scrollY || window.pageYOffset || 0;
      var bottom = y + (window.innerHeight || document.documentElement.clientHeight);
      if (bottom > maxBottom) maxBottom = bottom;
      reveals = reveals.filter(function (el) {
        if (el.classList.contains("in")) return false;
        var top = el.getBoundingClientRect().top + y;
        if (top < maxBottom) { el.classList.add("in"); return false; }
        return true;
      });
    };
    var schedule = function () {
      if (pending) return;
      pending = true;
      window.requestAnimationFrame(revealPassed);
    };
    revealPassed();
    window.addEventListener("scroll", schedule, { passive: true });
    window.addEventListener("resize", schedule);
    window.addEventListener("load", schedule);
    /* Filet de sécurité : si le défilement ne déclenche rien, on revérifie. */
    window.setTimeout(revealPassed, 1200);
  } else {
    reveals.forEach(function (el) { el.classList.add("in"); });
  }
})();
