"""Feature 1 — ticket CRUD, owner/assignment scoping, dashboard, search and filters."""
import base64, re
from db import db,LOCK,now,STATUSES,PRIORITIES
from common import ApiError,require,clean,scope,ticket_access
SELECT="""SELECT t.*,c.name AS category,u.name customer,u.email customer_email,
    a.agent_id assignee, au.name assignee_name,
    (SELECT MIN(m.created_at) FROM messages m JOIN users mu ON mu.id=m.author
     WHERE m.ticket_id=t.id AND m.internal=0 AND mu.role IN ('agent','admin')) first_response_at
    FROM tickets t JOIN categories c ON c.id=t.category_id JOIN users u ON u.id=t.owner
    LEFT JOIN assignments a ON a.ticket_id=t.id LEFT JOIN users au ON au.id=a.agent_id"""
def category(cx,name):
    if not isinstance(name,str):raise ApiError(400,'Select a category.')
    row=cx.execute('SELECT id FROM categories WHERE name=?',(name,)).fetchone()
    if not row:raise ApiError(400,'Invalid category.')
    return row[0]
def choice(value,values,label):
    if value not in values:raise ApiError(400,f'Invalid {label}.')
    return value
def attachment(v):
    if v in (None,''):return None
    if not isinstance(v,str) or len(v)>2_800_000 or not re.fullmatch(r'data:image/(png|jpeg|webp|gif);base64,[A-Za-z0-9+/=]+',v):
        raise ApiError(400,'Upload a PNG, JPEG, WebP or GIF under 2 MB.')
    try:
        if len(base64.b64decode(v.split(',',1)[1],validate=True))>2*1024*1024:raise ValueError()
    except ValueError:raise ApiError(400,'Invalid or oversized screenshot.')
    return v
def categories():
    with db() as cx:return [dict(r) for r in cx.execute('SELECT * FROM categories ORDER BY id')]
def list_tickets(user,query=None):
    where,args=scope(user);args=list(args);q=query or {}
    if q.get('q'):
        key=clean(q['q'],'Search',1,150).lower()
        # instr avoids SQL wildcard interpretation; search by text/name or formatted ticket ID.
        where+=" AND instr(lower(t.title||' '||t.description||' '||u.name||' '||c.name||' '||printf('SF-%04d',t.id)),?)>0";args.append(key)
    for f,vals,col in [('status',STATUSES,'t.status'),('priority',PRIORITIES,'t.priority')]:
        if q.get(f):where+=f' AND {col}=?';args.append(choice(q[f],vals,f))
    if q.get('category'):where+=' AND c.name=?';args.append(q['category'])
    if q.get('assignment'):
        if q['assignment']=='Assigned':where+=' AND a.id IS NOT NULL'
        elif q['assignment']=='Unassigned':where+=' AND a.id IS NULL'
        else:raise ApiError(400,'Invalid assignment filter.')
    with db() as cx:
        return [{k:v for k,v in dict(r).items() if k!='attachment'} for r in cx.execute(SELECT+' WHERE '+where+' ORDER BY t.id DESC',args)]
def detail(user,tid):
    with db() as cx:
        where,args=scope(user)
        row=cx.execute(SELECT+' WHERE t.id=? AND '+where,(tid,*args)).fetchone()
        if not row:raise ApiError(404,'Ticket not found.')
        return dict(row)
def create(user,data):
    require(user['role'] in ('customer','admin'),'Agents handle assigned tickets; customers and admins create requests.')
    require(not(set(data)-{'title','description','category','priority','attachment'}),'Invalid ticket fields.',400)
    title=clean(data.get('title'),'Title',3,140);desc=clean(data.get('description'),'Description',5,5000)
    priority=choice(data.get('priority','Medium'),PRIORITIES,'priority');img=attachment(data.get('attachment'))
    with LOCK,db() as cx:
        cid=category(cx,data.get('category'))
        return cx.execute('INSERT INTO tickets(owner,category_id,title,description,priority,status,attachment,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?)',(user['id'],cid,title,desc,priority,'Open',img,now(),now())).lastrowid
def update(user,tid,data):
    with LOCK,db() as cx:
        t=ticket_access(cx,tid,user);role=user['role']
        allowed={'title','description','category','priority','status','rating','attachment'} if role=='admin' else {'title','description','category','priority','attachment','rating'} if role=='customer' else {'status','priority'}
        require(not(set(data)-allowed),'You are not allowed to change those fields.')
        require(bool(data),'No changes provided.',400)
        fields={}
        for field,lo,hi in [('title',3,140),('description',5,5000)]:
            if field in data:fields[field]=clean(data[field],field.title(),lo,hi)
        if 'category' in data:fields['category_id']=category(cx,data['category'])
        if 'priority' in data:fields['priority']=choice(data['priority'],PRIORITIES,'priority')
        if 'attachment' in data:fields['attachment']=attachment(data['attachment'])
        if 'status' in data:
            s=choice(data['status'],STATUSES,'status');fields['status']=s
            fields['resolved_at']=(t['resolved_at'] or now()) if s in ('Resolved','Closed') else None
        if 'rating' in data:
            require(role=='customer' and t['status'] in ('Resolved','Closed'),'Only customers may rate completed tickets.')
            if type(data['rating']) is not int or not 1<=data['rating']<=5:raise ApiError(400,'Rating must be 1–5.')
            fields['rating']=data['rating']
        fields['updated_at']=now()
        cx.execute('UPDATE tickets SET '+','.join(k+'=?' for k in fields)+' WHERE id=?',(*fields.values(),tid))
def delete(user,tid):
    with LOCK,db() as cx:
        ticket_access(cx,tid,user)
        require(user['role'] in ('admin','customer'),'Agents cannot delete customer tickets.')
        cx.execute('DELETE FROM tickets WHERE id=?',(tid,))
def dashboard(user):
    rows=list_tickets(user)
    from collections import Counter
    cats=Counter(t['category'] for t in rows);statuses=Counter(t['status'] for t in rows)
    return {'total':len(rows),'active':sum(statuses[s] for s in ('Open','In progress')),
        'resolved':sum(statuses[s] for s in ('Resolved','Closed')),
        'high_priority':sum(t['status'] in ('Open','In progress') and t['priority'] in ('High','Urgent') for t in rows),
        'categories':dict(cats),'statuses':dict(statuses)}
