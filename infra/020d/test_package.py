"""Run with python3 infra/020d/test_package.py path/to/mbd-020d.pyz. Offline."""
import json, sys, unittest, runpy, zipfile
from unittest.mock import patch
bundle=sys.argv.pop()
sys.path.insert(0,bundle)
d=runpy.run_path(bundle,run_name='check')['main'].__globals__
p=d['PROJECT']
class Package(unittest.TestCase):
    def setUp(self):
        self.calls=[]
        self.existing=False
        self.public=False
        self.active=p
        self.anon=403
    def command(self,*args):
        self.calls.append(args)
        op=args[:2]
        if op==('iam','service-accounts'): return {'email':d['EMAIL']}
        if op==('iam','roles'): return {'includedPermissions':list(d['verify_runtime'].__globals__['PERMS']),'stage':'GA'}
        if op==('projects','get-iam-policy'):
            return {'bindings':[{'members':[d['MEMBER']],'role':'projects/'+p+'/roles/mbdNewsletterBackend',
                'condition':{'expression':'resource.name == "projects/'+p+'/databases/(default)"'}}]}
        if op==('firestore','databases'):return {'locationId':d['REGION'],'type':'FIRESTORE_NATIVE'}
        if op==('secrets','versions'):return {'state':'ENABLED'}
        if op==('secrets','get-iam-policy'):return {'bindings':[{'role':d['ACCESS'],'members':[d['MEMBER']]}]}
        if op==('services','list'):return []
        if op==('services','enable'):return
        if op==('run','deploy'):
            self.assertIn('--no-allow-unauthenticated',args)
            self.assertNotIn('BREVO',str(args))
            self.assertNotIn('RECIPIENT',str(args))
            return
        if op==('run','services'):
            if args[2]=='list':return [{'metadata':{'name':d['SERVICE']}}] if self.existing else []
            if args[2]=='get-iam-policy':return {'bindings':[{'members':['allUsers']}]} if self.public else {}
            env=[{'name':n,'valueFrom':{'secretKeyRef':{'name':n,'key':'1'}}} for n in d['BOUND']]
            env.extend([{'name':'GCLOUD_PROJECT','value':p},{'name':'MBD_STAGING_LIST','value':'4'}])
            return {'metadata':{'labels':{'phase':'mbd020d'}},'spec':{'template':{
                'metadata':{'annotations':{'autoscaling.knative.dev/maxScale':'1'}},
                'spec':{'serviceAccountName':d['EMAIL'],'containerConcurrency':1,'containers':[{'env':env}]}}},
                'status':{'url':'https://mbd-newsletter-020d-example.run.app',
                'latestReadyRevisionName':'mock','latestCreatedRevisionName':'mock'}}
        self.fail(str(args))
    def exercise(self,answer):
        def call(_,path,body,headers):
            self.status,self.message={'/api/newsletter':(404,'unavailable'),'/verify':(403,'rejected'),
                '/probe':(200,'quota-verified')}[path] if headers else (self.anon,'')
        self.read=lambda n:json.dumps({'status':self.message,'delivery':False})
        self.close=lambda:None
        self.request=call
        self.getresponse=lambda:self
        with patch.object(sys,'argv',[bundle]), patch('builtins.input',return_value=answer), \
             patch.dict(d,cloud=self.command),patch.dict(d['verify_runtime'].__globals__,cloud=self.command), \
             patch('subprocess.check_output',return_value=self.active),patch('http.client.HTTPSConnection',return_value=self):
            d['main']()
    def test_deploy(self):
        self.exercise('DEPLOY')
        self.assertEqual(sum(c[:2]==('run','deploy') for c in self.calls),1)
    def test_abort(self):
        self.exercise('')
        self.assertFalse(any(c[1] in ('deploy','enable') for c in self.calls))
    def test_wrong_project(self):
        self.active='prod'
        with self.assertRaises(SystemExit):self.exercise('DEPLOY')
        self.assertFalse(self.calls)
    def test_existing(self):
        self.existing=True
        with self.assertRaises(SystemExit):self.exercise('DEPLOY')
        self.assertFalse(any(c[1]=='deploy' for c in self.calls))
    def test_public(self):
        self.public=True
        with self.assertRaises(SystemExit):self.exercise('VERIFY')
    def test_anon(self):
        self.anon=200
        with self.assertRaises(SystemExit):self.exercise('VERIFY')
    def test_archive(self):
        with zipfile.ZipFile(bundle) as z:
            self.assertEqual(set(z.namelist()),{'__main__.py','bootstrap.py'}|{'runtime/'+n for n in d['FILES']})
            for n in z.namelist():
                self.assertNotIn(b'api.brevo.com',z.read(n))
unittest.main()
