// Voice I/O. Demo mode uses the browser Web Speech API (no key); Sarvam mode uses
// the server proxy (/api/tts, /api/stt) and falls back to the browser on any error.

const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
export const canRecognise = Boolean(SR);
export const canSpeak = "speechSynthesis" in window;

const NO_SPEECH_MS = 6000;   // silence before we say "couldn't hear you"
const MAX_ANSWER_MS = 15000; // hard cap on one answer

export class Voice {
  constructor(provider = "demo") {
    this.provider = provider;
    this.callId = null;
    this.voices = [];
    this.cancelled = false;
    this.lastFallback = null; // set when a romanised line was spoken for lack of a native voice
    this._rec = null;
    this._audio = null;
    this._stream = null;
    if (canSpeak) {
      const load = () => { this.voices = window.speechSynthesis.getVoices(); };
      load();
      window.speechSynthesis.addEventListener?.("voiceschanged", load);
    }
  }

  hasNativeVoice(lang) {
    return Boolean(this._pick(lang, false));
  }

  _pick(lang, allowEnglish = true) {
    const vs = this.voices.length ? this.voices : (canSpeak ? window.speechSynthesis.getVoices() : []);
    const want = { en: "en-IN", hi: "hi-IN", kn: "kn-IN" }[lang] || "en-IN";
    const norm = (v) => v.lang.replace("_", "-").toLowerCase();
    const rank = (v) => (/google|natural|online/i.test(v.name) ? 0 : 1);
    const exact = vs.filter((v) => norm(v) === want.toLowerCase()).sort((a, b) => rank(a) - rank(b));
    if (exact.length) return exact[0];
    const prefix = vs.filter((v) => norm(v).startsWith(lang + "-") || norm(v) === lang);
    if (prefix.length) return prefix[0];
    if (!allowEnglish) return null;
    return vs.find((v) => norm(v) === "en-in") || vs.find((v) => norm(v).startsWith("en")) || null;
  }

  stopSpeaking() {
    if (canSpeak) window.speechSynthesis.cancel();
    if (this._audio) { this._audio.pause(); this._audio = null; }
  }

  async speak(say, lang) {
    this.lastFallback = null;
    if (this.provider === "sarvam") {
      try { return await this._speakSarvam(say.text, lang); } catch (e) { console.warn("Sarvam TTS failed, using browser voice", e); }
    }
    return this._speakBrowser(say, lang);
  }

  async _speakSarvam(text, lang) {
    const r = await fetch("/api/tts", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text, lang, call_id: this.callId }) });
    if (!r.ok) throw new Error(`TTS ${r.status}`);
    const { audio_base64, mime } = await r.json();
    await new Promise((resolve, reject) => {
      const a = new Audio(`data:${mime || "audio/wav"};base64,${audio_base64}`);
      this._audio = a;
      a.onended = resolve;
      a.onerror = reject;
      a.play().catch(reject);
    });
  }

  _speakBrowser(say, lang) {
    if (!canSpeak) return new Promise((r) => setTimeout(r, 1200));
    let voice = this._pick(lang, false);
    let text = say.text;
    if (!voice && lang !== "en") {
      // No Kannada/Hindi voice installed: speak the romanised line with an Indian-English voice.
      voice = this._pick("en");
      text = say.roman || say.text;
      this.lastFallback = lang;
    }
    const chunks = text.split(/(?<=[.?!।])\s+/).filter(Boolean);
    window.speechSynthesis.cancel();
    return chunks.reduce((p, chunk) => p.then(() => this._utter(chunk, voice, lang)), Promise.resolve());
  }

  _utter(text, voice, lang) {
    return new Promise((resolve) => {
      if (this.cancelled) return resolve();
      const u = new SpeechSynthesisUtterance(text);
      if (voice) { u.voice = voice; u.lang = voice.lang; } else { u.lang = { hi: "hi-IN", kn: "kn-IN" }[lang] || "en-IN"; }
      u.rate = 0.95;
      // Chrome sometimes never fires onend; never let the call hang on it.
      const guard = setTimeout(resolve, Math.max(4000, text.length * 110));
      u.onend = u.onerror = () => { clearTimeout(guard); resolve(); };
      window.speechSynthesis.speak(u);
    });
  }

  cancelListening() {
    this.cancelled = true;
    try { this._rec?.abort(); } catch {}
    this._stopRecorder?.();
  }

  // Resolves {text, confidence} or {silence: true}. Rejects with Error(code) on mic/network problems.
  async listen(lang, locale, onInterim) {
    this.cancelled = false;
    if (this.provider === "sarvam") {
      try { return await this._listenRecorded(lang, onInterim); } catch (e) {
        if (e.message === "not-allowed") throw e;
        console.warn("Sarvam STT failed, using browser recognition", e);
      }
    }
    return this._listenBrowser(locale, onInterim);
  }

  _listenBrowser(locale, onInterim) {
    if (!SR) return Promise.reject(new Error("unsupported"));
    return new Promise((resolve, reject) => {
      const started = Date.now();
      let finalText = "", interim = "", confidence = null, heardSomething = false, done = false;
      let timer = null;

      const finish = (result) => {
        if (done) return;
        done = true;
        clearTimeout(timer);
        try { this._rec?.abort(); } catch {}
        resolve(result);
      };
      const best = () => (finalText || interim).trim();
      const arm = (ms, fn) => { clearTimeout(timer); timer = setTimeout(fn, ms); };

      const startOnce = () => {
        const rec = new SR();
        this._rec = rec;
        rec.lang = locale;
        rec.interimResults = true;
        rec.continuous = false;
        rec.maxAlternatives = 1;
        rec.onresult = (e) => {
          heardSomething = true;
          interim = "";
          for (let i = e.resultIndex; i < e.results.length; i++) {
            const r = e.results[i];
            if (r.isFinal) { finalText += r[0].transcript + " "; confidence = r[0].confidence; }
            else interim += r[0].transcript;
          }
          onInterim?.(best());
          arm(MAX_ANSWER_MS - (Date.now() - started), () => finish(best() ? { text: best(), confidence } : { silence: true }));
        };
        rec.onerror = (e) => {
          if (e.error === "no-speech" || e.error === "aborted") return; // handled by onend / timers
          done = true;
          clearTimeout(timer);
          reject(new Error(e.error)); // not-allowed, network, audio-capture, language-not-supported
        };
        rec.onend = () => {
          if (done || this.cancelled) return finish({ cancelled: true, silence: !best() });
          if (finalText.trim()) return finish({ text: finalText.trim(), confidence });
          if (heardSomething && interim.trim()) return finish({ text: interim.trim(), confidence: null });
          // Ended early with nothing: keep listening until our own silence window runs out.
          if (Date.now() - started < NO_SPEECH_MS) { try { startOnce(); } catch { finish({ silence: true }); } }
          else finish({ silence: true });
        };
        rec.start();
      };

      arm(NO_SPEECH_MS, () => { if (!heardSomething) finish({ silence: true }); });
      try { startOnce(); } catch (e) { reject(new Error("start-failed")); }
    });
  }

  async _stream_() {
    if (this._stream) return this._stream;
    try {
      this._stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
    } catch { throw new Error("not-allowed"); }
    return this._stream;
  }

  async _listenRecorded(lang, onInterim) {
    const stream = await this._stream_();
    const ctx = new (window.AudioContext || window.webkitAudioContext)();
    const src = ctx.createMediaStreamSource(stream);
    const analyser = ctx.createAnalyser();
    analyser.fftSize = 1024;
    src.connect(analyser);
    const buf = new Float32Array(analyser.fftSize);
    const rec = new MediaRecorder(stream);
    const parts = [];
    rec.ondataavailable = (e) => e.data.size && parts.push(e.data);

    const result = await new Promise((resolve) => {
      const started = performance.now();
      let spoke = false, lastVoice = 0, raf = 0;
      const stop = (silence) => {
        cancelAnimationFrame(raf);
        this._stopRecorder = null;
        rec.onstop = () => resolve({ silence: silence || !spoke });
        if (rec.state !== "inactive") rec.stop(); else resolve({ silence: true });
      };
      this._stopRecorder = () => stop(true);
      const tick = () => {
        analyser.getFloatTimeDomainData(buf);
        const rms = Math.sqrt(buf.reduce((s, v) => s + v * v, 0) / buf.length);
        const now = performance.now();
        if (rms > 0.02) { spoke = true; lastVoice = now; onInterim?.("Listening…"); }
        if (spoke && now - lastVoice > 1200) return stop(false);
        if (!spoke && now - started > NO_SPEECH_MS) return stop(true);
        if (now - started > MAX_ANSWER_MS) return stop(false);
        raf = requestAnimationFrame(tick);
      };
      rec.start();
      tick();
    });
    ctx.close();
    if (result.silence) return { silence: true, cancelled: this.cancelled };

    onInterim?.("Transcribing…");
    const fd = new FormData();
    fd.append("audio", new Blob(parts, { type: rec.mimeType || "audio/webm" }), "speech.webm");
    fd.append("lang", lang);
    fd.append("call_id", this.callId || "");
    const r = await fetch("/api/stt", { method: "POST", body: fd });
    if (!r.ok) throw new Error(`stt-${r.status}`);
    const j = await r.json();
    return j.transcript ? { text: j.transcript, confidence: null } : { silence: true };
  }
}
