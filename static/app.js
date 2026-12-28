const $=s=>document.querySelector(s);
async function api(path,opts={}){const r=await fetch(path,{headers:{'Content-Type':'application/json'},...opts});
 const d=await r.json().catch(()=>({})); if(!r.ok) throw new Error(d.error||r.status); return d;}
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function bars(title,rows){return `<div class="card"><h3>${esc(title)}</h3>`+rows.map(r=>
 `<div class="row"><span>${esc(r.label)}</span><b>${r.count} (${r.pct}%)</b></div>
  <div class="bar"><i style="width:${r.pct}%"></i></div>`).join('')+'</div>';}
async function load(){
 try{const d=await api('/api/dashboard'),a=d.analytics;
  $('#kpis').innerHTML=[['Sample tickets',a.total],['SLA breach',a.sla_breach_pct+'%'],
   ['Avg resolution',a.avg_resolution_hours+'h'],['Reopen rate',a.reopen_pct+'%'],
   ['Satisfaction',a.avg_satisfaction+'/5']].map(([k,v])=>
   `<div class="card"><div class="big">${esc(v)}</div>${esc(k)}</div>`).join('');
  $('#charts').innerHTML=bars('By category',a.by_category)+bars('By queue',a.by_queue)+
   bars('By priority',a.by_priority)+bars('By channel',a.by_channel);
  const max=Math.max(...a.trend.map(t=>t.count),1);
  $('#trend').innerHTML=a.trend.map(t=>`<i title="${esc(t.day)}: ${t.count}" style="height:${100*t.count/max}%"></i>`).join('');
  $('#forecast').textContent='Forecast: '+JSON.stringify(d.forecast);
  $('#modelCards').innerHTML=Object.entries(d.models).map(([k,v])=>
   `<div class="card"><h3>${esc(k)} model</h3><div class="big">${v.accuracy_pct}%</div>
    hold-out accuracy · train ${v.train_rows} · test ${v.test_rows} (sample)</div>`).join('');
  $('#datasetList').innerHTML=d.datasets.map(x=>`<div class="card"><h3>${esc(x.name)}</h3>
   <p>${esc(x.author)} · ${esc(x.licence)}</p><p>${esc(x.use)}</p>
   <a href="${esc(x.url)}" rel="noopener">Kaggle dataset</a></div>`).join('');
 }catch(e){$('#charts').textContent=e.message;}
 try{const me=await api('/api/me');
  $('#me').textContent=me.user?`Signed in as ${me.user.name} (${me.user.role})`:'Not signed in — dashboard is public sample data.';
  $('#signoutBtn').hidden=!me.user;
  if(me.user){const t=await api('/api/tickets');
   $('#ticketList').innerHTML=t.tickets.length?t.tickets.map(x=>
    `<div class="card"><b>#${x.id} ${esc(x.title)}</b><br>${esc(x.category)} → ${esc(x.queue)} ·
     ${esc(x.priority)} · SLA risk ${x.sla_risk}/100 · ${esc(x.status)}
     ${['Resolved','Closed'].includes(x.status)?'':`<button data-ticket="${x.id}">Mark Triaged</button>`}</div>`).join('')
    :'No saved tickets yet.';
   document.querySelectorAll('[data-ticket]').forEach(b=>b.onclick=async()=>{
    await api('/api/tickets/status',{method:'POST',body:JSON.stringify({ticket_id:+b.dataset.ticket,status:'Triaged'})});load();});
  }
 }catch(e){}
}
function formData(f){return Object.fromEntries(new FormData(f).entries());}
$('#classifyForm').onsubmit=async e=>{e.preventDefault();
 try{$('#classifyOut').textContent=JSON.stringify((await api('/api/classify',
  {method:'POST',body:JSON.stringify(formData(e.target))})).result,null,2);}
 catch(err){$('#classifyOut').textContent=err.message;}};
$('#saveBtn').onclick=async()=>{const d=formData($('#classifyForm'));
 try{const r=await api('/api/tickets',{method:'POST',body:JSON.stringify(d)});
  $('#classifyOut').textContent=r.message+'\n'+JSON.stringify(r.assessment,null,2);load();}
 catch(err){$('#classifyOut').textContent=err.message;}};
for(const [id,path] of [['#signupForm','/api/signup'],['#signinForm','/api/signin'],
 ['#forgotForm','/api/forgot'],['#resetForm','/api/reset']]){
 $(id).onsubmit=async e=>{e.preventDefault();
  try{$('#authOut').textContent=(await api(path,{method:'POST',
   body:JSON.stringify(formData(e.target))})).message;load();}
  catch(err){$('#authOut').textContent=err.message;}};}
$('#signoutBtn').onclick=async()=>{await api('/api/signout',{method:'POST',body:'{}'});load();};
$('#signinBtn').onclick=()=>$('#auth').scrollIntoView();
$('#signupBtn').onclick=()=>$('#auth').scrollIntoView();
$('#reportBtn').onclick=async()=>{try{$('#reportOut').textContent=
 JSON.stringify((await api('/api/report')).report,null,2);}
 catch(err){$('#reportOut').textContent=err.message;}};
$('#chatForm').onsubmit=async e=>{e.preventDefault();
 try{$('#chatOut').textContent=(await api('/api/chat',
  {method:'POST',body:JSON.stringify(formData(e.target))})).answer;}
 catch(err){$('#chatOut').textContent=err.message;}};
load();
