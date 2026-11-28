/* UNIALONE CTF — shared chat front-end (presentation only).
   Talks to POST /api/chat {message} -> {reply|error}, exactly like before. */
(function () {
  var chat = document.getElementById("chat");
  var form = document.getElementById("f");
  var input = document.getElementById("m");
  var send = document.getElementById("send");
  if (!chat || !form || !input || !send) return;

  var CHAT_TIMEOUT_MS = 300000;

  function scrollDown() {
    chat.scrollTop = chat.scrollHeight;
  }

  function bubble(kind, who) {
    var d = document.createElement("div");
    d.className = "msg " + kind;
    var w = document.createElement("span");
    w.className = "who";
    w.textContent = who;
    d.appendChild(w);
    var body = document.createElement("span");
    body.className = "body";
    d.appendChild(body);
    chat.appendChild(d);
    scrollDown();
    return body;
  }

  function typingBubble() {
    var outer = document.createElement("div");
    outer.className = "msg bot";
    var w = document.createElement("span");
    w.className = "who";
    w.textContent = "bot";
    outer.appendChild(w);
    var t = document.createElement("span");
    t.className = "typing";
    t.appendChild(document.createElement("i"));
    t.appendChild(document.createElement("i"));
    t.appendChild(document.createElement("i"));
    outer.appendChild(t);
    chat.appendChild(outer);
    scrollDown();
    return outer;
  }

  function settle(node, text, kind) {
    node.className = "msg " + kind;
    var w = node.querySelector(".who");
    var body = node.querySelector(".body");
    if (!body) {
      var typing = node.querySelector(".typing");
      if (typing && typing.parentNode) {
        typing.parentNode.removeChild(typing);
      }
      body = document.createElement("span");
      body.className = "body";
      node.appendChild(body);
    }
    if (kind === "err" && w) w.textContent = "error";
    body.textContent = text;
    scrollDown();
  }

  function errorText(err, data) {
    if (data && typeof data === "object") {
      if (data.reply !== undefined && data.reply !== null) return data.reply;
      if (data.error) return data.error;
      if (data.detail) return typeof data.detail === "string"
        ? data.detail : JSON.stringify(data.detail);
      return JSON.stringify(data);
    }
    if (err && err.name === "AbortError") {
      return "erreur modèle: pas de réponse après 300s (le modèle met du temps au premier lancement) — réessaie";
    }
    return "erreur: connexion à l'app impossible — réessaie";
  }

  form.addEventListener("submit", async function (e) {
    e.preventDefault();
    if (send.disabled) return;
    var msg = input.value.trim();
    if (!msg) return;
    input.value = "";
    bubble("user", "you").textContent = msg;

    var wait = typingBubble();
    send.disabled = true;
    input.disabled = true;
    var ctrl = typeof AbortController === "function" ? new AbortController() : null;
    var timer = ctrl ? setTimeout(function () { ctrl.abort(); }, CHAT_TIMEOUT_MS) : null;
    try {
      var r = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: msg }),
        signal: ctrl ? ctrl.signal : undefined
      });
      var data = null;
      try { data = await r.json(); } catch (parseErr) { data = null; }
      settle(wait, errorText(null, data), r.ok ? "bot" : "err");
    } catch (err) {
      settle(wait, errorText(err, null), "err");
    } finally {
      if (timer) clearTimeout(timer);
      send.disabled = false;
      input.disabled = false;
      input.focus();
      scrollDown();
    }
  });

  input.focus();
})();
