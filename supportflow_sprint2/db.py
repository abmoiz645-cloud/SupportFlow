"""SQLite schema and realistic fictional demo records (never use production data)."""
import os, sqlite3, threading, hashlib, secrets
from contextlib import contextmanager
from datetime import datetime, timezone, timedelta
from pathlib import Path
ROOT = Path(__file__).resolve().parent
DB = Path(os.environ.get('SUPPORTFLOW_DB', ROOT/'supportflow_sprint2.db'))
LOCK = threading.RLock()
CATEGORIES = ['Billing','Technical','Account','Delivery','General','Returns','Product','Payments','Security','Feedback']
STATUSES = ['Open','In progress','Resolved','Closed']
PRIORITIES = ['Low','Medium','High','Urgent']
DEMO_PASSWORD = 'Support123!'
def now(): return datetime.now(timezone.utc).isoformat(timespec='seconds')
@contextmanager
def db():
    DB.parent.mkdir(parents=True,exist_ok=True)
    cx=sqlite3.connect(DB, timeout=15)
    cx.row_factory=sqlite3.Row
    cx.execute('PRAGMA foreign_keys=ON')
    cx.execute('PRAGMA busy_timeout=15000')
    try:
        with cx: yield cx
    finally: cx.close()
def password_hash(password):
    salt=secrets.token_hex(16)
    digest=hashlib.pbkdf2_hmac('sha256',password.encode(),bytes.fromhex(salt),600000).hex()
    return 'pbkdf2_sha256$600000$'+salt+'$'+digest
def verify_password(password, stored):
    import hmac
    try:
        kind,rounds,salt,digest=stored.split('$')
        if kind!='pbkdf2_sha256': return False
        actual=hashlib.pbkdf2_hmac('sha256',password.encode(),bytes.fromhex(salt),int(rounds)).hex()
        return hmac.compare_digest(actual,digest)
    except (ValueError,TypeError):return False
def init():
    with LOCK,db() as cx:
        cx.executescript("""
        PRAGMA journal_mode=WAL;
        CREATE TABLE IF NOT EXISTS users(
          id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE COLLATE NOCASE NOT NULL,
          password TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('admin','agent','customer')), created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS categories(
          id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL, description TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS tickets(
          id INTEGER PRIMARY KEY AUTOINCREMENT, owner INTEGER NOT NULL REFERENCES users(id),
          category_id INTEGER NOT NULL REFERENCES categories(id), title TEXT NOT NULL, description TEXT NOT NULL,
          priority TEXT NOT NULL CHECK(priority IN ('Low','Medium','High','Urgent')),
          status TEXT NOT NULL CHECK(status IN ('Open','In progress','Resolved','Closed')),
          created_at TEXT NOT NULL, updated_at TEXT NOT NULL, resolved_at TEXT,
          attachment TEXT, rating INTEGER CHECK(rating BETWEEN 1 AND 5));
        CREATE TABLE IF NOT EXISTS messages(
          id INTEGER PRIMARY KEY AUTOINCREMENT, ticket_id INTEGER NOT NULL REFERENCES tickets(id) ON DELETE CASCADE,
          author INTEGER NOT NULL REFERENCES users(id), body TEXT NOT NULL, internal INTEGER NOT NULL DEFAULT 0 CHECK(internal IN (0,1)),
          created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS assignments(
          id INTEGER PRIMARY KEY AUTOINCREMENT, ticket_id INTEGER UNIQUE NOT NULL REFERENCES tickets(id) ON DELETE CASCADE,
          agent_id INTEGER NOT NULL REFERENCES users(id), assigned_by INTEGER NOT NULL REFERENCES users(id),
          notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS sessions(
          token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, expires_at INTEGER NOT NULL);
        CREATE INDEX IF NOT EXISTS ticket_owner ON tickets(owner);
        CREATE INDEX IF NOT EXISTS ticket_category ON tickets(category_id);
        CREATE INDEX IF NOT EXISTS message_ticket ON messages(ticket_id);
        CREATE INDEX IF NOT EXISTS assignment_agent ON assignments(agent_id);
        CREATE INDEX IF NOT EXISTS session_user ON sessions(user_id);
        """)
        if cx.execute('SELECT COUNT(*) FROM users').fetchone()[0]:return
        for i,(name,desc) in enumerate(zip(CATEGORIES,[
            'Invoices, taxes and subscription charges','Software faults and connectivity','Account settings and sign-in',
            'Shipment and tracking questions','Other support requests','Returns and exchanges','Product specifications and availability',
            'Card payments and refunds','Account protection and suspicious activity','Suggestions and feedback']),1):
            cx.execute('INSERT INTO categories VALUES(?,?,?)',(i,name,desc))
        people=[
          ('Alex Morgan','admin','admin'),('Sara Khan','agent','agent'),('Omar Ali','omar','agent'),
          ('Jamie Lee','customer','customer'),('Riley Ahmed','riley','customer'),
          ('Ayesha Malik','ayesha','agent'),('Daniel Park','daniel','agent'),('Hassan Raza','hassan','customer'),
          ('Mina Shah','mina','customer'),('Zara Iqbal','zara','customer'),('Noah James','noah','customer'),
          ('Fatima Noor','fatima','customer'),('Bilal Tariq','bilal','customer'),('Sofia Reed','sofia','customer'),
          ('Ibrahim Ali','ibrahim','customer')]
        # Individual salts; all credentials deliberately fictional and local-only.
        cx.executemany('INSERT INTO users(name,email,password,role,created_at) VALUES(?,?,?,?,?)',
            [(n,e+'@supportflow.demo',password_hash(DEMO_PASSWORD),r,now()) for n,e,r in people])
        samples=[
          (4,2,'Unable to log into my account','The reset email has not arrived. Please help.','Account','High','In progress'),
          (5,None,'Charged twice for my subscription','Two charges appeared for the same invoice. Please review.','Billing','High','Open'),
          (4,3,'App crashes on checkout','The application closes when I click checkout.','Technical','Urgent','Open'),
          (5,2,'Order did not arrive','My parcel has not arrived and tracking has stopped updating.','Delivery','Medium','Resolved'),
          (4,None,'Request for dark mode','A dark mode would improve accessibility in the app.','Feedback','Low','Open'),
          (5,3,'Suspicious login notification','A login alert showed a device I do not recognize.','Security','Urgent','In progress'),
          (4,2,'Download monthly invoice','I need a copy of my receipt for accounting.','Billing','Low','Resolved'),
          (5,None,'Wrong item delivered','The parcel contains a different product from the one ordered.','Returns','High','Open'),
          (8,6,'Card payment declined','My card works elsewhere but your checkout declines it.','Payments','High','In progress'),
          (9,7,'Product size details','Could you confirm the dimensions before I order?','Product','Low','Resolved'),
          (10,2,'Update contact number','I want to change the phone number attached to my account.','Account','Medium','Closed'),
          (11,3,'Website not loading on mobile','The order history page remains blank on mobile.','Technical','High','In progress'),
          (12,6,'Request an exchange','I received a damaged accessory and would like an exchange.','Returns','High','Open'),
          (13,7,'Delivery address correction','Please update the apartment number before dispatch.','Delivery','Medium','Resolved'),
          (14,2,'Payment refund timeline','When will my approved refund arrive in my bank?','Payments','Medium','Resolved'),
          (15,3,'Product availability','Will the blue variant be available next month?','Product','Low','Open'),
          (8,None,'How to contact support','Where can I find the standard support hours?','General','Low','Open'),
          (9,6,'Two-factor authentication help','I need help setting up the security verification feature.','Security','Medium','In progress'),
          (10,7,'Improve order status emails','Please include the estimated delivery date in notifications.','Feedback','Low','Closed'),
          (11,2,'Warranty policy question','Can you explain the warranty for a replacement item?','General','Medium','Resolved')]
        base=datetime.now(timezone.utc)-timedelta(days=10)
        for i,(owner,agent,title,desc,cat,priority,status) in enumerate(samples,1):
            created=(base+timedelta(hours=i*8)).isoformat(timespec='seconds')
            updated=(base+timedelta(hours=i*8+3)).isoformat(timespec='seconds')
            end=updated if status in ('Resolved','Closed') else None
            tid=cx.execute('INSERT INTO tickets(owner,category_id,title,description,priority,status,created_at,updated_at,resolved_at,rating) VALUES(?,?,?,?,?,?,?,?,?,?)',
                (owner,CATEGORIES.index(cat)+1,title,desc,priority,status,created,updated,end,4+i%2 if end else None)).lastrowid
            if agent is not None:
                cx.execute('INSERT INTO assignments(ticket_id,agent_id,assigned_by,notes,created_at,updated_at) VALUES(?,?,?,?,?,?)',
                    (tid,agent,1,'Initial routing to available support agent.',created,created))
                reply = {'Resolved':'We have addressed your request. Please let us know if you need anything else.',
                         'Closed':'Your request is completed and the case has been closed.',
                         'In progress':'Thanks for the details. We are investigating and will update you shortly.',
                         'Open':'Thanks for reaching out. Your request has been received.'}[status]
                cx.execute('INSERT INTO messages(ticket_id,author,body,internal,created_at,updated_at) VALUES(?,?,?,?,?,?)',(tid,agent,reply,0,updated,updated))
                cx.execute('INSERT INTO messages(ticket_id,author,body,internal,created_at,updated_at) VALUES(?,?,?,?,?,?)',(tid,owner,'Thank you for the update. Please keep me informed.',0,updated,updated))
                if i%3==0:cx.execute('INSERT INTO messages(ticket_id,author,body,internal,created_at,updated_at) VALUES(?,?,?,?,?,?)',(tid,agent,'Internal follow-up: review the case details before the next response.',1,updated,updated))
