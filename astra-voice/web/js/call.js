import { api, esc, pill, param, loadConfig, providerBanner } from "./common.js";
import { Voice, canRecognise, canSpeak } from "./voice.js";

const $ = (id) => document.getElementById(id);
const STEP_GROUP = {
  consent: "consent", dob: "identity", pan: "identity",
  confirm_name: "name", capture_name: "name", confirm_address: "address", capture_address: "address",
  ended: "done",
};
const ORDER = ["consent", "identity", "name", "address", "done"];
const TRY = {
  kn: ["ಹೌದು", "ಇಲ್ಲ, 21 MG Road, Hubli", "ಮನುಷ್ಯರ ಜೊತೆ ಮಾತಾಡಬೇಕು", "Hindi mein baat karo"],
  hi: ["हाँ जी", "नहीं, मेरा पता 21 MG Road है", "किसी इंसान से बात कराइए", "ಕನ್ನಡದಲ್ಲಿ ಮಾತಾಡಿ"],
  en: ["Yes", "No, it's 21 MG Road, Hubli", "Talk to a person", "Speak in Kannada"],
};

let customer = null, cfg = null, voice = null, callId = null;
let hungUp = false, typedOnly = false, typedResolve = null, startedAt = 0, tick = 0;

function setOrb(mode, label) {
  $("orb").className = `orb ${mode || ""}`;
  $("state").textContent = label;
}

function banner(html, kind = "warn") {
  $("banners").insertAdjacentHTML("beforeend", `<div class="banner ${kind}">${html}</div>`);
}

function setStep(step, pendingGroup) {
  const group = STEP_GROUP[step] || pendingGroup;
  const idx = ORDER.indexOf(group);
  document.querySelectorAll("#steps span").forEach((el) => {
    const i = ORDER.indexOf(el.dataset.s);
    el.className = i < idx || (group === "done" && i === idx) ? "done" : i === idx ? "now" : "";
  });
  return group;
}

function addBubble(who, html) {
  const div = document.createElement("div");
  div.className = `bubble ${who}`;
  div.innerHTML = html;
  $("chat").appendChild(div);
  $("chat").scrollTop = $("chat").scrollHeight;
  return div;
}

function agentBubble(reply) {
  const { say, lang } = reply;
  const showEn = lang !== "en" && say.en && say.en !== say.text;
  addBubble("agent", `<div class="meta">Astra · ${esc(lang)}</div><div>${esc(say.text)}</div>${showEn ? `<div class="en">EN: ${esc(say.en)}</div>` : ""}`);
}

function startTimer() {
  startedAt = Date.now();
  tick = setInterval(() => {
    const s = Math.floor((Date.now() - startedAt) / 1000);
    $("timer").textContent = `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;
  }, 500);
}

function typedAnswer() {
  return new Promise((resolve) => { typedResolve = resolve; });
}

async function getAnswer(reply) {
  $("interim").textContent = "";
  if (typedOnly) {
    setOrb("listening", "Waiting for typed answer…");
    return typedAnswer();
  }
  setOrb("listening", "Listening…");
  const typed = typedAnswer().then((r) => { voice.cancelListening(); return r; });
  const spoken = voice.listen(reply.lang, reply.locale, (t) => { $("interim").textContent = t; })
    .catch((err) => {
      const code = err.message;
      const why = {
        "not-allowed": "Microphone access was blocked. Allow the mic in the address bar and reload, or type answers below.",
        "network": "The browser speech service could not be reached (Chrome needs internet for speech recognition). Type answers below.",
        "audio-capture": "No microphone was found. Type answers below.",
        "language-not-supported": `This browser cannot recognise ${reply.locale}. Type answers below, or try Chrome.`,
        "unsupported": "This browser has no speech recognition. Use Chrome or Edge, or type answers below.",
      }[code] || `Speech recognition error (${esc(code)}). Type answers below.`;
      banner(why, "bad");
      typedOnly = true;
      setOrb("listening", "Waiting for typed answer…");
      return typed;
    });
  const result = await Promise.race([spoken, typed]);
  if (result.cancelled && !result.text) return typed; // cancelled because the user typed
  return result;
}

async function runCall(reply) {
  let group = "consent";
  while (true) {
    agentBubble(reply);
    group = setStep(reply.step, group);
    setOrb("speaking", "Astra is speaking…");
    await voice.speak(reply.say, reply.lang);
    if (reply.ended || hungUp) break;

    const ans = await getAnswer(reply);
    if (hungUp) break;
    const text = (ans.text || "").trim();
    const bubble = addBubble("customer", `<div class="meta">Customer</div><div>${text ? esc(text) : "<em>(silence)</em>"}</div>`);
    setOrb("thinking", "Understanding…");
    $("interim").textContent = "";
    try {
      reply = await api(`/calls/${callId}/turn`, {
        method: "POST",
        body: { text, confidence: ans.confidence ?? null, silence: !text },
      });
    } catch (e) {
      banner(`Server error: ${esc(e.message)}`, "bad");
      break;
    }
    if (reply.note) bubble.insertAdjacentHTML("beforeend", `<div class="note">→ ${esc(reply.note)}</div>`);
  }
  endUi(reply?.status);
}

function endUi(status) {
  clearInterval(tick);
  $("during").hidden = true;
  $("after").hidden = false;
  $("typed").disabled = $("send").disabled = true;
  $("recordLink").href = `/record.html?id=${encodeURIComponent(callId)}`;
  setOrb("", "Call ended");
  $("interim").innerHTML = status ? `Final status: ${pill(status)}` : "";
  setStep("ended");
}

async function start() {
  $("start").disabled = true;
  // Ask for the mic up front so permission problems show before the call starts.
  if (!typedOnly && navigator.mediaDevices?.getUserMedia) {
    try {
      const s = await navigator.mediaDevices.getUserMedia({ audio: true });
      s.getTracks().forEach((t) => t.stop());
    } catch {
      banner("Microphone access was blocked. The call will continue with typed answers. Allow the mic and reload to use voice.", "bad");
      typedOnly = true;
    }
  }
  const lang = $("lang").value;
  if (canSpeak && lang !== "en" && cfg.provider.active !== "sarvam" && !voice.hasNativeVoice(lang)) {
    banner(`This browser has no ${lang === "kn" ? "Kannada" : "Hindi"} voice installed, so Astra will speak romanised ${lang === "kn" ? "Kannada" : "Hindi"} with an Indian-English voice. Native-script captions are shown. Set <code>SARVAM_API_KEY</code> for a native voice.`, "info");
  }
  let reply;
  try {
    reply = await api("/calls", { method: "POST", body: { customer_id: customer.id, language: lang } });
  } catch (e) {
    banner(`Could not start the call: ${esc(e.message)}`, "bad");
    $("start").disabled = false;
    return;
  }
  callId = reply.call_id;
  voice.callId = callId;
  $("pre").hidden = true;
  $("during").hidden = false;
  $("typed").disabled = $("send").disabled = false;
  startTimer();
  runCall(reply);
}

function renderCheat() {
  const t = TRY[$("lang").value];
  $("cheatBody").innerHTML = `
    <dl class="kv">
      <dt>Date of birth</dt><dd>${esc(customer.date_of_birth)}</dd>
      <dt>PAN last 4</dt><dd>${esc(customer.pan_last4)}</dd>
      <dt>Name</dt><dd>${esc(customer.name)}</dd>
      <dt>Address</dt><dd>${esc(customer.address)}</dd>
    </dl>
    <p style="margin:10px 0 4px"><strong>Try saying:</strong></p>
    <ul style="margin:0;padding-left:18px">
      <li>Consent: “${esc(t[0])}”</li>
      <li>A wrong date of birth, to get the PAN fallback</li>
      <li>A correction at the address step: “${esc(t[1])}”</li>
      <li>Handoff at any time: “${esc(t[2])}”</li>
      <li>Switch language: “${esc(t[3])}”</li>
      <li>Silence for 6 s, twice in a row, ends the call as No answer</li>
    </ul>`;
}

$("start").addEventListener("click", start);
$("lang").addEventListener("change", renderCheat);
$("hangup").addEventListener("click", async () => {
  hungUp = true;
  voice.stopSpeaking();
  voice.cancelListening();
  typedResolve?.({ cancelled: true });
  try { const r = await api(`/calls/${callId}/hangup`, { method: "POST" }); endUi(r.status); } catch { endUi(); }
});
$("skip").addEventListener("click", () => voice.stopSpeaking());
$("typebox").addEventListener("submit", (e) => {
  e.preventDefault();
  const v = $("typed").value.trim();
  if (!v || !typedResolve) return;
  $("typed").value = "";
  const r = typedResolve;
  typedResolve = null;
  r({ text: v, confidence: null });
});

(async function init() {
  cfg = await loadConfig();
  providerBanner(cfg, $("banners"));
  voice = new Voice(cfg.provider.active);
  if (!canRecognise && cfg.provider.active !== "sarvam") {
    banner("This browser has no speech recognition (Firefox and some Safari versions). Use Chrome or Edge for the voice demo. You can still type answers.", "warn");
    typedOnly = true;
  }
  const id = param("customer");
  const all = await api("/customers").catch(() => []);
  customer = all.find((c) => c.id === id);
  if (!customer) {
    $("who").textContent = "Customer not found";
    $("start").disabled = true;
    return;
  }
  $("who").textContent = customer.name;
  $("num").textContent = customer.phone;
  $("avatar").textContent = customer.name.split(" ").map((w) => w[0]).join("").slice(0, 2);
  $("lang").value = customer.language;
  renderCheat();
})();
