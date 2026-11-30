import { api, esc, pill, param, fmtTime, LANG_LABEL } from "./common.js";

const FIELD_RESULT = {
  confirmed: "✅ Confirmed by customer",
  corrected: "✏️ Corrected, flagged for staff",
  pending: "⏳ Not finished",
  "not reached": "— Not reached",
};

function fieldRow(label, f) {
  return `<tr><td>${label}</td><td>${esc(f.on_record)}</td><td>${esc(FIELD_RESULT[f.result] || f.result)}</td>
    <td>${f.corrected_to ? `<strong>${esc(f.corrected_to)}</strong>` : "—"}</td></tr>`;
}

function render(r) {
  const id = encodeURIComponent(r.call_id);
  return `
    <div class="toolbar">
      <div>
        <h1>${esc(r.customer.name)} ${pill(r.status)}</h1>
        <p class="lede" style="margin:0">${esc(r.customer.phone)} · ${esc(LANG_LABEL[r.customer.language] || r.customer.language)} · ${esc(r.customer.purpose)} · Call ${esc(r.call_id)}</p>
      </div>
      <span class="spacer"></span>
      <a class="btn" href="/api/calls/${id}/download?format=json">Download JSON</a>
      <a class="btn" href="/api/calls/${id}/download?format=txt">Download TXT</a>
      <a class="btn primary" href="/call.html?customer=${encodeURIComponent(r.customer.id)}">Call again</a>
    </div>

    <div class="rec-grid" style="margin-top:16px">
      <div class="card"><div class="sub">Outcome</div><div class="big">${esc(r.status)}</div><div class="sub">${esc(r.ended_reason || "")}</div></div>
      <div class="card"><div class="sub">Consent</div><div class="big">${r.consent.given ? "Recorded" : "Not given"}</div><div class="sub">${r.consent.given ? esc(fmtTime(r.consent.at)) : ""}</div></div>
      <div class="card"><div class="sub">Identity verification</div><div class="big">${esc(r.verification.result)}</div>
        <div class="sub">${r.verification.dob_heard ? `DOB heard: ${esc(r.verification.dob_heard)}` : ""}${r.verification.pan_heard ? ` · PAN heard: ${esc(r.verification.pan_heard)}` : ""}</div></div>
      <div class="card"><div class="sub">Timing</div><div class="big">${r.duration_seconds != null ? `${r.duration_seconds}s` : "—"}</div>
        <div class="sub">${esc(fmtTime(r.started_at))} → ${esc(fmtTime(r.ended_at))} · voice: ${esc(r.voice_provider)}</div></div>
    </div>

    <section class="card" style="margin-bottom:16px">
      <h2>KYC fields</h2>
      <div class="table-wrap"><table>
        <thead><tr><th>Field</th><th>On record</th><th>Result</th><th>Customer correction</th></tr></thead>
        <tbody>${fieldRow("Name", r.fields.name)}${fieldRow("Address", r.fields.address)}</tbody>
      </table></div>
    </section>

    <section class="card">
      <h2>Transcript</h2>
      <div class="chat" style="max-height:none">
        ${r.transcript.map((t) => `
          <div class="bubble ${t.speaker === "agent" ? "agent" : "customer"}">
            <div class="meta">${t.speaker === "agent" ? "Astra" : "Customer"} · ${esc(t.lang)} · ${esc(fmtTime(t.at))}${t.confidence ? ` · conf ${esc(t.confidence)}` : ""}</div>
            <div>${esc(t.text)}</div>
            ${t.english && t.english !== t.text ? `<div class="${t.speaker === "agent" ? "en" : "note"}">${t.speaker === "agent" ? "EN: " : "→ "}${esc(t.english)}</div>` : ""}
          </div>`).join("")}
      </div>
    </section>
    <p class="foot">${esc(r.disclaimer)}</p>`;
}

(async () => {
  const root = document.getElementById("root");
  const id = param("id");
  try {
    const r = await api(`/calls/${encodeURIComponent(id)}`);
    document.title = `Call Record · ${r.customer.name}`;
    root.innerHTML = render(r);
  } catch (e) {
    root.innerHTML = `<div class="banner bad">Could not load call record: ${esc(e.message)}</div><a class="btn" href="/">Back to dashboard</a>`;
  }
})();
