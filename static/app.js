/* SAHABOT Clinical — chat + voix (ASR/TTT navigateur via Web Speech API) */
(function () {
  const chatEl = document.getElementById("chat");
  const form = document.getElementById("chat-form");
  const input = document.getElementById("text");
  const mic = document.getElementById("mic");
  const hint = document.getElementById("voice-hint");
  const chooser = document.getElementById("mode-chooser");
  const chooseText = document.getElementById("choose-text");
  const chooseAudio = document.getElementById("choose-audio");
  const modeLabel = document.getElementById("mode-label");
  const L = window.SAHABOT_LANG || "darija";
  const MODE = window.SAHABOT_MODE || "text";

  const MODE_LABELS = {
    text: {fr: "Mode écrit", darija: "طريقة الكتابة", ar: "وضع الكتابة"},
    audio_messages: {fr: "Messages vocaux", darija: "رسائل صوتية", ar: "رسائل صوتية"},
    call: {fr: "Appel vocal", darija: "مكالمة صوتية", ar: "مكالمة"},
  };
  if (modeLabel) modeLabel.textContent = "· " + (MODE_LABELS[MODE] || {}).fr;

  const VOICE_LANG = L === "fr" ? "fr-FR" : "ar-SA";

  // ---------- TTS ----------
  let replyOn = (MODE === "call") || (MODE === "audio_messages");
  function speak(text) {
    if (!("speechSynthesis" in window)) { hint.textContent = "⚠ TTS indisponible"; return; }
    try { speechSynthesis.cancel(); } catch (e) {}
    const u = new SpeechSynthesisUtterance(text);
    u.lang = VOICE_LANG; u.rate = 0.95;
    speechSynthesis.speak(u);
  }

  // ---------- ASR ----------
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  let recog = null, recording = false;
  if (SR) {
    recog = new SR();
    recog.lang = VOICE_LANG; recog.interimResults = true; recog.continuous = false;
    recog.onresult = (ev) => {
      let txt = "";
      for (const res of ev.results) txt += res[0].transcript;
      input.value = txt;
    };
    recog.onend = () => {
      if (recording) { recording = false; mic.classList.remove("rec"); if (input.value.trim()) form.requestSubmit(); }
    };
  } else if (hint) {
    hint.textContent = "⚠ Reconnaissance vocale non supportee par ce navigateur (Chrome conseille) — utilisez l'ecriture.";
    if (mic) mic.style.display = "none";
  }

  if (mic) mic.addEventListener("click", (e) => {
    e.preventDefault();
    if (!recog) return;
    if (recording) { recog.stop(); return; }
    recording = true; mic.classList.add("rec");
    input.value = "";
    try { recog.start(); } catch (err) { recording = false; mic.classList.remove("rec"); }
  });

  // ---------- render ----------
  function bubble(text, who, crisis) {
    const div = document.createElement("div");
    div.className = "bubble " + who + (crisis ? " crisis" : "");
    div.textContent = text;
    return div;
  }

  function sessionExpired() {
    const err = document.createElement("div");
    err.className = "bubble bot";
    err.textContent = L === "fr" ? "La session a expire \u2014 reconnecte-toi :"
      : (L === "ar" ? "\u0627\u0644\u0648\u0642\u062a \u062f\u064a\u0627\u0644 \u0627\u0644\u062f\u062e\u0648\u0644 \u0633\u0627\u0644\u0627 \u2014 \u0639\u0627\u0648\u062f \u062f\u062e\u0644 :"
      : "\u0627\u0644\u0648\u0642\u062a \u062f\u064a\u0627\u0644 \u0627\u0644\u062f\u062e\u0648\u0644 \u0633\u0644\u0627 \u2014 \u0639\u0627\u0648\u062f \u062f\u062e\u0644 :");
    const a = document.createElement("a");
    a.href = "/login"; a.className = "btn small btn-sky";
    a.style.marginLeft = "8px";
    a.textContent = L === "fr" ? "Se connecter" : (L === "ar" ? "\u062f\u062e\u0648\u0644" : "\u062f\u062e\u0648\u0644");
    err.appendChild(document.createElement("br")); err.appendChild(a);
    chatEl.appendChild(err); chatEl.scrollTop = chatEl.scrollHeight;
  }

  function send(text) {
    if (!text.trim()) return;
    chatEl.appendChild(bubble(text, "user"));
    if (MODE === "audio_messages") {
      const note = document.createElement("span");
      note.className = "audio-note"; note.textContent = "🎵 0:0" + (3 + (text.length % 6));
      chatEl.lastChild.appendChild(note);
    }
    const typing = document.createElement("div");
    typing.className = "bubble bot typing"; typing.innerHTML = "<i></i><i></i><i></i>";
    chatEl.appendChild(typing); chatEl.scrollTop = chatEl.scrollHeight;
    fetch("/api/chat", {method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({text: text})})
      .then(r => {
        if (r.status === 401) { sessionExpired(); throw {silent: true}; }
        if (!r.ok) throw new Error("http " + r.status);
        return r.json();
      })
      .then(out => {
        typing.remove();
        if (out.error) { chatEl.appendChild(bubble("Erreur — réessayez", "bot")); return; }
        chatEl.appendChild(bubble(out.reply || "...", "bot", out.crisis));
        if (replyOn && out.speak) speak(out.speak);
        else if (out.phase !== "briefed") chooser.style.display = "flex";
        chatEl.scrollTop = chatEl.scrollHeight;
      })
      .catch(e => {
        if (e && e.silent) return;
        typing.remove();
        // message + bouton reessayer : jamais de cul-de-sac pendant une demo
        const err = document.createElement("div");
        err.className = "bubble bot";
        err.textContent = L === "fr" ? "Erreur reseau — reenvoyer :"
          : (L === "ar" ? "حدث خطأ في الاتصال — جرب من جديد:" : "صار مشكل فالاتصال — عاود صيفط:");
        const btn = document.createElement("button");
        btn.className = "btn small btn-sky";
        btn.textContent = L === "fr" ? "↻ Reenvoyer" : (L === "ar" ? "↻ اعد الارسال" : "↻ عاود صيفط");
        btn.onclick = () => { err.remove(); send(text); };
        err.appendChild(document.createElement("br"));
        err.appendChild(btn);
        input.value = "";
        chatEl.appendChild(err); chatEl.scrollTop = chatEl.scrollHeight;
      });
    input.value = "";
  }

  if (form) form.addEventListener("submit", (e) => { e.preventDefault(); send(input.value); });

  // reponse par texte ou audio ?
  if (chooseText) chooseText.addEventListener("click", () => { replyOn = false; chooser.style.display = "none"; input.focus(); });
  if (chooseAudio) chooseAudio.addEventListener("click", () => {
    replyOn = true; chooser.style.display = "none";
    const last = [...chatEl.querySelectorAll(".bubble.bot")].pop();
    if (last) speak(last.textContent);
  });

  // message d'accueil local (gratuit, hors API)
  if (chatEl && !chatEl.children.length) {
    const greet = {fr: "Ahlan ! ana Saha, hna bach nsma3 lik. Kifach nti/nta daba ?",
      darija: "أهلاً! أنا سها، هنا باش نسمع ليك. كيفاش راك/رادي دابا؟",
      ar: "أهلاً! أنا سها، هنا لِكي أسألك. كيف حالك الآن؟"}[L];
    chatEl.appendChild(bubble(greet, "bot"));
  }
})();
