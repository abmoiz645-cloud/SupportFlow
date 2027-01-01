'use strict';
const $=s=>document.querySelector(s), esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])), initials=v=>String(v||'?').split(/\s+/).map(x=>x[0]).slice(0,2).join('').toUpperCase();
const icons={grid:'<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>',ticket:'<path d="M3 6h18v4a2 2 0 0 0 0 4v4H3v-4a2 2 0 0 0 0-4z"/><path d="M14 7v2m0 3v2m0 3v1"/>',person:'<circle cx="12" cy="8" r="3"/><path d="M5 21v-3a7 7 0 0 1 14 0v3"/>',team:'<path d="M3 21v-3a6 6 0 0 1 12 0v3m2-11a3 3 0 0 0 0-6m0 10a5 5 0 0 1 4 4v3"/><circle cx="9" cy="7" r="3"/>',cpu:'<rect x="5" y="5" width="14" height="14" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M9 2v3m6-3v3m-6 14v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3"/>',check:'<circle cx="12" cy="12" r="9"/><path d="m8 12 3 3 5-6"/>',clock:'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',alert:'<path d="M12 3 2 21h20z"/><path d="M12 9v4m0 4v1"/>',plus:'<path d="M12 5v14M5 12h14"/>',search:'<circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 4 4"/>',x:'<path d="m6 6 12 12M18 6 6 18"/>',logout:'<path d="M10 17l5-5-5-5m5 5H3m9-9h7a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-7"/>',menu:'<path d="M4 6h16M4 12h16M4 18h16"/>',refresh:'<path d="M20 7v5h-5M4 17v-5h5"/><path d="M5 9a8 8 0 0 1 13-4l2 3M4 16l2 3a8 8 0 0 0 13-4"/>',brain:'<path d="M12 5a4 4 0 0 0-7 3 4 4 0 0 0 0 7 4 4 0 0 0 7 3m0-13a4 4 0 0 1 7 3 4 4 0 0 1 0 7 4 4 0 0 1-7 3m0-13v13M7 10l2 2m8-2-2 2"/>',chart:'<path d="M4 4v16h16M8 15v-3m5 3V8m5 7V5"/>'};
const icon=(key)=>'<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+(icons[key]||icons.grid)+'</svg>';
const pill=v=>'<span class="pill '+esc(String(v||'Queued').toLowerCase().replaceAll(' ','-'))+'">'+esc(v||'Queued')+'</span>';
const tid=id=>'SF-'+String(id).padStart(4,'0');
const fmt=d=>d?new Date(d).toLocaleDateString(undefined,{month:'short',day:'numeric'}):'—';
const roleName=r=>r==='admin'?'Administrator':r==='agent'?'Support agent':'Customer';
function toast(message){const n=$('#toast');n.textContent=message;n.classList.add('show');clearTimeout(toastTimer);toastTimer=setTimeout(()=>n.classList.remove('show'),3400)}
const option=(arr,val,empty)=> (empty!==undefined?'<option value="">'+esc(empty)+'</option>':'')+arr.map(x=>'<option value="'+esc(x)+'" '+(x===val?'selected':'')+'>'+esc(x)+'</option>').join('');
const head=(title,sub,action='')=>'<div class="headline"><div><h1>'+esc(title)+'</h1><p class="sub">'+esc(sub)+'</p></div>'+action+'</div>';
const stat=(label,value,foot,key,color='')=>'<div class="stat"><div class="stat-head">'+esc(label)+'<span class="stat-icon '+color+'">'+icon(key)+'</span></div><div class="stat-val">'+esc(value)+'</div><div class="stat-foot">'+esc(foot)+'</div></div>';
function duration(rows,field){const mins=rows.filter(t=>t[field]).map(t=>Math.max(0,(new Date(t[field])-new Date(t.created_at))/60000));if(!mins.length)return '—';const n=Math.round(mins.reduce((a,b)=>a+b,0)/mins.length);return n<1?'< 1 min':n<60?n+' min':Math.round(n/60*10)/10+' hr'}
function performance(t){if(S.user.role==='customer')return '';const rated=t.filter(x=>x.rating);return '<div class="os-grid"><div class="os-box"><span class="muted">Average first response</span><strong style="font-size:24px">'+esc(duration(t,'first_response_at'))+'</strong><p class="sub">First public staff reply</p></div><div class="os-box"><span class="muted">Average resolution time</span><strong style="font-size:24px">'+esc(duration(t,'resolved_at'))+'</strong><p class="sub">Resolved / closed tickets</p></div><div class="os-box"><span class="muted">Customer satisfaction</span><strong style="font-size:24px">'+(rated.length?(rated.reduce((n,x)=>n+x.rating,0)/rated.length).toFixed(1)+' / 5':'—')+'</strong><p class="sub">'+rated.length+' rated tickets</p></div></div>'}
function table(t){if(!t.length)return '<div class="empty">'+icon('ticket')+'<strong>No tickets found</strong>Try different filters or create a new ticket.</div>';return '<div class="table-scroll"><table><thead><tr><th>Ticket / customer</th><th>Status</th><th>Priority</th><th>Category</th>'+(S.user.role!=='customer'?'<th>Assignee</th>':'')+'<th>Created</th></tr></thead><tbody>'+t.map(x=>'<tr data-ticket="'+x.id+'" tabindex="0" aria-label="Open '+esc(x.title)+'"><td><div class="t-id">'+tid(x.id)+'</div><div class="ticket-title">'+esc(x.title)+'</div><div class="ticket-customer">'+esc(x.customer)+'</div></td><td>'+pill(x.status)+'</td><td>'+pill(x.priority)+'</td><td>'+pill(x.category||'Queued')+'</td>'+(S.user.role!=='customer'?'<td>'+(x.assignee_name?'<div class="person"><span class="avatar">'+esc(initials(x.assignee_name))+'</span>'+esc(x.assignee_name)+'</div>':'<span class="muted">Unassigned</span>')+'</td>':'')+'<td>'+esc(fmt(x.created_at))+'</td></tr>').join('')+'</tbody></table></div><div class="table-foot">Showing '+t.length+' ticket'+(t.length===1?'':'s')+'</div>'}
function bindTable(){document.querySelectorAll('[data-ticket]').forEach(tr=>{tr.onclick=()=>openTicket(+tr.dataset.ticket);tr.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();tr.click()}}})}
const statuses=['Open','In progress','Resolved','Closed'],priorities=['Low','Medium','High','Urgent'];
const S={user:null,token:sessionStorage.getItem('sf_sprint2_token')||'',tickets:[],agents:[],assignments:[],categories:[],stats:null,page:'overview',filter:{q:'',status:'',priority:'',category:'',assignment:''}};
let toastTimer,filterTimer,filterSeq=0;
const userRole=()=>S.user?.role;
const canCreate=()=>['admin','customer'].includes(userRole());
const newButton=()=>canCreate()?'<button class="btn primary" id="new-ticket">'+icon('plus')+'New ticket</button>':'';
const brand=()=>'<div class="brand"><span class="brand-mark">S</span><div>SupportFlow<small>Support workspace</small></div></div>';
const errorHTML=e=>'<div class="error" role="alert">'+esc(e.message||e)+'</div>';
function setError(id,e){const el=$(id);if(el)el.innerHTML=errorHTML(e);else toast(e.message||String(e))}
async function api(path,method='GET',data={}){
  let response;
  try{response=await fetch('/api'+path,{method,headers:{'Content-Type':'application/json','Authorization':'Bearer '+S.token},...(method==='POST'||method==='PATCH'?{body:JSON.stringify(data)}:{})})}
  catch{throw new Error('Cannot reach the server. Start SupportFlow and try again.')}
  const r=await response.json().catch(()=>({error:'Invalid server response.'}));
  if(!response.ok){
    if(response.status===401&&S.user&&!['/login','/register','/logout'].includes(path)){clearSession();renderLogin();toast('Session expired. Please sign in again.')}
    throw new Error(r.error||'Request failed.');
  }
  return r;
}
function clearSession(){sessionStorage.removeItem('sf_sprint2_token');S.token='';S.user=null;S.tickets=[];S.agents=[];S.assignments=[];S.stats=null;S.page='overview';history.replaceState(null,'',location.pathname);closeModal()}
async function load(){
  const role=userRole();
  const [t,c,d,a,as]=await Promise.all([api('/tickets'),api('/categories'),api('/dashboard'),role==='admin'?api('/agents'):Promise.resolve({agents:[]}),role!=='customer'?api('/assignments'):Promise.resolve({assignments:[]})]);
  S.tickets=t.tickets;S.categories=c.categories.map(x=>x.name);S.stats=d;S.agents=a.agents;S.assignments=as.assignments;
}
async function busy(button,fn){
  if(button?.disabled)return;
  const original=button?.innerHTML;
  if(button){button.disabled=true;button.textContent='Please wait…';button.setAttribute('aria-busy','true')}
  try{return await fn()}finally{if(button?.isConnected){button.disabled=false;button.innerHTML=original;button.removeAttribute('aria-busy')}}
}
function renderLogin(register=false){
  $('#app').innerHTML='<div class="login-shell"><section class="login-side">'+brand()+'<div><div class="eyebrow" style="color:#78d1ba">Customer support, organized</div><h1>Better support.<br>Every ticket.</h1><p class="sub">Manage customer requests, assign work and resolve issues in one shared support desk.</p></div><div class="login-preview"><div class="inline"><strong>Support workspace</strong>'+pill('Open')+'</div><p class="sub">Create and track requests, reply to customers, and manage agent assignments.</p></div><p class="smalltext" style="color:#a9c1c0">SupportFlow · Sprint 2</p></section><section class="login-form-wrap"><div class="login-form"><div class="eyebrow">Secure workspace</div><h1>'+(register?'Create your account':'Welcome back')+'</h1><p class="sub">'+(register?'Register as a customer.':'Sign in to access your support workspace.')+'</p><form id="login-form">'+(register?'<div class="field"><label for="name">Full name</label><input id="name" name="name" required minlength="2" maxlength="70"></div>':'')+'<div class="field"><label for="email">Email</label><input id="email" name="email" type="email" autocomplete="username" required placeholder="you@example.com"></div><div class="field"><label for="password">Password</label><input id="password" name="password" type="password" required minlength="8" maxlength="128" autocomplete="'+(register?'new-password':'current-password')+'"></div><div id="login-error"></div><button class="btn primary" type="submit">'+(register?'Create account':'Sign in')+'</button></form><p class="switch">'+(register?'Already registered? <a id="switch" href="#">Sign in</a>':'New customer? <a id="switch" href="#">Create an account</a>')+'</p><div class="demo-options"><strong>Demo accounts</strong><p class="smalltext muted">Fictional local data · password: Support123!</p><div class="inline"><button class="btn" data-demo="admin">Admin</button><button class="btn" data-demo="agent">Agent</button><button class="btn" data-demo="customer">Customer</button></div></div></div></section></div>';
  $('#switch').onclick=e=>{e.preventDefault();renderLogin(!register)};
  $('#login-form').onsubmit=e=>{e.preventDefault();const form=e.currentTarget;busy(form.querySelector('button'),async()=>{try{await signIn(register?'/register':'/login',Object.fromEntries(new FormData(form)))}catch(err){setError('#login-error',err)}})};
  document.querySelectorAll('[data-demo]').forEach(b=>b.onclick=()=>busy(b,async()=>{try{await signIn('/login',{email:b.dataset.demo+'@supportflow.demo',password:'Support123!'})}catch(e){setError('#login-error',e)}}));
}
async function signIn(path,data){
  const r=await api(path,'POST',data);S.token=r.token;S.user=r.user;sessionStorage.setItem('sf_sprint2_token',r.token);
  try{await load();S.page='overview';render();toast('Signed in successfully')}catch(e){clearSession();throw e}
}
const navs=()=>[['overview','grid','Overview'],['tickets','ticket',userRole()==='customer'?'My tickets':userRole()==='agent'?'Assigned tickets':'All tickets'],...(userRole()!=='customer'?[['assignments','person',userRole()==='admin'?'Assignments':'My assignments']]:[]),...(userRole()==='admin'?[['team','team','Team management'],['os','cpu','OS monitor']]:[]),['profile','person','My profile']];
function render(){
  if(!S.user){renderLogin();return}
  if(!navs().some(n=>n[0]===S.page))S.page='overview';
  history.replaceState(null,'','#'+S.page);
  $('#app').innerHTML='<div class="shell"><aside class="sidebar" id="sidebar">'+brand()+'<div><div class="side-label">Workspace</div><nav class="side-nav">'+navs().map(([k,i,l])=>'<button class="nav-btn '+(S.page===k?'active':'')+'" data-page="'+k+'">'+icon(i)+esc(l)+(k==='tickets'?'<span class="nav-count">'+S.stats.active+'</span>':'')+'</button>').join('')+'</nav></div><div class="side-bottom"><div class="mode-note"><strong>● Backend connected</strong>SQLite · Sprint 2</div><div class="account"><div class="avatar">'+esc(initials(S.user.name))+'</div><div class="who"><b>'+esc(S.user.name)+'</b><small>'+esc(roleName(userRole()))+'</small></div><button class="logout" id="logout" title="Sign out" aria-label="Sign out">'+icon('logout')+'</button></div></div></aside><div><header class="topbar"><button id="mobile" class="icon-btn mobile-menu" aria-label="Menu">'+icon('menu')+'</button><div class="crumb">Workspace &nbsp;/&nbsp; <strong>'+esc(navs().find(x=>x[0]===S.page)?.[2])+'</strong></div><div class="top-actions"><span class="date">'+esc(new Date().toLocaleDateString(undefined,{weekday:'short',month:'short',day:'numeric'}))+'</span><button class="btn" id="refresh" aria-label="Refresh">'+icon('refresh')+'<span class="btn-label">Refresh</span></button>'+(canCreate()?'<button class="btn primary" id="top-new">'+icon('plus')+'<span class="btn-label">New ticket</span></button>':'')+'</div></header><main class="main" id="content"></main></div></div>';
  $('#logout').onclick=()=>busy($('#logout'),async()=>{try{await api('/logout','POST');clearSession();renderLogin();toast('Signed out')}catch(e){clearSession();renderLogin();toast('Signed out locally. Server session could not be confirmed revoked.')}});
  $('#mobile').onclick=()=>$('#sidebar').classList.toggle('visible');
  $('#refresh').onclick=()=>busy($('#refresh'),async()=>{try{await load();await renderPage();toast('Workspace refreshed')}catch(e){toast(e.message)}});
  $('#top-new')?.addEventListener('click',()=>ticketForm());
  document.querySelectorAll('[data-page]').forEach(b=>b.onclick=()=>navigate(b.dataset.page));
  renderPage();
}
function navigate(page){if(!S.user||!navs().some(n=>n[0]===page))return;S.page=page;S.filter={q:'',status:'',priority:'',category:'',assignment:''};clearTimeout(filterTimer);filterSeq++;closeModal();render()}
function dashboard(){
 const t=S.tickets,d=S.stats,counts=S.categories.map(c=>d.categories[c]||0),max=Math.max(1,...counts),seq=statuses.map(s=>d.statuses[s]||0),colors=['#57a2e0','#e7aa5a','#329f88','#9daab3'];let current=0;
 const stops=seq.map((n,i)=>{const a=current;current+=n/Math.max(1,d.total)*100;return colors[i]+' '+a+'% '+current+'%'}).join(',');
 return head('Overview','Welcome back, '+S.user.name.split(' ')[0]+'. Here is your support activity.',newButton())+
 '<div class="stats">'+stat('Total tickets',d.total,'All accessible requests','ticket')+stat('Active tickets',d.active,'Open and in progress','clock','blue')+stat('Resolved',d.resolved,(d.total?Math.round(d.resolved/d.total*100):0)+'% resolution rate','check')+stat('High priority',d.high_priority,'Needs attention','alert','orange')+'</div>'+
 '<div class="charts"><section class="panel"><div class="panel-h"><h2>Tickets by category</h2></div><div class="chart-inner">'+S.categories.map((c,i)=>'<div class="bar-line"><span>'+esc(c)+'</span><div class="bar-track"><div class="bar" style="width:'+counts[i]/max*100+'%"></div></div><b>'+counts[i]+'</b></div>').join('')+'</div></section><section class="panel"><div class="panel-h"><h2>Ticket status</h2></div><div class="distribution"><div class="donut" style="background:'+(d.total?'conic-gradient('+stops+')':'#e8edf0')+'"><div class="donut-center"><b>'+d.total+'</b><span>Tickets</span></div></div><div class="legend">'+statuses.map((s,i)=>'<div class="legend-line"><span class="legend-dot" style="background:'+colors[i]+'"></span>'+esc(s)+'<b>'+seq[i]+'</b></div>').join('')+'</div></div></section></div>'+performance(t)+tablePanel('Recent tickets',t.slice(0,6),false)
}
function tablePanel(title,t,filters=true){
 return '<section class="panel"><div class="panel-h"><h2>'+esc(title)+'</h2>'+(filters?'':'<button class="btn" id="view-all">View all</button>')+'</div>'+
 (filters?'<div class="filters"><div class="search">'+icon('search')+'<input id="q" aria-label="Search tickets" placeholder="Search tickets..." value="'+esc(S.filter.q)+'"></div><select class="select" id="status-filter" aria-label="Status">'+option(statuses,S.filter.status,'All statuses')+'</select><select class="select" id="priority-filter" aria-label="Priority">'+option(priorities,S.filter.priority,'All priorities')+'</select><select class="select" id="category-filter" aria-label="Category">'+option(S.categories,S.filter.category,'All categories')+'</select>'+(userRole()==='admin'?'<select class="select" id="assignment-filter" aria-label="Assignment">'+option(['Unassigned','Assigned'],S.filter.assignment,'All assignments')+'</select>':'')+'<button class="btn" id="reset-filters">Clear</button></div>':'')+'<div id="ticket-table">'+table(t)+'</div></section>'
}
async function applyFilters(){
 const seq=++filterSeq;const el=$('#ticket-table');if(!el)return;el.innerHTML='<div class="empty" role="status">Loading tickets…</div>';
 try{const q=new URLSearchParams(Object.entries(S.filter).filter(([k,v])=>v.trim()).map(([k,v])=>[k,v.trim()]));
 const r=await api('/tickets?'+q);if(seq!==filterSeq||S.page!=='tickets'||!el.isConnected)return;el.innerHTML=table(r.tickets);bindTable()}
 catch(e){if(seq===filterSeq&&el.isConnected)el.innerHTML=errorHTML(e)}
}
function bindFilters(){
 for(const [id,key] of [['q','q'],['status-filter','status'],['priority-filter','priority'],['category-filter','category'],['assignment-filter','assignment']]){
  const el=$('#'+id);if(el)el.addEventListener(key==='q'?'input':'change',()=>{S.filter[key]=el.value;clearTimeout(filterTimer);if(key==='q')filterTimer=setTimeout(applyFilters,220);else applyFilters()});
 }
 $('#reset-filters').onclick=()=>navigate('tickets');
}
async function renderPage(){
 if(!S.user||!$('#content'))return;const c=$('#content');
 if(S.page==='overview'){c.innerHTML=dashboard();$('#view-all').onclick=()=>navigate('tickets');$('#new-ticket')?.addEventListener('click',()=>ticketForm());bindTable()}
 else if(S.page==='tickets'){c.innerHTML=head(navs().find(x=>x[0]==='tickets')[2],'Manage, track and resolve support requests.',newButton())+tablePanel('Ticket inbox',S.tickets);$('#new-ticket')?.addEventListener('click',()=>ticketForm());bindFilters();bindTable();if(Object.values(S.filter).some(Boolean))await applyFilters()}
 else if(S.page==='assignments'){renderAssignments()}
 else if(S.page==='team'){c.innerHTML=head('Team management','Manage support agents.','<button id="add-agent" class="btn primary">'+icon('plus')+'Add agent</button>')+'<section class="panel"><div class="panel-h"><h2>Support team</h2></div><div class="table-scroll"><table><thead><tr><th>Name</th><th>Email</th><th>Assigned</th><th>Resolved</th></tr></thead><tbody>'+S.agents.map(a=>'<tr><td><div class="person"><span class="avatar">'+esc(initials(a.name))+'</span><b>'+esc(a.name)+'</b></div></td><td>'+esc(a.email)+'</td><td>'+S.tickets.filter(t=>t.assignee===a.id).length+'</td><td>'+S.tickets.filter(t=>t.assignee===a.id&&['Resolved','Closed'].includes(t.status)).length+'</td></tr>').join('')+'</tbody></table></div></section>';$('#add-agent').onclick=addAgent}
 else if(S.page==='profile'){
 c.innerHTML=head('My profile','Update your personal information.')+'<section class="panel profile-box"><h2>Account details</h2><form id="profile-form"><div class="field"><label for="profile-name">Display name</label><input id="profile-name" name="name" required minlength="2" maxlength="70" value="'+esc(S.user.name)+'"></div><div class="field"><label for="profile-email">Email</label><input id="profile-email" name="email" type="email" required value="'+esc(S.user.email)+'"></div><div class="field"><label>Role</label><input disabled value="'+esc(roleName(userRole()))+'"></div><div id="profile-error"></div><button class="btn primary">Save changes</button></form></section>';
 $('#profile-form').onsubmit=e=>{e.preventDefault();const f=e.currentTarget;busy(f.querySelector('button'),async()=>{try{S.user=(await api('/me','PATCH',Object.fromEntries(new FormData(f)))).user;await load();render();toast('Profile saved')}catch(err){setError('#profile-error',err)}})};
 }else if(S.page==='os')await renderOS()
}
function modal(content){$('#modal').innerHTML='<div class="modal-backdrop" id="backdrop"><section class="modal-box" role="dialog" aria-modal="true">'+content+'</section></div>';$('#backdrop').onclick=e=>{if(e.target===e.currentTarget)closeModal()};$('#modal-close')?.addEventListener('click',closeModal)}
function closeModal(){$('#modal').innerHTML=''}
const closeButton='<button class="icon-btn" id="modal-close" aria-label="Close">'+icon('x')+'</button>';
function modalHead(t){return '<div class="modal-title"><h2>'+esc(t)+'</h2>'+closeButton+'</div>'}
function formActions(label){return '<div id="form-error"></div><div class="modal-actions"><button type="button" class="btn" id="cancel">Cancel</button><button type="submit" class="btn primary">'+esc(label)+'</button></div>'}
function bindModal(formId,fn,cancel=closeModal){
 $('#cancel').onclick=cancel;
 $(formId).onsubmit=e=>{e.preventDefault();const f=e.currentTarget;busy(f.querySelector('[type=submit]'),async()=>{try{await fn(new FormData(f))}catch(err){setError('#form-error',err)}})};
}
function ticketForm(t=null){
 modal(modalHead(t?'Edit ticket':'Create a ticket')+'<form id="ticket-form"><div class="field"><label for="title">Title</label><input id="title" name="title" required minlength="3" maxlength="140" value="'+esc(t?.title||'')+'" placeholder="e.g. Unable to sign in"></div><div class="field"><label for="description">Description</label><textarea id="description" name="description" required minlength="5" maxlength="5000">'+esc(t?.description||'')+'</textarea></div><div class="controls"><div class="field"><label for="category">Category</label><select id="category" name="category" required>'+option(S.categories,t?.category||'','Choose category')+'</select></div><div class="field"><label for="priority">Priority</label><select id="priority" name="priority">'+option(priorities,t?.priority||'Medium')+'</select></div></div><div class="field"><label for="file">Screenshot (optional)</label><input id="file" name="file" type="file" accept="image/png,image/jpeg,image/webp,image/gif"><small>Up to 2 MB.</small></div>'+(t?.attachment?'<label class="inline smalltext"><input type="checkbox" name="remove">Remove existing screenshot</label>':'')+formActions(t?'Save changes':'Submit ticket')+'</form>');
 bindModal('#ticket-form',async f=>{
  const file=f.get('file'),d={title:f.get('title'),description:f.get('description'),category:f.get('category'),priority:f.get('priority')};
  if(file?.size){if(file.size>2*1024*1024||!['image/png','image/jpeg','image/webp','image/gif'].includes(file.type))throw new Error('Choose a supported image up to 2 MB.');d.attachment=await new Promise((res,rej)=>{const reader=new FileReader();reader.onload=()=>res(reader.result);reader.onerror=()=>rej(new Error('Unable to read the file.'));reader.readAsDataURL(file)})}
  else if(f.get('remove'))d.attachment=null;
  const r=await api(t?'/tickets/'+t.id:'/tickets',t?'PATCH':'POST',d);
  await load();render();toast(t?'Ticket updated':'Ticket '+tid(r.id)+' created');await openTicket(t?.id||r.id);
 },t?()=>openTicket(t.id):closeModal)
}
function confirmDelete(title,description,fn,cancel=closeModal){
 modal(modalHead(title)+'<p class="sub">'+esc(description)+'</p><form id="delete-form"><div id="form-error"></div><div class="modal-actions"><button id="cancel" class="btn" type="button">Cancel</button><button type="submit" class="btn danger">Delete</button></div></form>');bindModal('#delete-form',fn,cancel);
}
async function openTicket(id){
 modal(modalHead('Ticket details')+'<div class="empty" role="status">Loading ticket…</div>');
 try{const d=await api('/tickets/'+id);renderDrawer(d)}catch(e){closeModal();toast(e.message)}
}
function renderDrawer({ticket:t,messages}){
 const staff=userRole()!=='customer',canEdit=userRole()!=='agent',assignment=S.assignments.find(a=>a.ticket_id===t.id);
 $('#modal').innerHTML='<div class="drawer-backdrop" id="drawer-bg"><section class="drawer" role="dialog" aria-modal="true" aria-label="Ticket details"><header class="drawer-head"><div><div class="t-id">'+tid(t.id)+'</div><strong>Ticket details</strong></div>'+closeButton+'</header><div class="drawer-body"><div class="drawer-card"><div class="tags">'+pill(t.status)+pill(t.priority)+pill(t.category)+'</div><h2 class="drawer-title">'+esc(t.title)+'</h2><div class="person"><div class="avatar">'+esc(initials(t.customer))+'</div><div><b>'+esc(t.customer)+'</b><div class="smalltext muted">'+esc(t.customer_email)+' · '+esc(fmt(t.created_at))+'</div></div></div><p class="description">'+esc(t.description)+'</p>'+(t.attachment&&/^data:image\/(png|jpeg|webp|gif);base64,[A-Za-z0-9+/=]+$/.test(t.attachment)?'<img class="attachment" alt="Customer screenshot" src="'+esc(t.attachment)+'">':'')+
 (canEdit?'<div class="inline"><button class="btn" id="edit-ticket">Edit ticket</button><button class="btn danger-outline" id="delete-ticket">Delete ticket</button></div>':'')+
 (staff?'<form id="status-form"><div class="controls"><div class="field"><label for="d-status">Status</label><select id="d-status" name="status">'+option(statuses,t.status)+'</select></div><div class="field"><label for="d-priority">Priority</label><select id="d-priority" name="priority">'+option(priorities,t.priority)+'</select></div></div><button type="submit" class="btn primary">Save status</button></form>':'')+'</div>'+
 '<div class="drawer-card assignment-card"><h3>Assignment</h3><p class="sub">'+(t.assignee_name?'Assigned to '+esc(t.assignee_name):'Not assigned yet')+'</p>'+(userRole()==='admin'?'<div class="inline"><button class="btn primary" id="assign-ticket">'+(assignment?'Edit assignment':'Assign ticket')+'</button>'+(assignment?'<button class="btn danger-outline" id="remove-assignment">Remove assignment</button>':'')+'</div>':'')+'</div>'+
 '<div class="drawer-card conversation-card"><div class="inline" style="justify-content:space-between"><h3>Conversation</h3><span class="smalltext muted">'+messages.length+' messages</span></div>'+
 (messages.length?messages.map(m=>'<div class="message '+(m.internal?'internal':'')+'"><div class="message-top"><b>'+esc(m.author_name)+' '+(m.internal?'<span class="pill medium">Internal note</span>':'')+'</b><small>'+esc(fmt(m.created_at))+'</small></div><p>'+esc(m.body)+'</p><div class="inline message-actions">'+(m.author===S.user.id?'<button class="btn small-btn" data-edit-reply="'+m.id+'">Edit reply</button>':'')+(m.author===S.user.id||userRole()==='admin'?'<button class="btn small-btn danger-outline" data-delete-reply="'+m.id+'">Delete reply</button>':'')+'</div></div>').join(''):'<p class="sub">No replies yet.</p>')+
 '<form id="message-form"><div class="field"><label for="reply">Write a reply</label><textarea id="reply" name="body" required maxlength="5000" placeholder="Type your message…"></textarea></div>'+(staff?'<label class="smalltext inline" style="margin-bottom:12px"><input type="checkbox" name="internal">Internal note (staff only)</label>':'')+'<div id="reply-error"></div><button type="submit" class="btn primary">Send message</button></form></div>'+
 (!staff&&['Resolved','Closed'].includes(t.status)?'<div class="drawer-card"><h3>How was your support experience?</h3><form id="rating-form"><div class="field"><label>Rating out of 5</label><select name="rating">'+[1,2,3,4,5].map(n=>'<option '+(n===(t.rating||5)?'selected':'')+'>'+n+'</option>').join('')+'</select></div><button type="submit" class="btn primary">Save rating</button></form></div>':t.rating?'<div class="drawer-card"><h3>Customer satisfaction</h3><p>'+t.rating+' / 5</p></div>':'')+'</div></section></div>';
 $('#modal-close').onclick=closeModal;$('#drawer-bg').onclick=e=>{if(e.target===e.currentTarget)closeModal()};
 $('#edit-ticket')?.addEventListener('click',()=>ticketForm(t));
 $('#delete-ticket')?.addEventListener('click',()=>confirmDelete('Delete '+tid(t.id)+'?','The ticket, its replies and its assignment will be permanently removed.',async()=>{await api('/tickets/'+t.id,'DELETE');closeModal();await load();render();toast('Ticket deleted')},()=>openTicket(t.id)));
 const update=async data=>{await api('/tickets/'+t.id,'PATCH',data);await load();renderPage();await openTicket(t.id);toast('Ticket updated')};
 $('#status-form')?.addEventListener('submit',e=>{e.preventDefault();let f=e.currentTarget;busy(f.querySelector('button'),async()=>{try{await update(Object.fromEntries(new FormData(f)))}catch(e){toast(e.message)}})});
 $('#rating-form')?.addEventListener('submit',e=>{e.preventDefault();let f=e.currentTarget;busy(f.querySelector('button'),async()=>{try{await update({rating:+new FormData(f).get('rating')})}catch(e){toast(e.message)}})});
 $('#assign-ticket')?.addEventListener('click',()=>assignmentForm(assignment||null,t.id));
 $('#remove-assignment')?.addEventListener('click',()=>removeAssignment(assignment,t.id));
 $('#message-form').onsubmit=e=>{e.preventDefault();const f=e.currentTarget;busy(f.querySelector('button'),async()=>{try{const d=new FormData(f);await api('/tickets/'+t.id+'/messages','POST',{body:d.get('body'),internal:d.get('internal')==='on'});await load();renderPage();await openTicket(t.id);toast('Reply sent')}catch(err){setError('#reply-error',err)}})};
 document.querySelectorAll('[data-edit-reply]').forEach(b=>b.onclick=()=>editReply(t.id,messages.find(x=>x.id===+b.dataset.editReply)));
 document.querySelectorAll('[data-delete-reply]').forEach(b=>b.onclick=()=>{const mid=+b.dataset.deleteReply;confirmDelete('Delete reply?','This reply will be permanently removed.',async()=>{await api('/tickets/'+t.id+'/messages/'+mid,'DELETE');await load();renderPage();await openTicket(t.id);toast('Reply deleted')},()=>openTicket(t.id))});
}
function editReply(tid,m){
 modal(modalHead('Edit reply')+'<form id="edit-reply-form"><div class="field"><label for="edit-body">Reply</label><textarea id="edit-body" name="body" required maxlength="5000">'+esc(m.body)+'</textarea></div>'+formActions('Save reply')+'</form>');
 bindModal('#edit-reply-form',async f=>{await api('/tickets/'+tid+'/messages/'+m.id,'PATCH',{body:f.get('body')});await load();renderPage();await openTicket(tid);toast('Reply updated')},()=>openTicket(tid));
}
function renderAssignments(){
 const admin=userRole()==='admin';
 $('#content').innerHTML=head(admin?'Assignments':'My assignments',admin?'Assign and reassign tickets to the support team.':'Requests assigned to your account.',admin?'<button id="new-assignment" class="btn primary">'+icon('plus')+'New assignment</button>':'')+'<section class="panel"><div class="panel-h"><h2>Current assignments</h2></div>'+(S.assignments.length?'<div class="table-scroll"><table><thead><tr><th>Ticket</th><th>Agent</th><th>Status</th><th>Notes</th><th>Assigned</th>'+(admin?'<th>Actions</th>':'')+'</tr></thead><tbody>'+S.assignments.map(a=>'<tr><td><button class="link-btn" data-assigned-ticket="'+a.ticket_id+'"><span class="t-id">'+tid(a.ticket_id)+'</span><br>'+esc(a.title)+'</button></td><td>'+esc(a.agent_name)+'</td><td>'+pill(a.status)+'</td><td class="assignment-notes">'+esc(a.notes||'—')+'</td><td>'+esc(fmt(a.created_at))+'</td>'+(admin?'<td><div class="inline"><button class="btn small-btn" data-edit-assignment="'+a.id+'">Edit</button><button class="btn small-btn danger-outline" data-remove-assignment="'+a.id+'">Remove</button></div></td>':'')+'</tr>').join('')+'</tbody></table></div>':'<div class="empty"><strong>No assignments yet</strong></div>')+'</section>';
 $('#new-assignment')?.addEventListener('click',()=>assignmentForm());document.querySelectorAll('[data-assigned-ticket]').forEach(b=>b.onclick=()=>openTicket(+b.dataset.assignedTicket));
 document.querySelectorAll('[data-edit-assignment]').forEach(b=>b.onclick=()=>assignmentForm(S.assignments.find(a=>a.id===+b.dataset.editAssignment)));
 document.querySelectorAll('[data-remove-assignment]').forEach(b=>b.onclick=()=>removeAssignment(S.assignments.find(a=>a.id===+b.dataset.removeAssignment)));
}
function assignmentForm(a=null,fromTicket=null){
 const selected=a?.ticket_id||fromTicket;
 const candidates=a?S.tickets.filter(t=>t.id===a.ticket_id):S.tickets.filter(t=>!t.assignee);
 modal(modalHead(a?'Edit assignment':'Assign ticket')+'<form id="assignment-form"><div class="field"><label for="assign-ticket-id">Ticket</label><select id="assign-ticket-id" name="ticket_id" required '+(a?'disabled':'')+'><option value="">Select ticket</option>'+candidates.map(t=>'<option value="'+t.id+'" '+(selected===t.id?'selected':'')+'>'+esc(tid(t.id)+' · '+t.title)+'</option>').join('')+'</select></div><div class="field"><label for="agent-id">Support agent</label><select id="agent-id" name="agent_id" required><option value="">Select agent</option>'+S.agents.map(u=>'<option value="'+u.id+'" '+(u.id===a?.agent_id?'selected':'')+'>'+esc(u.name)+'</option>').join('')+'</select></div><div class="field"><label for="assignment-notes">Notes (optional)</label><textarea id="assignment-notes" name="notes" maxlength="500">'+esc(a?.notes||'')+'</textarea></div>'+formActions(a?'Save assignment':'Assign ticket')+'</form>');
 bindModal('#assignment-form',async f=>{const d={agent_id:+f.get('agent_id'),notes:f.get('notes')};if(!a)d.ticket_id=+f.get('ticket_id');await api(a?'/assignments/'+a.id:'/assignments',a?'PATCH':'POST',d);await load();render();toast(a?'Assignment updated':'Ticket assigned');if(fromTicket)await openTicket(fromTicket);else closeModal()},fromTicket?()=>openTicket(fromTicket):closeModal);
}
function removeAssignment(a,fromTicket=null){confirmDelete('Remove assignment?','The ticket will remain in the inbox, but the agent will no longer have access.',async()=>{await api('/assignments/'+a.id,'DELETE');await load();render();toast('Assignment removed');if(fromTicket)await openTicket(fromTicket);else closeModal()},fromTicket?()=>openTicket(fromTicket):closeModal)}
function addAgent(){
 modal(modalHead('Add support agent')+'<form id="agent-form"><div class="field"><label for="agent-name">Full name</label><input id="agent-name" name="name" required minlength="2" maxlength="70"></div><div class="field"><label for="agent-email">Email</label><input id="agent-email" name="email" type="email" required></div><div class="field"><label for="agent-password">Temporary password</label><input id="agent-password" name="password" type="password" required minlength="8" maxlength="128"></div>'+formActions('Create agent')+'</form>');
 bindModal('#agent-form',async f=>{await api('/agents','POST',Object.fromEntries(f));closeModal();await load();render();toast('Agent added')})
}
async function renderOS(){
 const c=$('#content');c.innerHTML=head('OS monitor','Actual threaded server operations and a synchronization experiment.')+'<div class="empty">Loading server events…</div>';
 try{const d=await api('/os');if(S.page!=='os')return;c.innerHTML=head('OS monitor','Actual threaded server operations and synchronization.')+'<section class="panel" style="margin-bottom:18px"><div class="panel-h"><div><h2>Race condition demonstration</h2><p class="sub">Two threads increment a disposable counter.</p></div><button id="race-test" class="btn primary">Run test</button></div><div id="race-result" style="padding:0 20px 20px" class="smalltext muted">Compare execution with and without a mutex.</div></section><section class="panel"><div class="panel-h"><h2>Recent database operations</h2><button class="btn" id="os-refresh">Refresh</button></div>'+(d.events.length?'<div class="table-scroll"><table><thead><tr><th>Time</th><th>Thread</th><th>Action</th><th>Endpoint</th></tr></thead><tbody>'+d.events.map(e=>'<tr><td>'+esc(e.time.slice(11,19))+'</td><td>'+esc(e.worker)+'</td><td>'+esc(e.kind)+'</td><td>'+esc(e.detail)+'</td></tr>').join('')+'</tbody></table></div>':'<div class="empty">No operations recorded yet.</div>')+'</section>';$('#os-refresh').onclick=renderOS;$('#race-test').onclick=()=>busy($('#race-test'),async()=>{try{const r=await api('/os/race','POST');$('#race-result').textContent='Without mutex: '+r.unsafe+' / 2 · With mutex: '+r.safe+' / 2'}catch(e){toast(e.message)}})}catch(e){if(c.isConnected)c.innerHTML=errorHTML(e)}
}
document.addEventListener('keydown',e=>{if(e.key==='Escape')closeModal()});
(async()=>{
 $('#app').innerHTML='<div class="empty" role="status">Connecting to SupportFlow…</div>';
 try{const health=await api('/health');if(health.sprint!==2)throw new Error('Start the Sprint 2 backend.');
 if(S.token){try{S.user=(await api('/me')).user;await load();S.page=location.hash.slice(1)||'overview';render();return}catch(e){clearSession()}}
 renderLogin();
 }catch(e){$('#app').innerHTML='<div class="empty"><strong>SupportFlow server unavailable</strong><p>'+esc(e.message)+'</p><p>Run START_WINDOWS.bat or python server.py, then open http://127.0.0.1:8000.</p><button class="btn primary" id="retry">Retry</button></div>';$('#retry').onclick=()=>location.reload()}
})();
