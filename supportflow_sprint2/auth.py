"""Revocable, database-backed sessions and role-limited account management."""
import hashlib, secrets, time, sqlite3
from db import db,LOCK,now,password_hash,verify_password
from common import ApiError,clean,email_value,require
def public(row):return {k:row[k] for k in ('id','name','email','role')}
def digest(t):return hashlib.sha256(t.encode()).hexdigest()
def create_session(user):
    t=secrets.token_urlsafe(40)
    with LOCK,db() as cx:
        cx.execute('DELETE FROM sessions WHERE expires_at<=?',(int(time.time()),))
        cx.execute('INSERT INTO sessions VALUES(?,?,?)',(digest(t),user['id'],int(time.time())+86400))
    return {'user':public(user),'token':t}
def identity(t):
    if not t or len(t)>200:return None
    with db() as cx:
        row=cx.execute('SELECT u.* FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token_hash=? AND s.expires_at>?',(digest(t),int(time.time()))).fetchone()
        return public(row) if row else None
def logout(t):
    with LOCK,db() as cx:cx.execute('DELETE FROM sessions WHERE token_hash=?',(digest(t),))
def register(data,role='customer'):
    name=clean(data.get('name'),'Name',2,70);email=email_value(data.get('email'))
    pw=data.get('password')
    if not isinstance(pw,str) or not 8<=len(pw)<=128:raise ApiError(400,'Password must be 8–128 characters.')
    try:
        with LOCK,db() as cx:
            uid=cx.execute('INSERT INTO users(name,email,password,role,created_at) VALUES(?,?,?,?,?)',(name,email,password_hash(pw),role,now())).lastrowid
            return public(cx.execute('SELECT * FROM users WHERE id=?',(uid,)).fetchone())
    except sqlite3.IntegrityError:raise ApiError(409,'Email is already registered.')
def login(data):
    email=str(data.get('email','')).strip().lower();pw=data.get('password')
    if not isinstance(pw,str) or len(pw)>128:raise ApiError(401,'Incorrect email or password.')
    with db() as cx:u=cx.execute('SELECT * FROM users WHERE email=?',(email,)).fetchone()
    if not u or not verify_password(pw,u['password']):raise ApiError(401,'Incorrect email or password.')
    return create_session(u)
def update_profile(user,data):
    if set(data)-{'name','email'}:raise ApiError(400,'Only name and email can be changed.')
    if not data:raise ApiError(400,'No changes provided.')
    name=clean(data.get('name',user['name']),'Name',2,70);email=email_value(data.get('email',user['email']))
    try:
        with LOCK,db() as cx:cx.execute('UPDATE users SET name=?,email=? WHERE id=?',(name,email,user['id']))
    except sqlite3.IntegrityError:raise ApiError(409,'Email is already registered.')
    return dict(user,name=name,email=email)
def agents(user):
    require(user['role']=='admin')
    with db() as cx:return [public(r) for r in cx.execute("SELECT * FROM users WHERE role='agent' ORDER BY name")]
