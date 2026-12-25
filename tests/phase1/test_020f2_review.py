import io,json,runpy,subprocess,sys,tarfile,tempfile,unittest
from pathlib import Path

class Review(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        root=Path(d.name)
        z=root/'review.zip'
        subprocess.run([sys.executable,'infra/020f2/pack_review.py',str(z)],check=True)
        m=self.m=runpy.run_path(str(z))['source'].__globals__
        self.manifest=json.loads(Path('infra/020f1/sha256.json').read_text())
        stream=io.BytesIO()
        with tarfile.open(fileobj=stream,mode='w:gz') as t:
            for name in self.manifest:
                data=(Path('infra/020f' if name=='Dockerfile' else 'functions')/name).read_bytes()
                f=tarfile.TarInfo(name)
                f.size=len(data)
                t.addfile(f,io.BytesIO(data))
        self.data=stream.getvalue()
        self.src=dict(bucket=m['P']+'_cloudbuild',object='source/123-test.tgz',generation='123')
        self.build=dict(sourceProvenance=dict(resolvedStorageSource=self.src))
        self.obj='services/mbd-newsletter-020f/'+m['TAG']+'-'+'a'*32+'.tgz'
        m['MARK']=root/'marker'
        m['MARK'].write_text('gs://'+m['ORIGINAL']+'/'+self.obj)
        self.calls=[]
        def capture(*args):
            self.calls.append(args)
            return self.data
        m['read_archive']=capture
    def run_check(self):
        self.m['source'](self.build,self.manifest)
    def test_copy(self):
        self.run_check()
        self.assertEqual(len(self.calls),2)
        self.assertEqual(self.calls[0][-1],'123')
    def test_direct(self):
        self.src.update(bucket=self.m['ORIGINAL'],object=self.obj)
        self.run_check()
        self.assertEqual(len(self.calls),1)
    def test_unpinned(self):
        del self.src['generation']
        with self.assertRaises(self.m['c'].Stop):
            self.run_check()
        self.assertFalse(self.calls)
    def test_drift(self):
        self.manifest['Dockerfile']='wrong'
        with self.assertRaises(self.m['c'].Stop):
            self.run_check()
    def test_different_upload(self):
        self.m['read_archive']=lambda *a:self.data if len(a)==3 else b'different'
        with self.assertRaises(self.m['c'].Stop):
            self.run_check()
    def test_different_record(self):
        self.build['source']=dict(storageSource=dict(bucket='other'))
        with self.assertRaises(self.m['c'].Stop):
            self.run_check()
        self.assertFalse(self.calls)
