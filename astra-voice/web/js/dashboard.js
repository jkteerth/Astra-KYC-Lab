import { api, esc, pill, loadConfig, providerBanner, LANG_LABEL } from "./common.js";

const STATUSES = ["Pending", "Completed", "Needs human", "No answer", "Refused"];
const $ = (id) => document.getElementById(id);

function showMsg(html, kind = "info") {
  $("msg").innerHTML = html ? `<div class="banner ${kind}">${html}</div>` : "";
}

function renderStats(customers) {
  const counts = Object.fromEntries(STATUSES.map((s) => [s, 0]));
  customers.forEach((c) => { counts[c.status] = (counts[c.status] || 0) + 1; });
  const corrections = customers.reduce((n, c) => n + (c.last_call?.corrections || 0), 0);
  $("stats").innerHTML = [
    ["Customers", customers.length],
    ...STATUSES.map((s) => [s, counts[s]]),
    ["Corrections flagged", corrections],
  ].map(([l, n]) => `<div class="card stat"><div class="n">${n}</div><div class="l">${esc(l)}</div></div>`).join("");
}

function renderRows(customers) {
  if (!customers.length) {
    $("rows").innerHTML = `<tr><td colspan="9">No customers yet. Upload a CSV or reset the demo data.</td></tr>`;
    return;
  }
  $("rows").innerHTML = customers.map((c) => {
    const rec = c.last_call;
    const corr = rec && rec.corrections ? `<span class="tag">${rec.corrections} correction${rec.corrections > 1 ? "s" : ""}</span>` : "";
    return `<tr class="${rec ? "clickable" : ""}" data-call="${rec ? esc(rec.id) : ""}">
      <td><strong>${esc(c.name)}</strong></td>
      <td class="num">${esc(c.phone)}</td>
      <td><span class="lang">${esc(LANG_LABEL[c.language] || c.language)}</span></td>
      <td class="num">${esc(c.date_of_birth)}</td>
      <td class="num">${esc(c.pan_last4)}</td>
      <td class="addr">${esc(c.address)}</td>
      <td>${esc(c.purpose)}</td>
      <td>${pill(c.status)}${corr}</td>
      <td style="text-align:right">
        <a class="btn small primary" href="/call.html?customer=${encodeURIComponent(c.id)}">${rec ? "Call again" : "Start call"}</a>
        ${rec ? `<a class="btn small" href="/record.html?id=${encodeURIComponent(rec.id)}">Record</a>` : ""}
      </td>
    </tr>`;
  }).join("");
}

async function refresh() {
  try {
    const customers = await api("/customers");
    renderStats(customers);
    renderRows(customers);
  } catch (e) {
    $("rows").innerHTML = `<tr><td colspan="9">Could not load customers: ${esc(e.message)}</td></tr>`;
  }
}

$("rows").addEventListener("click", (e) => {
  if (e.target.closest("a, button")) return;
  const tr = e.target.closest("tr[data-call]");
  if (tr && tr.dataset.call) location.href = `/record.html?id=${encodeURIComponent(tr.dataset.call)}`;
});

$("csv").addEventListener("change", async (e) => {
  const file = e.target.files[0];
  if (!file) return;
  const fd = new FormData();
  fd.append("file", file);
  try {
    const r = await api("/customers/upload", { method: "POST", body: fd });
    showMsg(`Added ${r.added} customer(s).${r.errors.length ? "<br>" + r.errors.map(esc).join("<br>") : ""}`, r.errors.length ? "warn" : "info");
    refresh();
  } catch (err) {
    showMsg(`Upload failed: ${esc(err.message)}`, "bad");
  }
  e.target.value = "";
});

// Two clicks to reset, so call records aren't wiped by accident.
let resetArmed = null;
$("reset").addEventListener("click", async () => {
  const btn = $("reset");
  if (!resetArmed) {
    btn.textContent = "Click again to delete all calls";
    resetArmed = setTimeout(() => { resetArmed = null; btn.textContent = "Reset demo data"; }, 4000);
    return;
  }
  clearTimeout(resetArmed);
  resetArmed = null;
  btn.textContent = "Reset demo data";
  try {
    await api("/demo/reset", { method: "POST" });
    showMsg("Demo data reset.");
  } catch (e) {
    showMsg(`Reset failed: ${esc(e.message)}`, "bad");
  }
  refresh();
});

// Coming back from a call with the Back button restores a cached page; reload the data.
window.addEventListener("pageshow", (e) => { if (e.persisted) refresh(); });

loadConfig().then((cfg) => {
  providerBanner(cfg, $("banners"));
  $("biz").textContent = `${cfg.business_name} · KYC confirmation calls`;
});
refresh();
