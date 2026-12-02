'use strict';
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const inr = n => { let s = String(Math.round(Math.abs(n))); if (s.length > 3) { s = s.slice(0, -3).replace(/\B(?=(\d{2})+(?!\d))/g, ',') + ',' + s.slice(-3); } return (n < 0 ? '-' : '') + s; };
const rs = n => 'Rs ' + inr(n);
const short = n => n >= 1e7 ? `Rs ${(n / 1e7).toFixed(2)} cr` : n >= 1e5 ? `Rs ${(n / 1e5).toFixed(1)} L` : rs(n);
const plural = (n, a, b) => n === 1 ? a : b;
const KB = n => n > 1048576 ? (n / 1048576).toFixed(1) + ' MB' : Math.max(1, Math.round(n / 1024)) + ' KB';
const REV = { Legit: 'Legit', Suspicious: 'Suspicious', Needs: 'Needs info' };
const BAND_COL = { Critical: 'var(--red)', High: 'var(--amber)', Medium: 'var(--blue)', Low: 'var(--faint)' };
const TICK = '<svg viewBox="0 0 12 12"><path d="M2.5 6.5l2.2 2.2 4.8-5"/></svg>';

const S = {
  r: null, files: {}, bank: 'generic', client: '', job: 'idle', steps: [], shown: 0, error: null,
  band: 'Review', code: '', rev: 'all', q: '', sort: { k: 'score', d: -1 }, sel: null, list: [], limit: 150, reviews: {},
};
const DEFS = {
  sanction: { t: 'Sanction master', d: 'Loan ID, borrower name, KYC account, IFSC, sanctioned amount' },
  payouts: { t: 'Payout register', d: 'Payout ID, loan ID, amount, date and time, payee account, IFSC, approval status, UTR' },
  bank: { t: 'Bank statement', d: 'Date, narration, withdrawals. Export from the disbursement account' },
};
const ICON = { f: '<svg viewBox="0 0 20 20"><path d="M5 3h7l3 3v11H5zM12 3v3h3"/></svg>', ok: '<svg viewBox="0 0 20 20"><path d="M4.5 10.5l3.5 3.5 7.5-8"/></svg>', x: '<svg viewBox="0 0 20 20"><path d="M6 6l8 8M14 6l-8 8"/></svg>' };

async function api(path, body, raw) {
  const o = { headers: { 'X-Hontrix': '1' } };
  if (body !== undefined) { o.method = 'POST'; if (raw) { o.body = raw; } else { o.body = JSON.stringify(body); o.headers['Content-Type'] = 'application/json'; } }
  const r = await fetch(path, o);
  return r.json();
}
function toast(m) { const t = $('#toast'); t.textContent = m; t.classList.add('show'); clearTimeout(toast.t); toast.t = setTimeout(() => t.classList.remove('show'), 2200); }

/* ------------------------------------------------------------ routing */
const TITLES = { start: 'New gap check', overview: 'Overview', findings: 'Findings', method: 'Method and data' };
function route() {
  let v = (location.hash || '').slice(1) || (S.r ? 'overview' : 'start');
  if (!TITLES[v]) v = 'start';
  if (v !== 'start' && !S.r) v = 'start';
  S.view = v;
  $$('.side nav a').forEach(a => { a.classList.toggle('on', a.dataset.nav === v); a.classList.toggle('disabled', a.classList.contains('needs-result') && !S.r); });
  $('#pageTitle').textContent = TITLES[v];
  closeSheet();
  const fn = { start: viewStart, overview: viewOverview, findings: viewFindings, method: viewMethod }[v];
  if (v === 'start' && S.job === 'running') viewProgress(); else fn();
  window.scrollTo(0, 0);
}
function chrome() {
  const r = S.r;
  $('#runChip').hidden = !r; $('#dlPdf').hidden = !r; $('#dlXlsx').hidden = !r;
  if (r) $('#runChip').textContent = `${r.client}  |  Run ${r.run_id}`;
  $('#navCount').textContent = r ? r.n_flagged : '';
}
window.addEventListener('hashchange', route);

/* ------------------------------------------------------------ start */
function viewStart() {
  const ready = ['sanction', 'payouts', 'bank'].every(k => S.files[k] && S.files[k].ok);
  $('#view').innerHTML = `
  <div class="start">
    <section>
      <h2 class="lede">Find the payouts nobody approved.</h2>
      <p class="lede-sub">Add the three exports from the lender. Hontrix Pay checks every payout against the loan record and every bank debit against an approved payout, then writes a PDF summary and a findings workbook.</p>
      <div class="panel form">
        <div class="row2">
          <div class="field"><label for="client">Client name</label><input id="client" value="${esc(S.client)}" placeholder="For example, Sample NBFC"></div>
          <div class="field"><label for="bank">Bank statement layout</label>
            <select id="bank">${[['generic', 'Auto-detect'], ['hdfc', 'HDFC'], ['icici', 'ICICI'], ['sbi', 'SBI'], ['axis', 'Axis']].map(([v, l]) => `<option value="${v}" ${S.bank === v ? 'selected' : ''}>${l}</option>`).join('')}</select></div>
        </div>
        <div class="drops">${['sanction', 'payouts', 'bank'].map(dropHtml).join('')}</div>
        <div class="actions">
          <button class="btn primary" id="runBtn" type="button" ${ready ? '' : 'disabled'}>Run gap check</button>
          <span class="muted">${ready ? 'All three files look readable.' : 'Add all three files to continue.'}</span>
        </div>
      </div>
    </section>
    <aside class="panel side-panel">
      <h2>Want to see it first?</h2>
      <p>Run the engine on made-up lender data with fraud planted on purpose. It takes a few seconds.</p>
      <button class="btn" id="demoBtn" type="button">Run with demo data</button>
      <div class="demo-note muted">The demo data has 80 planted problems, from bypass debits to mule accounts. Every one is found, and none of the clean payouts are flagged.</div>
      <h2 style="margin-top:18px">What you get</h2>
      <ul><li>A risk score from 0 to 100 for every flagged item</li><li>The exact file and row behind each flag</li><li>A Reviewer column so the lender's team can mark items Legit, Suspicious or Needs info</li><li>A method appendix with file fingerprints, so the report can be reproduced</li></ul>
    </aside>
  </div>`;
  $('#client').oninput = e => S.client = e.target.value;
  $('#bank').onchange = async e => { S.bank = e.target.value; for (const k of Object.keys(S.files)) { if (S.files[k]) S.files[k] = await api('/api/inspect', { kind: k, bank: S.bank }); } viewStart(); };
  $$('.drop').forEach(d => {
    const k = d.dataset.kind, inp = $('input', d);
    d.onclick = () => inp.click();
    d.onkeydown = e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); inp.click(); } };
    inp.onchange = () => inp.files[0] && upload(k, inp.files[0]);
    d.ondragover = e => { e.preventDefault(); d.classList.add('over'); };
    d.ondragleave = () => d.classList.remove('over');
    d.ondrop = e => { e.preventDefault(); d.classList.remove('over'); e.dataTransfer.files[0] && upload(k, e.dataTransfer.files[0]); };
  });
  $('#runBtn').onclick = () => startRun(false);
  $('#demoBtn').onclick = () => startRun(true);
}
function dropHtml(k) {
  const f = S.files[k], d = DEFS[k];
  const cls = !f ? '' : f.busy ? '' : f.ok ? 'ok' : 'bad';
  const st = !f ? 'Choose or drop file' : f.busy ? 'Reading...' : f.ok ? `${inr(f.rows)} rows` : 'Needs attention';
  const body = !f ? `<b>${d.t}</b><small>${d.d}</small>` : f.busy ? `<b>${d.t}</b><small>${esc(f.name)}</small>`
    : f.ok ? `<b>${esc(f.name)}</b><small>${d.t}, ${KB(f.size)}, ${f.mapped} columns recognised</small>`
      : `<b>${d.t}: ${esc(f.name || '')}</b><div class="err">${esc(f.error)}</div>`;
  return `<div class="drop ${cls}" data-kind="${k}" tabindex="0" role="button" aria-label="${d.t}">
    <div class="ico">${f && f.ok ? ICON.ok : f && !f.ok && !f.busy ? ICON.x : ICON.f}</div><div>${body}</div><div class="st">${st}</div>
    <input type="file" accept=".xlsx,.xlsm,.csv,.txt" hidden></div>`;
}
async function upload(kind, file) {
  S.files[kind] = { busy: true, name: file.name }; viewStart();
  try { S.files[kind] = await api(`/api/upload?kind=${kind}&bank=${S.bank}&name=${encodeURIComponent(file.name)}`, {}, file); }
  catch (e) { S.files[kind] = { ok: false, name: file.name, error: 'Could not send the file to the local engine. Is the terminal still running?' }; }
  viewStart();
}

/* ------------------------------------------------------------ run + progress */
const STEP_NAMES = ['Read the three files', 'Check data quality and clean names and accounts', 'Match payouts to bank debits', 'Run the checks', 'Score every item', 'Write the PDF and workbook'];
async function startRun(demo) {
  S.error = null; S.steps = []; S.shown = 0; S.job = 'running';
  const res = demo ? await api('/api/demo', {}) : await api('/api/run', { client: S.client || 'Client', bank: S.bank });
  if (res.error) { S.job = 'idle'; toast(res.error); return; }
  location.hash = '#start'; viewProgress(); poll();
}
function viewProgress() {
  const n = STEP_NAMES.length;
  $('#view').innerHTML = `<div class="panel progress"><h2>${S.error ? 'The check could not finish' : 'Running the gap check'}</h2>
  ${S.error ? `<div class="drop bad" style="cursor:default;display:block"><div class="err">${esc(S.error)}</div></div><div class="actions"><button class="btn" id="back" type="button">Back to files</button></div>` :
      `<ol class="steps">${STEP_NAMES.map((t, i) => `<li class="${i < S.shown ? 'done' : i === S.shown ? 'now' : ''}"><span class="dot">${i < S.shown ? TICK : ''}</span>${t}</li>`).join('')}</ol>`}</div>`;
  if (S.error) $('#back').onclick = () => { S.job = 'idle'; viewStart(); };
}
async function poll() {
  const st = await api('/api/status');
  S.steps = st.steps;
  const target = st.state === 'done' ? STEP_NAMES.length : Math.max(0, st.steps.length - 1);
  if (S.shown < target) S.shown++;
  if (st.state === 'error') { S.error = st.error; S.job = 'idle'; return viewProgress(); }
  if (st.state === 'done' && S.shown >= STEP_NAMES.length) {
    S.r = await api('/api/result'); S.job = 'idle'; loadReviews(); chrome(); location.hash = '#overview'; route(); return;
  }
  viewProgress(); setTimeout(poll, 260);
}

/* ------------------------------------------------------------ overview */
function viewOverview() {
  const r = S.r, clean = r.n_unapproved === 0;
  const total = r.total_debit_value || 1;
  const s3 = r.unapproved_value, s2 = r.flagged_matched_value, s1 = Math.max(0, total - s2 - s3);
  const pct = v => Math.max(0, v / total * 100);
  const matchedPct = r.n_payouts ? (r.n_matched / r.n_payouts * 100) : 0;
  const unappItems = r.items.filter(i => i.band !== 'Low' && i.codes.includes('UNAPPROVED_DEBIT'));
  const maxExp = Math.max(1, ...r.by_code.map(c => c.exposure));
  const top = r.items.filter(i => i.band !== 'Low').slice(0, 6);
  $('#view').innerHTML = `
  <section class="hero ${clean ? 'clean' : ''}">
    <h2>${clean ? `Every bank debit traces to an <em>approved payout</em>.` : `<em>${r.n_unapproved} bank ${plural(r.n_unapproved, 'debit', 'debits')}</em> worth ${short(r.unapproved_value)} left with no approval.`}</h2>
    <p>${inr(r.n_payouts)} payouts and ${inr(r.n_debits)} bank debits analysed, ${esc(r.period[0])} to ${esc(r.period[1])}. ${r.n_flagged} ${plural(r.n_flagged, 'item needs', 'items need')} review${r.n_low ? `, plus ${r.n_low} low-severity ${plural(r.n_low, 'observation', 'observations')}` : ''}. ${clean ? '' : 'A debit with no approval is how a bypass looks: someone calling the bank payout API directly.'}</p>
  </section>
  <section class="panel trail">
    <h3>Where the money went</h3>
    <p class="sub muted">Bank debits in this period, ${short(r.total_debit_value)} in total, split by what we could prove about each.</p>
    <div class="tbar" role="img" aria-label="Share of bank debit value: clean, flagged, and unapproved">
      <div class="s1" style="flex:${pct(s1)}" title="Approved, no flags"></div>
      ${s2 > 0 ? `<div class="s2" style="flex:${pct(s2)}" title="Approved but flagged"></div>` : ''}
      ${s3 > 0 ? `<div class="s3" style="flex:${pct(s3)}" title="No approval"></div>` : ''}
    </div>
    <div class="tlegend">
      <div><b><i class="sw" style="background:var(--teal)"></i>${short(s1)}</b><span>Approved, nothing flagged</span></div>
      <div><b><i class="sw" style="background:var(--amber)"></i>${short(s2)}</b><span>Approved, but flagged for review</span></div>
      <div><b><i class="sw" style="background:var(--red)"></i>${short(s3)}</b><span>Debited with no approved payout</span></div>
    </div>
  </section>
  <section class="stats">
    <div><b>${inr(r.n_payouts)}</b><span>Payouts analysed</span></div>
    <div><b>${inr(r.n_debits)}</b><span>Bank debits analysed</span></div>
    <div><b>${matchedPct.toFixed(1)}%</b><span>Payouts matched to a debit</span></div>
    <div><b>${inr(r.n_flagged)}</b><span>Flagged for review</span></div>
    <div><b>${short(r.exposure)}</b><span>Value of flagged items</span></div>
  </section>
  <div class="grid2">
    <section class="panel pad-b"><h2>Exposure by check</h2><p class="sub">Select a check to see its items. One item can carry several flags, so bars overlap.</p>
      ${r.by_code.length ? r.by_code.map(c => `<button class="barrow" data-code="${c.code}"><span>${esc(c.label)}</span><span class="track"><span class="fill" style="display:block;width:${Math.max(2, c.exposure / maxExp * 100)}%;background:${c.weight >= 80 ? 'var(--red)' : c.weight >= 55 ? 'var(--amber)' : c.weight >= 35 ? 'var(--blue)' : 'var(--faint)'}"></span></span><span class="v"><b>${short(c.exposure)}</b> (${c.count})</span></button>`).join('') : '<div class="empty"><b>Nothing at Medium or above</b>No check produced a review item in this period.</div>'}
    </section>
    <section class="panel pad-b"><h2>By severity</h2><p class="sub">Critical is 80 and above, High 60 to 79, Medium 35 to 59.</p>
      ${['Critical', 'High', 'Medium', 'Low'].map(b => `<button class="barrow" data-band="${b}" style="grid-template-columns:80px 1fr 40px"><span><span class="chip b-${b}">${b}</span></span><span class="track"><span class="fill" style="display:block;width:${r.bands[b] ? Math.max(3, r.bands[b] / Math.max(1, ...Object.values(r.bands)) * 100) : 0}%;background:${BAND_COL[b]}"></span></span><span class="v"><b>${r.bands[b]}</b></span></button>`).join('')}
      <h2 style="margin-top:14px">Payouts per day</h2><p class="sub">Red marks payouts flagged for review. Spikes show up here.</p>
      <div class="chart">${dailyChart(r)}</div>
    </section>
  </div>
  <section class="panel" style="margin-top:16px"><h2>Start with these</h2><p class="sub">Highest-scoring items that need review.</p>
    ${top.length ? `<div class="tbl-wrap"><table><thead><tr><th>Item</th><th class="num">Amount</th><th>What was flagged</th><th>Score</th><th>Band</th></tr></thead><tbody>
      ${top.map(i => `<tr data-open="${esc(i.id)}"><td class="id">${esc(i.id)}</td><td class="num">${rs(i.amount)}</td><td class="flags">${esc(i.labels.join('; '))}</td><td>${i.score}</td><td><span class="chip b-${i.band}">${i.band}</span></td></tr>`).join('')}</tbody></table></div>
      <div class="actions" style="padding:12px 16px;margin:0"><a class="btn sm" href="#findings">See all ${r.n_flagged} findings</a></div>` : '<div class="empty"><b>No items to review</b></div>'}
  </section>`;
  $$('[data-code]').forEach(b => b.onclick = () => { S.code = b.dataset.code; S.band = 'Review'; location.hash = '#findings'; });
  $$('[data-band]').forEach(b => b.onclick = () => { S.band = b.dataset.band; S.code = ''; location.hash = '#findings'; });
  $$('tr[data-open]').forEach(t => { t.onclick = () => openSheet(t.dataset.open, top); });
}
function dailyChart(r) {
  const d = r.daily; if (!d.length) return '<p class="muted">No dated payouts.</p>';
  const W = 560, H = 120, pad = 22, mx = Math.max(...d.map(x => x.payouts)), bw = (W - 8) / d.length;
  const bars = d.map((x, i) => { const h = x.payouts / mx * (H - pad), fh = x.flagged / mx * (H - pad), px = 4 + i * bw;
    return `<g><title>${x.d}: ${x.payouts} payouts, ${x.flagged} flagged</title><rect x="${px.toFixed(1)}" y="${(H - pad - h).toFixed(1)}" width="${Math.max(1, bw - 1.5).toFixed(1)}" height="${h.toFixed(1)}" rx="1" fill="var(--bar)"/>${fh > 0 ? `<rect x="${px.toFixed(1)}" y="${(H - pad - fh).toFixed(1)}" width="${Math.max(1, bw - 1.5).toFixed(1)}" height="${fh.toFixed(1)}" rx="1" fill="var(--red)"/>` : ''}</g>`; }).join('');
  const fmt = s => new Date(s + 'T00:00').toLocaleDateString('en-GB', { day: 'numeric', month: 'short' });
  return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Payouts per day">${bars}<line x1="4" x2="${W - 4}" y1="${H - pad}" y2="${H - pad}" stroke="var(--line2)" stroke-width="1"/>
   <text x="4" y="${H - 6}">${fmt(d[0].d)}</text><text x="${W / 2}" y="${H - 6}" text-anchor="middle">${fmt(d[Math.floor(d.length / 2)].d)}</text><text x="${W - 4}" y="${H - 6}" text-anchor="end">${fmt(d[d.length - 1].d)}</text><text x="4" y="9">${mx}/day</text></svg>`;
}

/* ------------------------------------------------------------ findings */
function loadReviews() { try { S.reviews = JSON.parse(localStorage.getItem('hx:rv:' + S.r.run_id) || '{}'); } catch { S.reviews = {}; } }
function saveReviews() { try { localStorage.setItem('hx:rv:' + S.r.run_id, JSON.stringify(S.reviews)); } catch { } }
const rvOf = id => (S.reviews[id] || {}).s || '';
function filtered() {
  const r = S.r, q = S.q.trim().toLowerCase();
  let l = r.items.filter(i => S.band === 'All' ? true : S.band === 'Review' ? i.band !== 'Low' : i.band === S.band);
  if (S.code) l = l.filter(i => i.codes.includes(S.code));
  if (S.rev !== 'all') l = l.filter(i => S.rev === 'none' ? !rvOf(i.id) : rvOf(i.id) === S.rev);
  if (q) l = l.filter(i => (i.id + ' ' + i.loan + ' ' + i.payee + ' ' + i.labels.join(' ') + ' ' + i.findings.map(f => f.detail).join(' ')).toLowerCase().includes(q));
  const { k, d } = S.sort;
  return l.sort((a, b) => { const x = k === 'id' ? a.id : k === 'amount' ? a.amount : a.score, y = k === 'id' ? b.id : k === 'amount' ? b.amount : b.score; return (x > y ? 1 : x < y ? -1 : b.amount - a.amount) * d; });
}
function viewFindings() {
  const r = S.r, all = r.items;
  const cnt = { Review: all.filter(i => i.band !== 'Low').length, Critical: r.bands.Critical, High: r.bands.High, Medium: r.bands.Medium, Low: r.bands.Low, All: all.length };
  const codes = [...new Set(all.flatMap(i => i.codes))];
  const lab = Object.fromEntries(r.weights.map(w => [w.code, w.label]));
  const list = S.list = filtered();
  const arrow = k => S.sort.k === k ? (S.sort.d < 0 ? ' \u2193' : ' \u2191') : '';
  $('#view').innerHTML = `<section class="panel">
    <div class="bar">
      <div class="seg" role="group" aria-label="Severity">${['Review', 'Critical', 'High', 'Medium', 'Low', 'All'].map(b => `<button data-b="${b}" class="${S.band === b ? 'on' : ''}">${b === 'Review' ? 'Needs review' : b}<em>${cnt[b]}</em></button>`).join('')}</div>
      <select id="fCode" aria-label="Check"><option value="">All checks</option>${codes.map(c => `<option value="${c}" ${S.code === c ? 'selected' : ''}>${esc(lab[c])}</option>`).join('')}</select>
      <select id="fRev" aria-label="Reviewer decision">${[['all', 'Any decision'], ['none', 'Not reviewed'], ['Legit', 'Legit'], ['Suspicious', 'Suspicious'], ['Needs', 'Needs info']].map(([v, l]) => `<option value="${v}" ${S.rev === v ? 'selected' : ''}>${l}</option>`).join('')}</select>
      <input id="fQ" type="search" placeholder="Filter this list" value="${esc(S.q)}" aria-label="Filter this list">
      <div class="grow"><span>${list.length} shown</span><button class="btn sm" id="exportRv" type="button">Export decisions</button></div>
    </div>
    ${list.length ? `<div class="tbl-wrap"><table><thead><tr>
      <th class="sortable" data-sort="id">Item${arrow('id')}</th><th class="sortable num" data-sort="amount">Amount${arrow('amount')}</th><th>What was flagged</th><th>Loan</th><th>Date</th><th class="sortable" data-sort="score">Score${arrow('score')}</th><th>Band</th><th>Decision</th></tr></thead><tbody>
      ${list.slice(0, S.limit).map(i => `<tr data-open="${esc(i.id)}" tabindex="0"><td class="id">${esc(i.id)}</td><td class="num">${rs(i.amount)}</td><td class="flags">${esc(i.labels.join('; '))}</td><td class="nw">${esc(i.loan)}</td><td class="nw">${esc(i.date)}</td>
      <td><span class="scorebar"><i style="width:${i.score}%;background:${BAND_COL[i.band]}"></i></span>${i.score}</td><td><span class="chip b-${i.band}">${i.band}</span></td>
      <td><select class="rv ${rvOf(i.id)}" data-rv="${esc(i.id)}" aria-label="Decision for ${esc(i.id)}"><option value="">Not reviewed</option>${Object.entries(REV).map(([v, l]) => `<option value="${v}" ${rvOf(i.id) === v ? 'selected' : ''}>${l}</option>`).join('')}</select></td></tr>`).join('')}</tbody></table></div>
      ${list.length > S.limit ? `<div class="actions" style="padding:12px 16px;margin:0"><button class="btn sm" id="more" type="button">Show ${Math.min(150, list.length - S.limit)} more</button></div>` : ''}`
      : `<div class="empty"><b>Nothing matches these filters</b>Clear the check or decision filter, or choose All.</div>`}
  </section>`;
  $$('[data-b]').forEach(b => b.onclick = () => { S.band = b.dataset.b; S.limit = 150; viewFindings(); });
  $('#fCode').onchange = e => { S.code = e.target.value; viewFindings(); };
  $('#fRev').onchange = e => { S.rev = e.target.value; viewFindings(); };
  $('#fQ').oninput = e => { S.q = e.target.value; clearTimeout(viewFindings.t); viewFindings.t = setTimeout(() => { viewFindings(); const q = $('#fQ'); q.focus(); q.setSelectionRange(q.value.length, q.value.length); }, 180); };
  $$('[data-sort]').forEach(h => h.onclick = () => { const k = h.dataset.sort; S.sort = { k, d: S.sort.k === k ? -S.sort.d : -1 }; viewFindings(); });
  $$('tr[data-open]').forEach(t => { t.onclick = () => openSheet(t.dataset.open, list); t.onkeydown = e => { if (e.key === 'Enter') openSheet(t.dataset.open, list); }; });
  $$('[data-rv]').forEach(s => { s.onclick = e => e.stopPropagation(); s.onchange = e => { setReview(s.dataset.rv, { s: s.value }); s.className = 'rv ' + s.value; }; });
  if ($('#more')) $('#more').onclick = () => { S.limit += 150; viewFindings(); };
  $('#exportRv').onclick = exportDecisions;
}
function setReview(id, patch) { S.reviews[id] = { ...(S.reviews[id] || {}), ...patch }; if (!S.reviews[id].s && !S.reviews[id].n) delete S.reviews[id]; saveReviews(); }
function exportDecisions() {
  const rows = [['Item', 'Type', 'Amount', 'Score', 'Band', 'Flags', 'Decision', 'Note']];
  S.r.items.forEach(i => { const v = S.reviews[i.id]; if (v && (v.s || v.n)) rows.push([i.id, i.type, i.amount, i.score, i.band, i.labels.join('; '), REV[v.s] || '', v.n || '']); });
  if (rows.length === 1) return toast('No decisions to export yet');
  const csv = rows.map(r => r.map(c => `"${String(c).replace(/"/g, '""')}"`).join(',')).join('\n');
  const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv' })); a.download = `decisions_${S.r.run_id}.csv`; a.click();
  toast(`Exported ${rows.length - 1} decisions`);
}

/* ------------------------------------------------------------ side sheet */
function openSheet(id, list) {
  const i = S.r.items.find(x => x.id === id); if (!i) return;
  S.sel = id; if (list) S.list = list;
  const ctl = {}; S.r.weights.forEach(w => ctl[w.code] = w.control);
  const ctls = [...new Set(i.codes.map(c => ctl[c]))];
  const nice = k => k.replace(/_/g, ' ').replace(/\bkyc\b/gi, 'KYC').replace(/\bifsc\b/gi, 'IFSC').replace(/^./, c => c.toUpperCase());
  const ev = f => Object.entries(f.evidence || {}).map(([k, v]) => [nice(k), typeof v === 'number' ? (/amount|excess|cumulative/.test(k) ? rs(v) : String(Math.round(v * 100) / 100)) : v]);
  const rvv = S.reviews[id] || {};
  const idx = S.list.findIndex(x => x.id === id);
  const sh = $('#sheet');
  sh.innerHTML = `
  <div class="sh-head"><div class="r1"><h2>${esc(i.id)}</h2><span class="chip b-${i.band}">${i.band}, score ${i.score}</span><button class="iconbtn sh-close" id="shClose" aria-label="Close detail">${ICON.x.replace('<svg', '<svg width="16" height="16"')}</button></div>
    <div class="amt">${rs(i.amount)}</div><div class="meta">${i.type === 'debit' ? 'Bank debit' : 'Payout'}${i.loan ? ', loan ' + esc(i.loan) : ''}${i.date ? ', ' + esc(i.date) : ''}${i.payee ? ', payee ' + esc(i.payee) : ''}</div></div>
  <div class="sh-body">
    <h3>Why it was flagged</h3>
    ${i.findings.map(f => `<div class="why w-${i.band}"><b>${esc(f.label)}</b><p>${esc(f.detail)}</p></div>`).join('')}
    ${i.findings.some(f => ev(f).length) ? `<h3>Evidence</h3><dl class="kv">${i.findings.flatMap(f => ev(f)).map(([k, v]) => `<dt>${esc(k)}</dt><dd>${esc(v)}</dd>`).join('')}</dl>` : ''}
    <h3>Where it came from</h3><ul class="srcs">${i.src.map(s => `<li>${esc(s)}</li>`).join('')}</ul>
    <h3>Control that would have stopped it</h3>${ctls.map(c => `<div class="ctl" style="margin-bottom:6px">${esc(c)}</div>`).join('')}
    <h3>Your decision</h3>
    <div class="rvseg">${Object.entries(REV).map(([v, l]) => `<button class="${v}" data-set="${v}" aria-pressed="${rvv.s === v}">${l}</button>`).join('')}</div>
    <textarea class="note" id="note" placeholder="Add a note for the audit trail" aria-label="Note">${esc(rvv.n || '')}</textarea>
  </div>
  <div class="sh-foot"><span>Run ${esc(S.r.run_id)}</span><span class="keys"><kbd>J</kbd> <kbd>K</kbd> next, previous &nbsp; <kbd>1</kbd> <kbd>2</kbd> <kbd>3</kbd> decide &nbsp; <kbd>Esc</kbd> close${idx >= 0 ? ` &nbsp; ${idx + 1} of ${S.list.length}` : ''}</span></div>`;
  sh.hidden = false; $('#scrim').hidden = false;
  $('#shClose').onclick = closeSheet; $('#scrim').onclick = closeSheet;
  $$('[data-set]', sh).forEach(b => b.onclick = () => { const cur = (S.reviews[id] || {}).s; setReview(id, { s: cur === b.dataset.set ? '' : b.dataset.set }); openSheet(id); if (S.view === 'findings') { const sel = $(`[data-rv="${CSS.escape(id)}"]`); if (sel) { sel.value = rvOf(id); sel.className = 'rv ' + rvOf(id); } } });
  $('#note').oninput = e => setReview(id, { n: e.target.value });
  $$('tbody tr').forEach(t => t.classList.toggle('sel', t.dataset.open === id));
  $('#shClose').focus();
}
function closeSheet() { $('#sheet').hidden = true; $('#scrim').hidden = true; S.sel = null; $$('tbody tr.sel').forEach(t => t.classList.remove('sel')); }
function step(d) { if (!S.sel) return; const i = S.list.findIndex(x => x.id === S.sel), n = S.list[i + d]; if (n) { openSheet(n.id); const row = $(`tr[data-open="${CSS.escape(n.id)}"]`); row && row.scrollIntoView({ block: 'nearest' }); } }
document.addEventListener('keydown', e => {
  if (e.target.matches('input,textarea,select')) { if (e.key === 'Escape') e.target.blur(); return; }
  if (e.key === '/' && S.r) { e.preventDefault(); $('#globalSearch').focus(); return; }
  if ($('#sheet').hidden) return;
  if (e.key === 'Escape') closeSheet();
  else if (e.key === 'j' || e.key === 'ArrowDown') { e.preventDefault(); step(1); }
  else if (e.key === 'k' || e.key === 'ArrowUp') { e.preventDefault(); step(-1); }
  else if (['1', '2', '3'].includes(e.key)) { const v = ['Legit', 'Suspicious', 'Needs'][+e.key - 1]; const cur = (S.reviews[S.sel] || {}).s; setReview(S.sel, { s: cur === v ? '' : v }); const id = S.sel; openSheet(id); if (S.view === 'findings') { const sel = $(`[data-rv="${CSS.escape(id)}"]`); if (sel) { sel.value = rvOf(id); sel.className = 'rv ' + rvOf(id); } } }
});

/* ------------------------------------------------------------ method */
function viewMethod() {
  const r = S.r, nm = { sanction: 'Sanction master', payout: 'Payout register', bank: 'Bank statement' };
  $('#view').innerHTML = `<div class="stack">
  <section class="panel"><h2>This run</h2><p class="sub">Running the same files with the same thresholds gives the same Run ID.</p>
    <dl class="kv" style="padding:0 16px 14px"><dt>Run ID</dt><dd><b>${esc(r.run_id)}</b></dd><dt>Engine version</dt><dd>${esc(r.version)}</dd><dt>Generated</dt><dd>${esc(r.generated)}</dd>
    <dt>Payout period</dt><dd>${esc(r.period[0])} to ${esc(r.period[1])}</dd>${r.stmt ? `<dt>Statement window</dt><dd>${esc(r.stmt[0])} to ${esc(r.stmt[1])}</dd>` : ''}
    <dt>Loans in sanction master</dt><dd>${inr(r.n_loans)}</dd><dt>Payouts matched</dt><dd>${inr(r.n_matched)} (${Object.entries(r.match_methods).map(([k, v]) => `${k} ${v}`).join(', ') || 'none'})</dd>
    <dt>Small debits ignored</dt><dd>${r.ignored.n} bank charges, ${rs(r.ignored.total)}</dd><dt>Outside statement window</dt><dd>${r.out_of_window} approved payouts not matched forward</dd></dl></section>
  <section class="panel"><h2>Input files</h2><p class="sub">Each file is fingerprinted with SHA-256, so the report can be tied to exactly what was received.</p>
    <div class="tbl-wrap"><table><thead><tr><th>File</th><th>Rows</th><th>Columns recognised</th><th>SHA-256</th></tr></thead><tbody>
    ${r.inputs.map(t => `<tr style="cursor:default"><td><b>${nm[t.entity]}</b><br>${esc(t.file)}</td><td>${inr(t.rows)}</td><td class="flags">${Object.entries(t.mapping).map(([k, v]) => `${esc(k)}: ${esc(v)}`).join('<br>')}</td><td class="hash">${esc(t.sha256)}</td></tr>`).join('')}</tbody></table></div></section>
  <section class="panel"><h2>Data quality</h2><p class="sub">Rows marked excluded were left out of the analysis.</p>
    ${r.issues.length ? `<div class="tbl-wrap"><table><thead><tr><th>File</th><th>Field</th><th>Issue</th><th class="num">Rows</th><th>Example rows</th></tr></thead><tbody>${r.issues.map(e => `<tr style="cursor:default"><td>${esc(e.table)}</td><td>${esc(e.field)}</td><td>${esc(e.issue)}</td><td class="num">${e.count}</td><td class="muted">${e.rows.map(x => 'r' + x).join(', ')}</td></tr>`).join('')}</tbody></table></div>` : '<div class="empty"><b>No data quality issues</b>Every row was readable.</div>'}</section>
  <div class="two">
    <section class="panel"><h2>Thresholds</h2><p class="sub">Working assumptions. Tune per client.</p><div class="tbl-wrap"><table><tbody>${Object.entries(r.thresholds).map(([k, v]) => `<tr style="cursor:default"><td>${esc(k.replace(/_/g, ' '))}</td><td class="num">${esc(v)}</td></tr>`).join('')}</tbody></table></div></section>
    <section class="panel"><h2>Risk weights</h2><p class="sub">Score is the strongest weight plus 0.35 of the rest, capped at 100.</p><div class="tbl-wrap"><table><tbody>${r.weights.map(w => `<tr style="cursor:default"><td>${esc(w.label)}</td><td class="muted">${esc(w.ref)}</td><td class="num">${w.weight}</td></tr>`).join('')}</tbody></table></div></section>
  </div>
  <section class="panel"><h2>Known limits</h2><p class="sub"></p><ul class="limits">
    <li>Every bank debit except small bank charges is expected to be a payout. Other recurring debits can raise false alarms until they are added to the ignore list.</li>
    <li>A debit counts as approved only when it matches a payout with an approved status.</li>
    <li>Name matching is a review aid. Expect some false positives on unusual names.</li>
    <li>Only the three files were analysed. Nothing was verified with banks or borrowers, and no flag is a finding of fraud.</li></ul></section></div>`;
}

/* ------------------------------------------------------------ boot */
$('#globalSearch').addEventListener('keydown', e => { if (e.key === 'Enter' && S.r) { S.q = e.target.value; S.band = 'All'; S.code = ''; location.hash = '#findings'; if (S.view === 'findings') viewFindings(); } });
$('#themeBtn').onclick = () => { const t = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark'; document.documentElement.dataset.theme = t; try { localStorage.setItem('hx:theme', t); } catch { } };
$('#resetBtn').onclick = async () => { if (!confirm('Delete the uploaded files and the current results from this computer?')) return; await api('/api/reset', {}); S.r = null; S.files = {}; S.job = 'idle'; chrome(); location.hash = '#start'; route(); toast('Uploaded files deleted'); };
(async () => {
  try { const t = localStorage.getItem('hx:theme'); if (t) document.documentElement.dataset.theme = t; } catch { }
  const st = await api('/api/status');
  if (st.has_result) { S.r = await api('/api/result'); loadReviews(); }
  if (st.state === 'running') { S.job = 'running'; poll(); }
  chrome(); route();
})();
