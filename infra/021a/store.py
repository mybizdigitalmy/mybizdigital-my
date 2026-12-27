"""Private transactional records. No browser database credentials or public read endpoints."""
import json, os, sqlite3
from pathlib import Path

class Local:
    def __init__(self,path):
        self.path=path
        with sqlite3.connect(path) as db:
            db.execute('CREATE TABLE IF NOT EXISTS records (id TEXT PRIMARY KEY, value TEXT NOT NULL)')
    def atomic(self,fn):
        db=sqlite3.connect(self.path,timeout=12)
        try:
            with db:
                db.execute('BEGIN IMMEDIATE')
                def get(key):
                    row=db.execute('SELECT value FROM records WHERE id=?',(key,)).fetchone()
                    return json.loads(row[0]) if row else None
                def put(key,data):
                    db.execute('INSERT OR REPLACE INTO records VALUES (?,?)',(key,json.dumps(data)))
                return fn(get,put)
        finally:db.close()
    def applications(self):
        with sqlite3.connect(self.path) as db:
            return [json.loads(row[0]) for row in db.execute("SELECT value FROM records WHERE id LIKE 'app-%'")]

class Firestore:
    def __init__(self,project):
        from google.cloud import firestore
        emulator=os.environ.get('FIRESTORE_EMULATOR_HOST')
        if not ((project=='demo-mbd-021a' and emulator=='127.0.0.1:8427') or
                (project=='mybizdigital-staging' and not emulator and
                 os.environ.get('GOOGLE_CLOUD_PROJECT')==project)):
            raise RuntimeError('Unsupported project')
        self.db=firestore.Client(project=project)
        self.wrap=firestore.transactional
        self.rows=self.db.collection('intake021a')
    def atomic(self,fn):
        @self.wrap
        def commit(tx):
            def get(key):
                obj=self.rows.document(key).get(transaction=tx)
                return json.loads(obj.get('value')) if obj.exists else None
            def put(key,data):
                tx.set(self.rows.document(key),{'value':json.dumps(data,ensure_ascii=False)})
            return fn(get,put)
        return commit(self.db.transaction(max_attempts=5))
    def applications(self):
        from google.cloud.firestore_v1.field_path import FieldPath
        doc=FieldPath.document_id()
        return [json.loads(row.get('value')) for row in
                self.rows.order_by(doc).start_at({doc:'app-'}).end_before({doc:'app.'}).stream()]

def local_store():
    root=Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'MyBizDigital-021A'
    root.mkdir(exist_ok=True,mode=0o700)
    os.umask(0o077)
    return Local(root/'applications.sqlite3')
