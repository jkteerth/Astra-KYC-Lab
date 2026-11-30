// Shared helpers for all pages.
export const LANG_LABEL = { en: "English", hi: "हिंदी Hindi", kn: "ಕನ್ನಡ Kannada" };

export async function api(path, opts = {}) {
  const res = await fetch(`/api${path}`, {
    headers: opts.body && !(opts.body instanceof FormData) ? { "Content-Type": "application/json" } : {},
    ...opts,
    body: opts.body && !(opts.body instanceof FormData) ? JSON.stringify(opts.body) : opts.body,
  });
  if (!res.ok) {
    let msg = `${res.status} ${res.statusText}`;
    try { const j = await res.json(); if (j.detail) msg = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail); } catch {}
    throw new Error(msg);
  }
  return res.json();
}

export function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

export function pill(status) {
  return `<span class="pill ${esc(String(status).replace(/\s+/g, "-"))}">${esc(status)}</span>`;
}

export function fmtTime(iso) {
  if (!iso) return "—";
  const d = new Date(iso);
  return d.toLocaleString(undefined, { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit", second: "2-digit" });
}

export async function loadConfig() {
  try {
    return await api("/config");
  } catch {
    return { business_name: "Astra Finance", provider: { active: "demo", warnings: [] } };
  }
}

export function providerBanner(cfg, el) {
  const p = cfg.provider || {};
  const parts = (p.warnings || []).map((w) => `<div class="banner warn">⚠ ${esc(w)}</div>`);
  if (p.active === "demo" && !(p.warnings || []).length) {
    parts.push(`<div class="banner info">Demo mode: browser speech recognition and voice, no API keys needed. Use Chrome or Edge (Edge has natural Kannada and Hindi voices) and allow the microphone when asked.</div>`);
  } else if (p.active === "sarvam") {
    parts.push(`<div class="banner info">Voice provider: Sarvam AI (Indic speech-to-text and text-to-speech).</div>`);
  }
  el.innerHTML = parts.join("");
}

export function param(name) {
  return new URLSearchParams(location.search).get(name);
}
