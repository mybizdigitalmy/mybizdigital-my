import io, contextlib, importlib.util, unittest
from pathlib import Path
from unittest.mock import patch
spec=importlib.util.spec_from_file_location('operator020e',Path(__file__).with_name('mbd-020e.py'))
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
class Test(unittest.TestCase):
    def setUp(self):
        self.setup=False
        self.lock=False
        self.post=[]
        self.proof=200
        self.found=False
        self.contactstatus=404
        self.mail='fixture@example.invalid'
        self.timeout=False
        self.duplicate=False
    def http(self,host,path,headers,payload=None):
        if host==m.DB:
            if payload is None:
                return (200,{}) if self.lock else (404,{'error':{'status':'NOT_FOUND'}})
            if self.duplicate:return 409,{}
            self.assertNotIn(self.mail,str(payload))
            self.lock=True
            return 200,{}
        if host==m.HOST:
            if path=='/api/newsletter':return (404,{'status':'unavailable','delivery':False}) if headers else (403,{})
            return self.proof,{'status':'proof-verified','delivery':False}
        self.assertEqual(host,m.BREVO)
        if path==m.LIST:return 200,dict(name='MyBizDigital Staging DOI',id=4,folderId=1,uniqueSubscribers=0,totalBlacklisted=0)
        if payload is None:
            return (200,dict(email=self.mail,listIds=[4],emailBlacklisted=False)) if self.found else (self.contactstatus,{'code':'document_not_found'})
        self.assertTrue(self.lock)
        self.assertEqual(path,'/v3/contacts/doubleOptinConfirmation')
        self.assertEqual(payload,dict(email=self.mail,includeListIds=[4],templateId=5,redirectionUrl=m.ORIGIN+'/#mbd-footer-newsletter-title'))
        self.post.append(payload)
        if self.timeout:raise TimeoutError()
        return 201,{}
    def exercise(self,mode='TEST',address=None,consent='SEND ONCE'):
        service={'status':dict(latestReadyRevisionName=m.REVISION,latestCreatedRevisionName=m.REVISION,
          traffic=[dict(revisionName=m.REVISION,percent=100)]),'metadata':{}}
        out=io.StringIO()
        with patch.object(m.sys.stdin,'isatty',return_value=True),patch.object(m,'request',self.http), \
             patch.object(m,'gcloud',side_effect=lambda *args:m.json.dumps([dict(name='v/1' if self.setup else 'v/2',state='ENABLED')]) if args[0]=='secrets' else (m.json.dumps(service) if args[0]=='run' else 'fixture')), \
             patch.object(m.subprocess,'check_output',return_value=m.PROJECT), \
             patch.object(m,'secret',side_effect=lambda k:self.mail if k=='RECIPIENT' else 'test-key'), \
             patch.object(m,'masked',side_effect=([self.mail,self.mail] if self.setup else [address or self.mail])+['proof-fixture']), \
             patch('builtins.input',side_effect=[mode]+(['SAVE'] if self.setup else [])+[consent,'']),contextlib.redirect_stdout(out):
            m.run()
        for hidden in (self.mail,'test-key','proof-fixture'):self.assertNotIn(hidden,out.getvalue())
        return out.getvalue()
    def test_secret_types(self):
        for name,version in [('BREVO_KEY','1'),('RECIPIENT','2')]:
            with patch.object(m.subprocess,'check_output',return_value=b"fake") as result:
                m.secret(name)
                self.assertEqual(result.call_args.args[0][4],version)
    def test_setup(self):
        self.setup=True
        with patch.object(m.subprocess,'run',return_value=m.subprocess.CompletedProcess([],0,b'{"name":"test/versions/2"}')) as save:
            self.exercise()
            self.assertEqual(save.call_count,1)
            self.assertEqual(save.call_args.kwargs['input'],self.mail.encode())
            self.assertNotIn(self.mail,str(save.call_args.args))
            self.assertEqual(len(self.post),1)
    def test_existing_no_change(self):
        self.setup=self.found=True
        with patch.object(m.subprocess,'run') as save:
            with self.assertRaises(SystemExit):self.exercise()
            save.assert_not_called()
            self.assertFalse(self.post)
    def test_one_send(self):
        self.exercise()
        with self.assertRaises(SystemExit):self.exercise()
        self.assertEqual(len(self.post),1)
    def test_concurrent(self):
        self.duplicate=True
        with self.assertRaises(SystemExit):self.exercise()
        self.assertFalse(self.post)
    def test_timeout(self):
        self.timeout=True
        with self.assertRaises(TimeoutError):self.exercise()
        with self.assertRaises(SystemExit):self.exercise()
        self.assertEqual(len(self.post),1)
    def test_existing_contact(self):
        self.found=True
        with self.assertRaises(SystemExit):self.exercise()
        self.assertFalse(self.lock)
    def test_denied(self):
        self.contactstatus=403
        with self.assertRaises(SystemExit):self.exercise()
        self.assertFalse(self.lock)
    def test_proof(self):
        self.proof=403
        with self.assertRaises(SystemExit):self.exercise()
        self.assertFalse(self.lock)
    def test_wrong_recipient(self):
        with self.assertRaises(SystemExit):self.exercise(address='other@example.invalid')
        self.assertFalse(self.lock)
    def test_consent(self):
        with self.assertRaises(SystemExit):self.exercise(consent='')
        self.assertFalse(self.lock)
    def test_check(self):
        self.lock=True
        self.assertIn('PENDING',self.exercise('CHECK'))
        self.found=True
        self.assertIn('PASS',self.exercise('CHECK'))
        self.assertFalse(self.post)
unittest.main()
