"""End-to-end integration suite; uses a disposable database and a real HTTP server."""
import json,os,pathlib,socket,subprocess,sys,tempfile,time,urllib.request,urllib.error,sqlite3
from concurrent.futures import ThreadPoolExecutor
ROOT=pathlib.Path(__file__).resolve().parents[1]
passed=0
def check(condition,label):
    global passed
    assert condition,label
    passed+=1;print('PASS:',label,flush=True)
def run():
    with tempfile.TemporaryDirectory() as tmp:
        dbpath=pathlib.Path(tmp)/'test.db'
        with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
        env=dict(os.environ,SUPPORTFLOW_DB=str(dbpath),PORT=str(port))
        log=pathlib.Path(tmp)/'server.log'
        def start():
            with log.open('a') as f:p=subprocess.Popen([sys.executable,str(ROOT/'server.py')],env=env,stdout=f,stderr=f)
            for _ in range(150):
                if p.poll() is not None:raise RuntimeError(log.read_text())
                try:req('/health');return p
                except Exception:time.sleep(.1)
            p.terminate();p.wait();raise RuntimeError('Server startup timed out: '+log.read_text())
        def req(path,method='GET',data=None,token='',expected=200):
            r=urllib.request.Request(f'http://127.0.0.1:{port}/api'+path,data=json.dumps(data).encode() if data is not None else None,method=method,headers={'Content-Type':'application/json','Authorization':'Bearer '+token})
            try:
                with urllib.request.urlopen(r,timeout=12) as res:status,body=res.status,json.loads(res.read())
            except urllib.error.HTTPError as e:status,body=e.code,json.loads(e.read())
            assert status==expected,(method,path,status,body,expected)
            return body
        def login(role):return req('/login','POST',{'email':role+'@supportflow.demo','password':'Support123!'})['token']
        p=start()
        try:
            with sqlite3.connect(dbpath) as cx:
                counts={name:cx.execute('SELECT COUNT(*) FROM '+name).fetchone()[0] for name in ['users','categories','tickets','messages','assignments','sessions']}
                print('Initial database counts:',counts,flush=True)
                check(all(counts[k]>=10 for k in ['users','categories','tickets','messages','assignments']),'Five related main tables each contain 10+ realistic seeded records')
                check(cx.execute('PRAGMA foreign_key_check').fetchall()==[],'Relational data passes foreign-key integrity check')
                check(all(x[0].startswith('pbkdf2_sha256$') for x in cx.execute('SELECT password FROM users')),'Passwords stored as salted hashes')
            for path in ['/me','/tickets','/tickets/1','/assignments','/dashboard','/agents','/categories','/os']:
                req(path,expected=401)
            check(True,'All private endpoints reject unauthenticated requests')
            req('/login','POST',{'email':'customer@supportflow.demo','password':'wrong'},expected=401)
            admin,agent,omar,customer,riley=map(login,['admin','agent','omar','customer','riley'])
            check(req('/me',token=admin)['user']['role']=='admin' and req('/me',token=agent)['user']['role']=='agent' and req('/me',token=customer)['user']['role']=='customer','Three roles authenticate and sessions identify role')
            req('/register','POST',{'name':'','email':'invalid','password':'short'},expected=400)
            req('/register','POST',{'name':'Test User','email':'customer@supportflow.demo','password':'Password123'},expected=409)
            result=req('/register','POST',{'name':'Test User','email':'test@example.com','password':'Password123','role':'admin'},expected=201);new=result['token'];uid=result['user']['id']
            check(result['user']['role']=='customer','Registration cannot self-promote; invalid/duplicate fields rejected')
            req('/me','PATCH',{'name':'Updated Customer','email':'new@example.com'},new)
            req('/me','PATCH',{'role':'admin'},new,400)
            req('/me','PATCH',{'email':'invalid'},new,400)
            req('/me','PATCH',{'email':'customer@supportflow.demo'},new,409)
            check(req('/me',token=new)['user']['name']=='Updated Customer' and req('/me',token=new)['user']['email']=='new@example.com','View/edit personal profile persists; role tampering and duplicate email blocked')
            req('/agents',token=customer,expected=403);req('/agents',token=agent,expected=403);req('/assignments',token=customer,expected=403)
            check(True,'Role-restricted staff and assignment endpoints')
            all_t=req('/tickets',token=admin)['tickets'];own=req('/tickets',token=customer)['tickets'];assigned=req('/tickets',token=agent)['tickets']
            check(len(all_t)==20 and all(t['owner']==4 for t in own) and all(t['assignee']==2 for t in assigned),'Ticket lists are scoped to admin, owner and assigned agent')
            req('/tickets/2',token=customer,expected=404);req('/tickets/3',token=agent,expected=404)
            req('/tickets/3/messages',token=agent,expected=404);req('/tickets/2','PATCH',{'title':'Unauthorized change'},customer,404)
            req('/tickets/2','DELETE',token=customer,expected=404)
            check(True,'Direct object ID attacks rejected for list/detail/replies/update/delete')
            filtered=req('/tickets?q=invoice&status=Resolved&priority=Low',token=admin)['tickets']
            check(len(filtered)==1 and filtered[0]['id']==7,'Search plus status and priority filters operate together')
            check(all(t['category']=='Billing' for t in req('/tickets?category=Billing',token=admin)['tickets']),'Category filter')
            check(all(t['assignee'] is None for t in req('/tickets?assignment=Unassigned',token=admin)['tickets']),'Assignment filter')
            req('/tickets?status=Bad',token=admin,expected=400)
            original=req('/dashboard',token=admin);check(original['total']==20 and sum(original['statuses'].values())==20 and sum(original['categories'].values())==20,'Dashboard counts match actual data')
            req('/tickets','POST',{'title':'  ','description':'x','category':'Account'},new,400)
            req('/tickets','POST',{'title':'Valid title','description':'Valid description','category':'Bogus'},new,400)
            req('/tickets','POST',{'title':'Valid title','description':'Valid description','category':'Account','attachment':'data:image/png;base64,abc'},new,400)
            req('/tickets','POST',{'title':'Valid title','description':'Valid description','category':'Account'},agent,403)
            tid=req('/tickets','POST',{'title':'Sprint 2 sample issue','description':'Please review this new support request.','category':'Technical','priority':'High'},new,201)['id']
            check(req('/dashboard',token=admin)['total']==original['total']+1 and req('/dashboard',token=new)['total']==1,'Create ticket persists and updates role-scoped dashboards')
            check(req('/tickets/'+str(tid),token=new)['ticket']['title']=='Sprint 2 sample issue','Read created ticket')
            req('/tickets/'+str(tid),'PATCH',{'title':'Updated issue','description':'Updated description for support.','category':'Account','priority':'Medium'},new)
            req('/tickets/'+str(tid),'PATCH',{'owner':4},new,403)
            req('/tickets/'+str(tid),'PATCH',{'status':'Closed'},new,403)
            check(req('/tickets/'+str(tid),token=new)['ticket']['category']=='Account','Ticket edit persists; protected fields cannot be changed')
            req('/tickets/'+str(tid),token=agent,expected=404)
            req('/assignments','POST',{'ticket_id':tid,'agent_id':2},agent,403)
            req('/assignments','POST',{'ticket_id':tid,'agent_id':4},admin,400)
            aid=req('/assignments','POST',{'ticket_id':tid,'agent_id':2,'notes':'Follow up with customer.'},admin,201)['id']
            req('/assignments','POST',{'ticket_id':tid,'agent_id':3},admin,409)
            check(any(a['id']==aid and a['agent_id']==2 for a in req('/assignments',token=agent)['assignments']) and req('/tickets/'+str(tid),token=agent)['ticket']['assignee']==2,'Create/read assignment; assigned agent gains access; duplicate blocked')
            req('/assignments/'+str(aid),'PATCH',{'agent_id':3,'notes':'Reassign to Omar.'},admin)
            req('/tickets/'+str(tid),token=agent,expected=404)
            check(req('/tickets/'+str(tid),token=omar)['ticket']['assignee']==3 and not any(a['id']==aid for a in req('/assignments',token=agent)['assignments']),'Reassignment revokes old agent access and grants new access')
            req('/tickets/'+str(tid),'PATCH',{'status':'Resolved','priority':'High'},omar)
            req('/tickets/'+str(tid),'DELETE',token=omar,expected=403)
            check(req('/tickets/'+str(tid),token=new)['ticket']['status']=='Resolved','Assigned agent updates ticket status; cannot delete customer ticket')
            mid=req('/tickets/'+str(tid)+'/messages','POST',{'body':'Please send an update.'},new,201)['id']
            req('/tickets/'+str(tid)+'/messages','POST',{'body':'   '},new,400)
            req('/tickets/'+str(tid)+'/messages','POST',{'body':'secret','internal':True},new,403)
            staffmid=req('/tickets/'+str(tid)+'/messages','POST',{'body':'Internal investigation','internal':True},omar,201)['id']
            pubmid=req('/tickets/'+str(tid)+'/messages','POST',{'body':'We resolved your request.'},omar,201)['id']
            check(len(req('/tickets/'+str(tid),token=new)['messages'])==2 and len(req('/tickets/'+str(tid),token=admin)['messages'])==3,'Reply creation, conversation reads and internal note privacy')
            req('/tickets/'+str(tid)+'/messages/'+str(staffmid),'PATCH',{'body':'Leak attempt'},new,404)
            req('/tickets/'+str(tid)+'/messages/'+str(pubmid),'PATCH',{'body':'Not mine'},new,403)
            req('/tickets/'+str(tid)+'/messages/'+str(mid),'PATCH',{'body':'Thank you for following up.'},new)
            check(any(m['id']==mid and m['body']=='Thank you for following up.' for m in req('/tickets/'+str(tid),token=new)['messages']),'Reply edit persists; cross-author and hidden-note updates denied')
            req('/tickets/'+str(tid)+'/messages/'+str(pubmid),'DELETE',token=new,expected=403)
            req('/tickets/'+str(tid)+'/messages/'+str(mid),'DELETE',token=new)
            check(not any(m['id']==mid for m in req('/tickets/'+str(tid),token=new)['messages']),'Reply delete by author persists; other author denied')
            req('/tickets/'+str(tid),'PATCH',{'rating':5},new)
            req('/assignments/'+str(aid),'DELETE',token=omar,expected=403)
            req('/assignments/'+str(aid),'DELETE',token=admin)
            req('/tickets/'+str(tid),token=omar,expected=404)
            check(req('/tickets/'+str(tid),token=admin)['ticket']['assignee'] is None,'Assignment delete leaves ticket intact and revokes agent access')
            aid=req('/assignments','POST',{'ticket_id':tid,'agent_id':2},admin,201)['id']
            p.terminate();p.wait();p=start()
            check(req('/me',token=new)['user']['email']=='new@example.com' and req('/tickets/'+str(tid),token=new)['ticket']['rating']==5,'Session and data persist across server restart')
            req('/tickets/'+str(tid),'DELETE',token=new)
            req('/tickets/'+str(tid),token=admin,expected=404)
            with sqlite3.connect(dbpath) as cx:
                check(cx.execute('SELECT COUNT(*) FROM messages WHERE ticket_id=?',(tid,)).fetchone()[0]==0 and cx.execute('SELECT COUNT(*) FROM assignments WHERE ticket_id=?',(tid,)).fetchone()[0]==0,'Ticket deletion cascades to replies and assignment; no orphan records')
                check(cx.execute('PRAGMA foreign_key_check').fetchall()==[],'Foreign key integrity after CRUD')
            check(req('/dashboard',token=admin)['total']==original['total'],'Dashboard returns to initial total after deletion')
            req('/logout','POST',{},new);req('/me',token=new,expected=401);req('/tickets',token=new,expected=401)
            check(True,'Logout revokes session at backend')
            req('/agents','POST',{'name':'New staff','email':'staff@example.com','password':'staff-pass-123'},customer,403)
            req('/agents','POST',{'name':'New staff','email':'staff@example.com','password':'staff-pass-123'},admin,201)
            check(any(a['email']=='staff@example.com' for a in req('/agents',token=admin)['agents']),'Admin can add staff; customer cannot')
            check(req('/os/race','POST',{},admin)=={'unsafe':1,'safe':2},'Existing OS race demonstration remains functional')
            def concurrent(n):return req('/tickets','POST',{'title':f'Concurrent test {n}','description':'Parallel request for test.','category':'General'},riley,201)['id']
            with ThreadPoolExecutor(max_workers=4) as pool:ids=list(pool.map(concurrent,range(4)))
            check(len(set(ids))==4 and all(any(t['id']==i for t in req('/tickets',token=riley)['tickets']) for i in ids),'Four concurrent HTTP creates commit correctly')
            print(f'ALL {passed} API/DB CHECKS PASSED',flush=True)
        except Exception:
            print(log.read_text());raise
        finally:p.terminate();p.wait(timeout=10)
if __name__=='__main__':run()
