import sqlite3, threading
from datetime import datetime, timezone
def utcnow(): return datetime.now(timezone.utc).isoformat()
class Database:
    def __init__(self,path):
        self.path,self.lock=path,threading.RLock()
        with self.connect() as c: c.executescript('''PRAGMA journal_mode=WAL;
        CREATE TABLE IF NOT EXISTS groups(chat_id INTEGER PRIMARY KEY,title TEXT NOT NULL DEFAULT '',enabled INTEGER NOT NULL DEFAULT 1,added_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS participants(chat_id INTEGER NOT NULL,user_id INTEGER NOT NULL,joined_at TEXT NOT NULL,left_at TEXT,duration_seconds INTEGER,PRIMARY KEY(chat_id,user_id,joined_at));
        CREATE TABLE IF NOT EXISTS trust_list(user_id INTEGER PRIMARY KEY,added_by INTEGER NOT NULL,added_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS activity_log(id INTEGER PRIMARY KEY AUTOINCREMENT,actor_id INTEGER NOT NULL,action TEXT NOT NULL,details TEXT NOT NULL DEFAULT '',created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS suspicious(id INTEGER PRIMARY KEY AUTOINCREMENT,chat_id INTEGER NOT NULL,user_id INTEGER NOT NULL,reason TEXT NOT NULL,created_at TEXT NOT NULL,reviewed INTEGER NOT NULL DEFAULT 0);''')
    def connect(self):
        c=sqlite3.connect(self.path,timeout=30); c.row_factory=sqlite3.Row; return c
    def add_group(self,cid,title):
        with self.lock,self.connect() as c: c.execute('INSERT INTO groups(chat_id,title,added_at) VALUES(?,?,?) ON CONFLICT(chat_id) DO UPDATE SET title=excluded.title,enabled=1',(cid,title,utcnow()))
    def groups(self):
        with self.connect() as c: return c.execute('SELECT * FROM groups WHERE enabled=1 ORDER BY title').fetchall()
    def group(self,cid):
        with self.connect() as c: return c.execute('SELECT * FROM groups WHERE chat_id=? AND enabled=1',(cid,)).fetchone()
    def start_session(self,cid,uid):
        with self.lock,self.connect() as c:
            if c.execute('SELECT 1 FROM participants WHERE chat_id=? AND user_id=? AND left_at IS NULL',(cid,uid)).fetchone(): return False
            c.execute('INSERT INTO participants(chat_id,user_id,joined_at) VALUES(?,?,?)',(cid,uid,utcnow())); return True
    def end_session(self,cid,uid):
        with self.lock,self.connect() as c:
            r=c.execute('SELECT joined_at FROM participants WHERE chat_id=? AND user_id=? AND left_at IS NULL ORDER BY joined_at DESC LIMIT 1',(cid,uid)).fetchone()
            if not r: return None
            now=datetime.now(timezone.utc); sec=max(0,int((now-datetime.fromisoformat(r['joined_at'])).total_seconds()))
            c.execute('UPDATE participants SET left_at=?,duration_seconds=? WHERE chat_id=? AND user_id=? AND joined_at=?',(now.isoformat(),sec,cid,uid,r['joined_at'])); return sec
    def trust(self,uid,actor):
        with self.lock,self.connect() as c: c.execute('INSERT OR REPLACE INTO trust_list VALUES(?,?,?)',(uid,actor,utcnow()))
    def untrust(self,uid):
        with self.lock,self.connect() as c: c.execute('DELETE FROM trust_list WHERE user_id=?',(uid,))
    def is_trusted(self,uid):
        with self.connect() as c: return c.execute('SELECT 1 FROM trust_list WHERE user_id=?',(uid,)).fetchone() is not None
    def suspicious_list(self):
        with self.connect() as c: return c.execute('SELECT * FROM suspicious WHERE reviewed=0 ORDER BY id DESC LIMIT 15').fetchall()
    def report(self,days=7):
        with self.connect() as c: return c.execute("SELECT user_id,COUNT(*) joins,COALESCE(SUM(duration_seconds),0) seconds FROM participants WHERE joined_at >= datetime('now', ?) GROUP BY user_id ORDER BY seconds DESC LIMIT 10",(f'-{days} days',)).fetchall()
    def log_action(self,actor,action,details=''):
        with self.lock,self.connect() as c: c.execute('INSERT INTO activity_log(actor_id,action,details,created_at) VALUES(?,?,?,?)',(actor,action,details,utcnow()))
