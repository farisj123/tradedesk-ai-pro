const $ = s => document.querySelector(s);
async function api(path, opts = {}) {
  const r = await fetch(path, {headers: {'Content-Type': 'application/json'}, ...opts});
  const d = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(d.error || ('Request failed (' + r.status + ')'));
  return d;
}
const esc = s => String(s).replace(/[&<>"']/g,
  c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));

function bars(title, rows) {
  const max = Math.max(...rows.map(r => r.count), 1);
  return `<div class="card"><h3>${esc(title)}</h3><div class="chart-rows">` + rows.map(r =>
    `<div><div class="row"><span class="row-label">${esc(r.label)}</span>` +
    `<b>${r.count} · ${r.pct}%</b></div>` +
    `<div class="bar" aria-hidden="true"><i style="width:${Math.max(3, 100 * r.count / max)}%"></i></div></div>`
  ).join('') + '</div></div>';
}

function forecastHtml(f) {
  const days = Object.keys(f).find(k => k.startsWith('expected_tickets_next_'));
  const n = days ? days.replace('expected_tickets_next_', '').replace('_days', '') : '7';
  return `<strong>Next ${esc(n)} days (estimate):</strong> ` +
    `${esc(f[days])} tickets expected, about ${esc(f.expected_critical)} critical. ` +
    `<span class="muted">${esc(f.note || '')}</span>`;
}

function priorityPill(label) {
  return `<span class="pill pill-${esc(String(label).toLowerCase())}">${esc(label)}</span>`;
}

function classifyHtml(r, message) {
  const riskClass = r.sla_risk >= 70 ? 'risk-high' : r.sla_risk >= 45 ? 'risk-med' : '';
  const tile = (name, m) =>
    `<div class="result-tile"><small>${name}</small><strong>${esc(m.label)}</strong>` +
    `<span class="conf">${esc(m.confidence)}% confidence</span></div>`;
  return (message ? `<p class="notice">${esc(message)}</p>` : '') +
    `<h3>Classification result</h3><div class="result-grid">` +
    tile('Category', r.category) + tile('Queue', r.queue) +
    `<div class="result-tile"><small>Priority</small><strong>${priorityPill(r.priority.label)}</strong>` +
    `<span class="conf">${esc(r.priority.confidence)}% confidence</span></div></div>` +
    `<p><strong>SLA risk: ${esc(r.sla_risk)}/100</strong> · respond within ` +
    `${esc(r.sla_target_hours)}h · channel ${esc(r.channel)}</p>` +
    `<div class="meter" aria-hidden="true"><i class="${riskClass}" style="width:${esc(r.sla_risk)}%"></i></div>` +
    `<h3>Why</h3><ul class="result-list">` +
    r.reasons.map(x => `<li>${esc(x)}</li>`).join('') + `</ul>` +
    `<h3>Next steps</h3><ol class="result-list">` +
    r.next_steps.map(x => `<li>${esc(x)}</li>`).join('') + `</ol>`;
}

function reportHtml(rep) {
  const a = rep.analytics;
  return `<div class="notice"><strong>Report ready.</strong> ${esc(a.total)} tickets · ` +
    `SLA breach ${esc(a.sla_breach_pct)}% · average resolution ${esc(a.avg_resolution_hours)}h · ` +
    `reopen ${esc(a.reopen_pct)}% · satisfaction ${esc(a.avg_satisfaction)}/5.<br>` +
    forecastHtml(rep.forecast) +
    `<br><span class="muted">Dataset attribution is included in the CSV export. ` +
    `Benchmark figures.</span></div>`;
}

async function load() {
  try {
    const d = await api('/api/dashboard'), a = d.analytics;
    $('#kpis').innerHTML = [
      ['Tickets analysed', a.total],
      ['SLA breach', a.sla_breach_pct + '%'],
      ['Avg resolution', a.avg_resolution_hours + 'h'],
      ['Reopen rate', a.reopen_pct + '%'],
      ['Satisfaction', a.avg_satisfaction + '/5'],
    ].map(([k, v]) =>
      `<div class="kpi"><span class="big">${esc(v)}</span>` +
      `<span class="kpi-label">${esc(k)}</span></div>`).join('');
    $('#charts').innerHTML =
      bars('Tickets by category', a.by_category) +
      bars('Tickets by queue', a.by_queue) +
      bars('Tickets by priority', a.by_priority) +
      bars('Tickets by channel', a.by_channel);
    const max = Math.max(...a.trend.map(t => t.count), 1);
    $('#trend').innerHTML = a.trend.map(t =>
      `<i title="${esc(t.day)}: ${esc(t.count)} tickets" ` +
      `style="height:${Math.max(4, 100 * t.count / max)}%"></i>`).join('');
    $('#forecast').innerHTML = forecastHtml(d.forecast);
    $('#topRisks').innerHTML = (a.top_risks || []).map(r =>
      `<div class="risk-row"><span>${esc(r.category)}</span>` +
      `<span class="risk-count">${esc(r.breaches)} breaches</span></div>`).join('')
      || '<p class="muted">No SLA breaches.</p>';
    const names = {category: 'Category model', queue: 'Queue model', priority: 'Priority model'};
    if ($('#modelCards')) $('#modelCards').innerHTML = Object.entries(d.models).map(([k, v]) =>
      `<div class="card model-card"><h3>${esc(names[k] || k)}</h3>` +
      `<span class="big">${esc(v.accuracy_pct)}%</span>` +
      `<p class="muted">Hold-out accuracy · trained on ${esc(v.train_rows)} · ` +
      `tested on ${esc(v.test_rows)} tickets</p></div>`).join('');
    $('#datasetList').innerHTML = d.datasets.map(x =>
      `<div class="card dataset-card"><h3>${esc(x.name)}</h3>` +
      `<p><span class="licence">${esc(x.licence)}</span> · ${esc(x.author)}</p>` +
      `<p class="muted">${esc(x.use)}</p>` +
      `<a href="${esc(x.url)}" rel="noopener noreferrer">View on Kaggle</a></div>`).join('');
  } catch (e) {
    $('#charts').innerHTML = `<p class="error">Dashboard could not load: ${esc(e.message)}</p>`;
  }
  try {
    const me = await api('/api/me');
    $('#me').textContent = me.user
      ? `Signed in as ${me.user.name} (${me.user.role}).`
      : 'Not signed in — create your account to start capturing leads.';
    $('#signoutBtn').hidden = !me.user;
    $('#signinBtn').hidden = !!me.user;
    if (me.user) loadLeads(); else $('#leadList').innerHTML = '<p class="muted">Sign in to see your booking queue.</p>';
    $('#signupBtn').hidden = !!me.user;
    if (me.user) {
      const t = await api('/api/tickets');
      $('#ticketList').innerHTML = t.tickets.length ? t.tickets.map(x =>
        `<div class="card ticket-card"><div class="ticket-top">` +
        `<strong>#${esc(x.id)} ${esc(x.title)}</strong>${priorityPill(x.priority)}</div>` +
        `<p class="ticket-meta">${esc(x.category)} → ${esc(x.queue)} · ` +
        `SLA risk ${esc(x.sla_risk)}/100 · status <strong>${esc(x.status)}</strong></p>` +
        (['Resolved', 'Closed'].includes(x.status)
          ? '<p class="muted small">Completed — no further actions.</p>'
          : `<div class="form-actions"><button class="btn btn-outline" type="button" ` +
            `data-ticket="${esc(x.id)}">Mark triaged</button></div>`) +
        `</div>`).join('')
        : '<p class="muted">No saved tickets yet. Classify a ticket above and save it.</p>';
      document.querySelectorAll('[data-ticket]').forEach(b => b.onclick = async () => {
        b.disabled = true;
        try {
          await api('/api/tickets/status', {method: 'POST',
            body: JSON.stringify({ticket_id: +b.dataset.ticket, status: 'Triaged'})});
          load();
        } catch (err) { b.disabled = false; $('#ticketList').insertAdjacentHTML(
          'afterbegin', `<p class="error">${esc(err.message)}</p>`); }
      });
    } else {
      $('#ticketList').innerHTML = '<p class="muted">Sign in to see saved tickets.</p>';
    }
  } catch (e) { /* account status is non-blocking */ }
}

const formData = f => Object.fromEntries(new FormData(f).entries());

$('#classifyForm').onsubmit = async e => {
  e.preventDefault();
  $('#classifyOut').innerHTML = '<p class="muted">Classifying…</p>';
  try {
    const r = await api('/api/classify',
      {method: 'POST', body: JSON.stringify(formData(e.target))});
    $('#classifyOut').innerHTML = classifyHtml(r.result);
  } catch (err) {
    $('#classifyOut').innerHTML = `<p class="error">${esc(err.message)}</p>`;
  }
};
$('#saveBtn').onclick = async () => {
  $('#classifyOut').innerHTML = '<p class="muted">Saving…</p>';
  try {
    const r = await api('/api/tickets',
      {method: 'POST', body: JSON.stringify(formData($('#classifyForm')))});
    $('#classifyOut').innerHTML = classifyHtml(r.assessment, r.message);
    load();
  } catch (err) {
    $('#classifyOut').innerHTML = `<p class="error">${esc(err.message)}</p>`;
  }
};
for (const [id, path] of [['#signupForm', '/api/signup'], ['#signinForm', '/api/signin'],
                          ['#verifyForm', '/api/verify'], ['#forgotForm', '/api/forgot'], ['#resetForm', '/api/reset']]) {
  $(id).onsubmit = async e => {
    e.preventDefault();
    try {
      $('#authOut').textContent =
        (await api(path, {method: 'POST', body: JSON.stringify(formData(e.target))})).message;
      load();
    } catch (err) { $('#authOut').textContent = err.message; }
  };
}
$('#signoutBtn').onclick = async () => {
  await api('/api/signout', {method: 'POST', body: '{}'}); load();
};
$('#signinBtn').onclick = () => $('#auth').scrollIntoView({behavior: 'smooth'});
$('#signupBtn').onclick = () => $('#auth').scrollIntoView({behavior: 'smooth'});
$('#reportBtn').onclick = async () => {
  $('#reportOut').innerHTML = '<p class="muted">Preparing report…</p>';
  try {
    $('#reportOut').innerHTML = reportHtml((await api('/api/report')).report);
  } catch (err) {
    $('#reportOut').innerHTML = `<p class="error">${esc(err.message)}</p>`;
  }
};
$('#chatForm').onsubmit = async e => {
  e.preventDefault();
  try {
    $('#chatOut').textContent =
      (await api('/api/chat', {method: 'POST', body: JSON.stringify(formData(e.target))})).answer;
  } catch (err) { $('#chatOut').textContent = err.message; }
};
load();

function leadHtml(r, message) {
  const cls = r.band === 'Hot' ? 'risk-high' : r.band === 'Warm' ? 'risk-med' : '';
  return (message ? `<p class="notice">${esc(message)}</p>` : '') +
    `<h3>${esc(r.band)} lead · ${esc(r.score)}/100</h3>` +
    `<div class="meter" aria-hidden="true"><i class="${cls}" style="width:${esc(r.score)}%"></i></div>` +
    `<p><strong>Auto-reply</strong></p><blockquote class="reply-draft">${esc(r.reply_draft)}</blockquote>` +
    `<h3>Why this score</h3><ul class="result-list">` +
    r.reasons.map(x => `<li>${esc(x)}</li>`).join('') + `</ul>` +
    `<h3>Next steps</h3><ol class="result-list">` +
    r.next_steps.map(x => `<li>${esc(x)}</li>`).join('') + `</ol>`;
}
async function loadLeads() {
  try {
    const t = await api('/api/leads');
    $('#leadList').innerHTML = t.leads.length ? t.leads.map(x =>
      `<div class="card ticket-card"><div class="ticket-top">` +
      `<strong>#${esc(x.id)} ${esc(x.job)}</strong><span class="pill">${esc(x.band)} ${esc(x.score)}/100</span></div>` +
      `<p class="ticket-meta">${esc(x.trade)} · ${esc(x.channel)} · ${esc(x.urgency)}` +
      (x.preferred_time ? ` · ${esc(x.preferred_time)}` : '') +
      ` · status <strong>${esc(x.status)}</strong>` +
      (x.message_status ? ` · reply: ${esc(x.message_status)}` : '') + `</p>` +
      (x.customer_phone || x.customer_email ? `<p class="ticket-meta">${esc(x.customer_name || '')} ${esc(x.customer_phone || x.customer_email || '')}</p>` : '') +
      `<blockquote class="reply-draft">${esc(x.reply_draft)}</blockquote>` +
      (['Won','Lost'].includes(x.status)
        ? '<p class="muted small">Completed — no further actions.</p>'
        : `<div class="form-actions">${['Replied','Booked','Won','Lost'].map(st =>
            `<button class="btn btn-outline" type="button" data-lead="${esc(x.id)}" data-status="${st}">${st}</button>`).join('')}</div>`) +
      `</div>`).join('')
      : '<p class="muted">No leads yet. Write an auto-reply above and save it.</p>';
    document.querySelectorAll('[data-lead]').forEach(b => b.onclick = async () => {
      b.disabled = true;
      try {
        await api('/api/leads/status', {method:'POST',
          body: JSON.stringify({lead_id:+b.dataset.lead, status:b.dataset.status})});
        loadLeads();
      } catch (err) { b.disabled=false; $('#leadList').insertAdjacentHTML('afterbegin', `<p class="error">${esc(err.message)}</p>`); }
    });
  } catch (e) { $('#leadList').innerHTML = `<p class="error">${esc(e.message)}</p>`; }
}
const leadData = () => { const d = formData($('#leadForm')); d.consent = !!$('#leadForm').consent.checked; return d; };
$('#leadForm').onsubmit = async e => {
  e.preventDefault();
  $('#leadOut').innerHTML = '<p class="muted">Writing reply…</p>';
  try { $('#leadOut').innerHTML = leadHtml((await api('/api/lead-assess',{method:'POST',body:JSON.stringify(leadData())})).result); }
  catch (err) { $('#leadOut').innerHTML = `<p class="error">${esc(err.message)}</p>`; }
};
$('#saveLeadBtn').onclick = async () => {
  $('#leadOut').innerHTML = '<p class="muted">Saving…</p>';
  try {
    const r = await api('/api/leads',{method:'POST',body:JSON.stringify(leadData())});
    $('#leadOut').innerHTML = leadHtml(r.assessment, r.message); loadLeads();
  } catch (err) { $('#leadOut').innerHTML = `<p class="error">${esc(err.message)}</p>`; }
};
$('#revenueForm').onsubmit = async e => {
  e.preventDefault();
  try {
    const r = (await api('/api/revenue',{method:'POST',body:JSON.stringify(formData(e.target))})).result;
    const gbp = n => '£' + Number(n).toLocaleString('en-GB');
    $('#revenueOut').innerHTML = `<h3>Revenue at risk</h3><div class="result-grid">` +
      `<div class="result-tile"><small>At risk / month</small><strong>${gbp(r.monthly_at_risk)}</strong></div>` +
      `<div class="result-tile"><small>Recoverable / month</small><strong>${gbp(r.monthly_recoverable)}</strong></div>` +
      `<div class="result-tile"><small>Recoverable / year</small><strong>${gbp(r.yearly_recoverable)}</strong></div></div>` +
      `<p class="muted">${esc(r.note)}</p>`;
  } catch (err) { $('#revenueOut').innerHTML = `<p class="error">${esc(err.message)}</p>`; }
};

document.addEventListener('click', async e => {
  const b = e.target.closest('[data-send]'); if (!b) return;
  b.disabled = true;
  try {
    const r = await api('/api/leads/send', {method:'POST',
      body: JSON.stringify({lead_id:+b.dataset.send, channel:b.dataset.channel})});
    $('#leadOut').innerHTML = `<p class="notice">${esc(r.message)}</p>`; loadLeads();
  } catch (err) { b.disabled = false;
    $('#leadOut').innerHTML = `<p class="error">${esc(err.message)}</p>`; }
});
async function loadIntegrations() {
  try {
    const d = await api('/api/integrations'), s = d.integrations, set = d.settings;
    const row = (name, ok, hint) => `<div class="risk-row"><span>${name}</span>` +
      `<span class="risk-count">${ok ? 'Connected' : 'Keys needed'}</span></div>` +
      (ok ? '' : `<p class="muted small">${hint}</p>`);
    $('#integrationStatus').innerHTML = '<h3>Connection status</h3>' +
      row('Email (Brevo / SMTP)', s.email, 'Set BREVO_API_KEY + BREVO_SENDER_EMAIL, or SMTP_HOST + SMTP_FROM.') +
      row('SMS (Twilio)', s.sms, 'Set TWILIO_ACCOUNT_SID + TWILIO_AUTH_TOKEN + TWILIO_FROM_NUMBER.') +
      row('WhatsApp (Twilio / Meta)', s.whatsapp, 'Set TWILIO_WHATSAPP_FROM, or WHATSAPP_TOKEN + WHATSAPP_PHONE_NUMBER_ID.') +
      row('Database', true, '') + `<p class="muted small">Database: ${esc(s.database)}` +
      `${set.api_key_set ? ' · webhook API key set' : ' · no webhook API key yet'}</p>`;
    const f = $('#settingsForm');
    f.business_name.value = set.business_name; f.business_phone.value = set.business_phone;
    f.auto_reply.checked = set.auto_reply;
  } catch (e) { /* signed out */ }
}
$('#settingsForm').onsubmit = async e => {
  e.preventDefault();
  const d = formData(e.target); d.auto_reply = !!e.target.auto_reply.checked;
  try { $('#apiKeyOut').textContent =
    (await api('/api/settings', {method:'POST', body:JSON.stringify(d)})).message;
    loadIntegrations();
  } catch (err) { $('#apiKeyOut').textContent = err.message; }
};
$('#apiKeyBtn').onclick = async () => {
  try { const r = await api('/api/settings/api-key', {method:'POST', body:'{}'});
    $('#apiKeyOut').textContent = r.message + ' ' + r.api_key; loadIntegrations();
  } catch (err) { $('#apiKeyOut').textContent = err.message; }
};
loadIntegrations();
