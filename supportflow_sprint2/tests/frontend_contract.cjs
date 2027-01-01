// Tests the actual frontend JS + live HTTP backend using a minimal DOM test harness.
// This is NOT a real browser/layout test; tests/browser_test.py covers that separately.
const vm=require('node:vm'),fs=require('node:fs'),path=require('node:path'),os=require('node:os'),net=require('node:net'),{spawn}=require('node:child_process'),assert=require('node:assert/strict');
const root=path.resolve(__dirname,'..');
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{
 const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'supportflow-js-'));
 const socket=net.createServer();await new Promise(r=>socket.listen(0,'127.0.0.1',r));const port=socket.address().port;await new Promise(r=>socket.close(r));
 const base='http://127.0.0.1:'+port;
 const child=spawn(process.env.PYTHON||'python3',[path.join(root,'server.py')],{env:{...process.env,SUPPORTFLOW_DB:path.join(tmp,'demo.db'),PORT:String(port)},stdio:'ignore'});
 let passed=0;const check=(condition,label)=>{assert.ok(condition,label);console.log('PASS:',label);passed++};
 try{
  for(let i=0;i<150;i++){try{if((await fetch(base+'/api/health')).ok)break}catch{}if(i===149)throw Error('Server failed to start');await sleep(100)}
  const rows=new Map(),store=new Map();
  class El {
   constructor(){this.innerHTML='';this.textContent='';this.disabled=false;this.isConnected=true;this.classList={add(){},remove(){},toggle(){}};this.value=''}
   addEventListener(){}setAttribute(){}removeAttribute(){}focus(){}querySelector(){return new El}
  }
  const $=key=>{if(!rows.has(key))rows.set(key,new El);return rows.get(key)};
  const ctx=vm.createContext({console,fetch:(url,opts)=>fetch(base+url,opts),URLSearchParams,sessionStorage:{getItem:k=>store.get(k),setItem:(k,v)=>store.set(k,v),removeItem:k=>store.delete(k)},document:{querySelector:$,querySelectorAll:()=>[],addEventListener(){}},location:{pathname:'/',hash:'',reload(){}},history:{replaceState(){}},setTimeout,clearTimeout,FormData});
  const src=fs.readFileSync(path.join(root,'web/app.js'),'utf8');
  // Execute initialization explicitly; skip only the automatic invocation so tests are deterministic.
  vm.runInContext(src.slice(0,src.lastIndexOf('(async()=>{')),ctx);
  const run=s=>vm.runInContext(s,ctx);
  run('renderLogin()');check($('#app').innerHTML.includes('Sign in')&&!$('#app').innerHTML.includes('Team management'),'Logged-out frontend renders only the sign-in screen');
  await run("signIn('/login',{email:'customer@supportflow.demo',password:'Support123!'})");
  check($('#content').innerHTML.includes('Total tickets')&&run('S.stats.total')===4,'Customer dashboard is generated from real database stats');
  check(!$('#app').innerHTML.includes('Team management')&&store.has('sf_sprint2_token'),'Customer navigation restricts admin routes and saves refresh session');
  await run("api('/me','PATCH',{name:'Frontend QA'})");check((await run("api('/me')")).user.name==='Frontend QA','Frontend API client saves profile to real backend');
  run('ticketForm()');check($('#modal').innerHTML.includes('Choose category')&&$('#modal').innerHTML.includes('Submit ticket'),'New-ticket form has real category/priority inputs');
  const ticket=await run("api('/tickets','POST',{title:'Frontend contract ticket',description:'Created through actual JS API helper.',category:'Technical',priority:'High'})");
  await run('load()');run('render()');check(run('S.stats.total')===5&&$('#content').innerHTML.includes('5'),'Dashboard refresh includes newly created ticket');
  await run('openTicket('+ticket.id+')');check($('#modal').innerHTML.includes('Frontend contract ticket')&&$('#modal').innerHTML.includes('Edit ticket')&&$('#modal').innerHTML.includes('Delete ticket'),'Ticket detail renderer and customer CRUD controls');
  await run("api('/tickets/"+ticket.id+"','PATCH',{title:'Updated frontend contract ticket'})");
  const msg=await run("api('/tickets/"+ticket.id+"/messages','POST',{body:'A real reply'})");
  await run('openTicket('+ticket.id+')');check($('#modal').innerHTML.includes('Updated frontend contract ticket')&&$('#modal').innerHTML.includes('A real reply')&&$('#modal').innerHTML.includes('Edit reply'),'Reply and ticket changes display from database');
  await run("api('/tickets/"+ticket.id+"/messages/"+msg.id+"','PATCH',{body:'Edited reply'})");
  await run('openTicket('+ticket.id+')');check($('#modal').innerHTML.includes('Edited reply'),'Reply update renders');
  await run("api('/tickets/"+ticket.id+"/messages/"+msg.id+"','DELETE')");
  run("confirmDelete('Delete reply?','Confirm removal',async()=>{})");check($('#modal').innerHTML.includes('Cancel')&&$('#modal').innerHTML.includes('Delete'),'Destructive action renders a confirmation dialog');
  await run("api('/logout','POST')");run("clearSession();renderLogin()");
  check(!store.has('sf_sprint2_token')&&$('#app').innerHTML.includes('Sign in'),'Frontend logout clears refresh token');
  await run("signIn('/login',{email:'admin@supportflow.demo',password:'Support123!'})");run("navigate('assignments')");
  check($('#content').innerHTML.includes('New assignment')&&$('#content').innerHTML.includes('Current assignments'),'Administrator assignment screen renders real records');
  const a=await run("api('/assignments','POST',{ticket_id:"+ticket.id+",agent_id:2,notes:'Frontend QA assignment'})");
  await run('load()');run("renderAssignments()");check($('#content').innerHTML.includes('Frontend QA assignment'),'Assignment creation reflects in list');
  await run("api('/assignments/"+a.id+"','PATCH',{agent_id:3,notes:'Frontend QA reassignment'})");
  await run('load()');run("renderAssignments()");check($('#content').innerHTML.includes('Frontend QA reassignment'),'Reassignment reflects in list');
  await run("api('/assignments/"+a.id+"','DELETE')");
  await run('load()');run("renderAssignments()");check(!$('#content').innerHTML.includes('Frontend QA reassignment'),'Removed assignment no longer appears');
  await run("api('/tickets/"+ticket.id+"','DELETE')");await run('load()');run("navigate('overview')");check(run('S.stats.total')===20,'Deleting ticket restores real dashboard total');
  console.log('ALL '+passed+' FRONTEND CONTRACT CHECKS PASSED');
 }finally{child.kill();await new Promise(r=>child.once('exit',r));fs.rmSync(tmp,{recursive:true,force:true})}
})().catch(e=>{console.error(e);process.exitCode=1});
