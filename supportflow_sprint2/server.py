"""SupportFlow Sprint 2: local threaded HTTP server (standard library only)."""
import json,os,re,threading,time
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlparse,parse_qs
from db import ROOT,init,now
from common import ApiError,require
import auth,tickets,replies,assignments
EVENTS=[];EVENT_LOCK=threading.Lock()
def record(method,path,user):
    with EVENT_LOCK:
        EVENTS.append({'time':now(),'worker':threading.current_thread().name,'kind':method,'detail':path,'actor':user['role']})
        del EVENTS[:-60]
def race():
    def compare(lock):
        counter=[0];mutex=threading.Lock();barrier=threading.Barrier(2)
        def increment():
            if lock:
                barrier.wait()
                with mutex:
                    before=counter[0];time.sleep(.01);counter[0]=before+1
            else:
                before=counter[0];barrier.wait();counter[0]=before+1
        threads=[threading.Thread(target=increment) for _ in range(2)]
        for t in threads:t.start()
        for t in threads:t.join()
        return counter[0]
    return {'unsafe':compare(False),'safe':compare(True)}
class Handler(BaseHTTPRequestHandler):
    server_version='SupportFlow/2.0'
    def reply(self,data,status=200):
        raw=json.dumps(data,ensure_ascii=False).encode()
        self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Content-Length',str(len(raw)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.end_headers();self.wfile.write(raw)
    def body(self):
        try:
            n=int(self.headers.get('Content-Length','0'))
            if n<0 or n>3_000_000:raise ApiError(413,'Request is too large.')
            data=json.loads(self.rfile.read(n) or b'{}')
            if not isinstance(data,dict):raise ValueError()
            return data
        except ApiError:raise
        except Exception:raise ApiError(400,'Invalid JSON.')
    def do_GET(self):self.dispatch('GET')
    def do_POST(self):self.dispatch('POST')
    def do_PATCH(self):self.dispatch('PATCH')
    def do_DELETE(self):self.dispatch('DELETE')
    def dispatch(self,method):
        parsed=urlparse(self.path);path=parsed.path
        try:
            if not path.startswith('/api/'):
                files={'/':'index.html','/index.html':'index.html','/app.js':'app.js','/style.css':'style.css'}
                name=files.get(path)
                if not name or method!='GET':raise ApiError(404,'Not found.')
                raw=(ROOT/'web'/name).read_bytes()
                mime={'html':'text/html; charset=utf-8','js':'text/javascript; charset=utf-8','css':'text/css; charset=utf-8'}[name.split('.')[-1]]
                self.send_response(200);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(raw)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.end_headers();self.wfile.write(raw);return
            data=self.body() if method in ('POST','PATCH') else {}
            if path=='/api/health' and method=='GET':return self.reply({'mode':'backend','sprint':2,'ok':True})
            if path=='/api/login' and method=='POST':return self.reply(auth.login(data))
            if path=='/api/register' and method=='POST':return self.reply(auth.create_session(auth.register(data)),201)
            header=self.headers.get('Authorization','')
            token=header[7:] if header.startswith('Bearer ') else ''
            user=auth.identity(token)
            if not user:raise ApiError(401,'Please sign in.')
            result,status=self.route(path,method,data,user,token,{k:v[0] for k,v in parse_qs(parsed.query).items()})
            if method in ('POST','PATCH','DELETE') and path!='/api/logout':record(method,path,user)
            return self.reply(result,status)
        except ApiError as e:self.reply({'error':e.msg},e.status)
        except Exception as e:
            print('Server error:',type(e).__name__,str(e),flush=True)
            self.reply({'error':'Unexpected server error. Please try again.'},500)
    def route(self,path,method,data,user,token,query):
        if path=='/api/logout' and method=='POST':
            auth.logout(token);return {'ok':True},200
        if path=='/api/me':
            if method=='GET':return {'user':user},200
            if method=='PATCH':return {'user':auth.update_profile(user,data)},200
        if path=='/api/agents':
            if method=='GET':return {'agents':auth.agents(user)},200
            if method=='POST':
                require(user['role']=='admin');return {'agent':auth.register(data,'agent')},201
        if path=='/api/categories' and method=='GET':return {'categories':tickets.categories()},200
        if path=='/api/dashboard' and method=='GET':return tickets.dashboard(user),200
        if path=='/api/tickets':
            if method=='GET':return {'tickets':tickets.list_tickets(user,query)},200
            if method=='POST':return {'id':tickets.create(user,data)},201
        match=re.fullmatch(r'/api/tickets/(\d+)',path)
        if match:
            tid=int(match[1])
            if method=='GET':return {'ticket':tickets.detail(user,tid),'messages':replies.list_replies(user,tid)},200
            if method=='PATCH':tickets.update(user,tid,data);return {'ok':True},200
            if method=='DELETE':tickets.delete(user,tid);return {'ok':True},200
        match=re.fullmatch(r'/api/tickets/(\d+)/messages(?:/(\d+))?',path)
        if match:
            tid=int(match[1]);mid=int(match[2]) if match[2] else None
            if mid is None:
                if method=='GET':return {'messages':replies.list_replies(user,tid)},200
                if method=='POST':return {'id':replies.create(user,tid,data)},201
            else:
                if method=='PATCH':replies.update(user,tid,mid,data);return {'ok':True},200
                if method=='DELETE':replies.delete(user,tid,mid);return {'ok':True},200
        if path=='/api/assignments':
            if method=='GET':return {'assignments':assignments.list_assignments(user)},200
            if method=='POST':return {'id':assignments.create(user,data)},201
        match=re.fullmatch(r'/api/assignments/(\d+)',path)
        if match:
            aid=int(match[1])
            if method=='PATCH':assignments.update(user,aid,data);return {'ok':True},200
            if method=='DELETE':assignments.delete(user,aid);return {'ok':True},200
        if path=='/api/os' and method=='GET':
            require(user['role']=='admin')
            with EVENT_LOCK:return {'events':list(reversed(EVENTS))},200
        if path=='/api/os/race' and method=='POST':
            require(user['role']=='admin');return race(),200
        raise ApiError(404,'Endpoint not found.')
if __name__=='__main__':
    init()
    port=int(os.environ.get('PORT','8000'))
    print(f'SupportFlow Sprint 2 running at http://127.0.0.1:{port}',flush=True)
    ThreadingHTTPServer(('127.0.0.1',port),Handler).serve_forever()
