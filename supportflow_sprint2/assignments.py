"""Feature 3 — administrator assignment CRUD; agents can view only their own."""
import sqlite3
from db import db,LOCK,now
from common import ApiError,require,clean,int_value
def list_assignments(user):
    require(user['role']!='customer')
    sql="""SELECT a.*,t.title,t.status,t.priority,u.name agent_name,b.name assigner_name
           FROM assignments a JOIN tickets t ON t.id=a.ticket_id JOIN users u ON u.id=a.agent_id
           JOIN users b ON b.id=a.assigned_by"""
    with db() as cx:
        return [dict(r) for r in cx.execute(sql+(' WHERE a.agent_id=?' if user['role']=='agent' else '')+' ORDER BY a.id DESC',(user['id'],) if user['role']=='agent' else ())]
def _agent(cx,aid):
    int_value(aid,'Agent')
    if not cx.execute("SELECT 1 FROM users WHERE id=? AND role='agent'",(aid,)).fetchone():raise ApiError(400,'Select a valid support agent.')
def notes(val):
    if not isinstance(val,str) or len(val)>500:raise ApiError(400,'Assignment notes must be at most 500 characters.')
    return val.strip()
def create(user,data):
    require(user['role']=='admin');require(not(set(data)-{'ticket_id','agent_id','notes'}),'Invalid assignment fields.',400)
    tid=int_value(data.get('ticket_id'),'Ticket');aid=data.get('agent_id')
    try:
        with LOCK,db() as cx:
            _agent(cx,aid)
            if not cx.execute('SELECT 1 FROM tickets WHERE id=?',(tid,)).fetchone():raise ApiError(404,'Ticket not found.')
            rid=cx.execute('INSERT INTO assignments(ticket_id,agent_id,assigned_by,notes,created_at,updated_at) VALUES(?,?,?,?,?,?)',(tid,aid,user['id'],notes(data.get('notes','')),now(),now())).lastrowid
            cx.execute('UPDATE tickets SET updated_at=? WHERE id=?',(now(),tid));return rid
    except sqlite3.IntegrityError:raise ApiError(409,'This ticket is already assigned. Edit the current assignment.')
def update(user,aid,data):
    require(user['role']=='admin');require(bool(data) and not(set(data)-{'agent_id','notes'}),'Provide an agent or notes.',400)
    with LOCK,db() as cx:
        row=cx.execute('SELECT * FROM assignments WHERE id=?',(aid,)).fetchone()
        if not row:raise ApiError(404,'Assignment not found.')
        agent=data.get('agent_id',row['agent_id']);_agent(cx,agent)
        cx.execute('UPDATE assignments SET agent_id=?,notes=?,assigned_by=?,updated_at=? WHERE id=?',(agent,notes(data.get('notes',row['notes'])),user['id'],now(),aid))
        cx.execute('UPDATE tickets SET updated_at=? WHERE id=?',(now(),row['ticket_id']))
def delete(user,aid):
    require(user['role']=='admin')
    with LOCK,db() as cx:
        row=cx.execute('SELECT * FROM assignments WHERE id=?',(aid,)).fetchone()
        if not row:raise ApiError(404,'Assignment not found.')
        cx.execute('DELETE FROM assignments WHERE id=?',(aid,))
        cx.execute('UPDATE tickets SET updated_at=? WHERE id=?',(now(),row['ticket_id']))
