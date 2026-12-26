/* Références clients « Ils nous font confiance ».
   Pour ajouter un client, compléter la liste ci-dessous, par exemple :
   { brand: "Nom de la marque", logoUrl: "assets/clients/marque.svg", sector: "Secteur",
     quote: "Témoignage validé par le client", author: "Prénom Nom", role: "Fonction",
     resultBeforeAfter: "Score mobile : 62/100 avant, 91/100 après" }
   Tant que la liste est vide, la section reste masquée et rien n'est affiché. */
(function () {
  "use strict";
  var NEXUSS_CLIENT_REFERENCES = [];

  var section = document.getElementById("references");
  if (!section) return;
  var items = NEXUSS_CLIENT_REFERENCES.filter(function (r) { return r && r.brand && r.quote; });
  if (!items.length) {
    section.hidden = true;
    return;
  }

  var track = document.getElementById("refs-track");
  var controls = section.querySelector(".refs-controls");
  var prev = document.getElementById("refs-prev");
  var next = document.getElementById("refs-next");

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text) n.textContent = text;
    return n;
  }

  items.forEach(function (r, i) {
    var li = el("li", "ref-card");
    li.setAttribute("role", "group");
    li.setAttribute("aria-roledescription", "témoignage");
    li.setAttribute("aria-label", (i + 1) + " sur " + items.length);
    if (r.logoUrl) {
      var img = el("img", "ref-logo");
      img.src = r.logoUrl;
      img.alt = "Logo " + r.brand;
      img.loading = "lazy";
      img.width = 140;
      img.height = 48;
      li.appendChild(img);
    }
    var head = el("p", "ref-brand", r.brand);
    if (r.sector) head.appendChild(el("span", "ref-sector", r.sector));
    li.appendChild(head);
    var fig = el("figure", "ref-quote");
    var bq = el("blockquote");
    bq.appendChild(el("p", "", r.quote));
    fig.appendChild(bq);
    var who = [r.author, r.role].filter(Boolean).join(", ");
    if (who) fig.appendChild(el("figcaption", "", who));
    li.appendChild(fig);
    if (r.resultBeforeAfter) li.appendChild(el("p", "ref-result", r.resultBeforeAfter));
    track.appendChild(li);
  });

  section.hidden = false;

  if (items.length > 1) {
    controls.hidden = false;
    var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    var scrollByCard = function (dir) {
      var card = track.querySelector(".ref-card");
      var step = card ? card.getBoundingClientRect().width + 16 : track.clientWidth;
      track.scrollBy({ left: dir * step, behavior: reduce ? "auto" : "smooth" });
    };
    prev.addEventListener("click", function () { scrollByCard(-1); });
    next.addEventListener("click", function () { scrollByCard(1); });
    track.addEventListener("keydown", function (ev) {
      if (ev.key === "ArrowRight") { ev.preventDefault(); scrollByCard(1); }
      if (ev.key === "ArrowLeft") { ev.preventDefault(); scrollByCard(-1); }
    });
  }
})();
