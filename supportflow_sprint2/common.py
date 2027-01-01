"""Shared validation and authorization."""
import re
class ApiError(Exception):
    def __init__(self,status,msg):self.status=status;self.msg=msg
def require(ok,msg='Access denied.',status=403):
    if not ok:raise ApiError(status,msg)
def clean(value,label,minimum=1,maximum=10000):
    if not isinstance(value,str) or not minimum<=len(value.strip())<=maximum:
        raise ApiError(400,f'{label} must be {minimum}–{maximum} characters.')
    return value.strip()
def email_value(value):
    val=clean(value,'Email',5,120).lower()
    if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',val):raise ApiError(400,'Enter a valid email address.')
    return val
def int_value(v,label):
    if type(v) is not int or v<=0:raise ApiError(400,f'{label} must be a positive integer.')
    return v
def scope(user,alias='t'):
    if user['role']=='admin':return '1=1',()
    if user['role']=='customer':return f'{alias}.owner=?',(user['id'],)
    return f'EXISTS (SELECT 1 FROM assignments ac WHERE ac.ticket_id={alias}.id AND ac.agent_id=?)',(user['id'],)
def ticket_access(cx,tid,user):
    where,args=scope(user)
    row=cx.execute('SELECT t.* FROM tickets t WHERE t.id=? AND '+where,(tid,*args)).fetchone()
    if not row:raise ApiError(404,'Ticket not found.')
    return row
