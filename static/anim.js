/* SAHABOT — interactions : reveal au scroll, ripple, confettis, humeur, compteurs */
(function () {
  "use strict";

  /* ---------- 1) apparition en cascade des cartes (au chargement + au scroll) ---------- */
  var cards = document.querySelectorAll(".card, .mode-tile, .report-grid");
  cards.forEach(function (el, i) {
    el.classList.add("reveal");
    el.style.transitionDelay = Math.min(i * 70, 420) + "ms";
  });
  if ("IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) { en.target.classList.add("in"); io.unobserve(en.target); }
      });
    }, { threshold: 0.08 });
    cards.forEach(function (el) { io.observe(el); });
  } else {
    cards.forEach(function (el) { el.classList.add("in"); });
  }

  /* ---------- 2) ripple sur les boutons / tuiles / micro ---------- */
  document.addEventListener("click", function (e) {
    var btn = e.target.closest(".btn, .mode-tile, .mic");
    if (!btn) return;
    var r = btn.getBoundingClientRect();
    var d = Math.max(r.width, r.height);
    var s = document.createElement("span");
    s.className = "ripple";
    s.style.width = s.style.height = d + "px";
    s.style.left = (e.clientX - r.left - d / 2) + "px";
    s.style.top = (e.clientY - r.top - d / 2) + "px";
    btn.appendChild(s);
    setTimeout(function () { s.remove(); }, 650);
  });

  /* ---------- 3) confettis bleu/rose quand tout va bien ---------- */
  function confetti(n) {
    var emojis = ["💙", "🌸", "✨", "🩵", "💗"];
    for (var i = 0; i < (n || 26); i++) {
      var c = document.createElement("span");
      c.className = "confetti";
      c.textContent = emojis[i % emojis.length];
      c.style.left = (Math.random() * 100) + "vw";
      c.style.animationDuration = (2.2 + Math.random() * 1.8) + "s";
      c.style.animationDelay = (Math.random() * 0.5) + "s";
      c.style.fontSize = (0.9 + Math.random() * 1.1) + "rem";
      document.body.appendChild(c);
      (function (el) { setTimeout(function () { el.remove(); }, 5000); })(c);
    }
  }
  if (document.querySelector(".ok-box")) confetti();

  /* ---------- 4) Saha "pense" pendant que la reponse arrive ---------- */
  var chatHead = document.querySelector(".chat-head");
  var chatLog = document.getElementById("chat");
  if (chatHead && chatLog) {
    new MutationObserver(function () {
      chatHead.classList.toggle("saha-thinking", !!chatLog.querySelector(".typing"));
    }).observe(chatLog, { childList: true, subtree: true });
  }

  /* ---------- 5) mood slider -> emoji vivant ---------- */
  var MOODS = { 1: "😔", 2: "🙁", 3: "😐", 4: "🙂", 5: "😊" };
  document.querySelectorAll('input[type=range]').forEach(function (sl) {
    var b = sl.parentElement.querySelector("b");
    if (!b) return;
    var emoji = document.createElement("span");
    emoji.style.cssText = "font-size:1.5rem;display:inline-block;margin-inline-start:8px;transition:transform .18s";
    b.parentNode.insertBefore(emoji, b.nextSibling);
    function upd() {
      var v = parseInt(sl.value, 10);
      b.textContent = v;                       // chiffre (remplace le handler inline)
      if (sl.name === "mood" && MOODS[v]) {    // emoji vivant : seulement l'humeur
        emoji.textContent = MOODS[v];
        emoji.style.transform = "scale(1.35)";
        setTimeout(function () { emoji.style.transform = "scale(1)"; }, 190);
      }
    }
    sl.addEventListener("input", upd);
    upd();
  });

  /* ---------- 6) compteurs medecin (stats) : montee en douceur ---------- */
  document.querySelectorAll(".stat b").forEach(function (el) {
    var target = parseInt(el.textContent, 10);
    if (isNaN(target)) return;
    var cur = 0, step = Math.max(1, Math.round(target / 24));
    var t = setInterval(function () {
      cur += step;
      if (cur >= target) { cur = target; clearInterval(t); }
      el.textContent = cur;
    }, 40);
  });

  /* ---------- 7) scroll doux pour les ancres ---------- */
  document.querySelectorAll('a[href^="#"]').forEach(function (a) {
    a.addEventListener("click", function (e) {
      var t = document.querySelector(a.getAttribute("href"));
      if (t) { e.preventDefault(); t.scrollIntoView({ behavior: "smooth" }); }
    });
  });
})();
