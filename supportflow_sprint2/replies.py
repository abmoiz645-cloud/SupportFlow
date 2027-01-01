"""Feature 2 — reply CRUD, internal note privacy, author edit permissions."""
from db import db,LOCK,now
from common import ApiError,require,clean,ticket_access
def list_replies(user,tid):
    with db() as cx:
        ticket_access(cx,tid,user)
        sql='SELECT m.*,u.name author_name,u.role author_role FROM messages m JOIN users u ON u.id=m.author WHERE m.ticket_id=?'
        if user['role']=='customer':sql+=' AND m.internal=0'
        return [dict(r) for r in cx.execute(sql+' ORDER BY m.id',(tid,))]
def create(user,tid,data):
    require(not(set(data)-{'body','internal'}),'Invalid message fields.',400)
    body=clean(data.get('body'),'Reply',1,5000);internal=data.get('internal',False)
    require(type(internal) is bool,'Internal must be true or false.',400)
    require(not internal or user['role']!='customer','Customers cannot create internal notes.')
    with LOCK,db() as cx:
        ticket_access(cx,tid,user)
        mid=cx.execute('INSERT INTO messages(ticket_id,author,body,internal,created_at,updated_at) VALUES(?,?,?,?,?,?)',(tid,user['id'],body,int(internal),now(),now())).lastrowid
        cx.execute('UPDATE tickets SET updated_at=? WHERE id=?',(now(),tid))
        return mid
def _message(cx,user,tid,mid):
    ticket_access(cx,tid,user)
    m=cx.execute('SELECT * FROM messages WHERE id=? AND ticket_id=?',(mid,tid)).fetchone()
    if not m or (user['role']=='customer' and m['internal']):raise ApiError(404,'Reply not found.')
    return m
def update(user,tid,mid,data):
    require(set(data)=={'body'},'Only reply text can be changed.',400)
    with LOCK,db() as cx:
        m=_message(cx,user,tid,mid);require(m['author']==user['id'],'Only the author may edit a reply.')
        cx.execute('UPDATE messages SET body=?,updated_at=? WHERE id=?',(clean(data['body'],'Reply',1,5000),now(),mid))
        cx.execute('UPDATE tickets SET updated_at=? WHERE id=?',(now(),tid))
def delete(user,tid,mid):
    with LOCK,db() as cx:
        m=_message(cx,user,tid,mid);require(m['author']==user['id'] or user['role']=='admin','Only the author or administrator may delete a reply.')
        cx.execute('DELETE FROM messages WHERE id=?',(mid,))
        cx.execute('UPDATE tickets SET updated_at=? WHERE id=?',(now(),tid))
