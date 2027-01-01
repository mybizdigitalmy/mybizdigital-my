"""Run from built directory with PYTHONPATH pointing at that directory."""
import os,sys,base64,uuid,threading,tempfile,secrets,json,io,concurrent.futures
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from wsgiref.simple_server import make_server
from reportlab.pdfgen.canvas import Canvas
from local import handler, Quiet
from store import Local,Firestore
from owner import decide,attribute
from service import FORMS,Reject,intake,application,STAGE

key=secrets.token_bytes(32)
b=io.BytesIO()
c=Canvas(b)
c.drawString(20,500,'Synthetic test applicant')
c.save()
raw=b.getvalue()
def example(role):
    fields=[]
    for f in FORMS[role]:
        v={'checkbox':True,'email':role+'@example.invalid','tel':'+60123456789','date':'2027-01-01',
           'number':'20','url':'https://example.invalid/work','select':f.get('options',[''])[-1]}.get(f['type'],'Example')
        fields.append(v)
    return dict(role=role,fields=fields,pdf=base64.b64encode(raw).decode() if role!='affiliate' else '',id=str(uuid.uuid4()))
def rejection(call,expected):
    try:call()
    except Reject as e:assert e.code==expected,e.code
    else:raise AssertionError('accepted')
def exercise(db):
    for role in FORMS:
        data=example(role)
        ref=intake(db,key,data)
        assert intake(db,key,data)==ref
        rejection(lambda:intake(db,key,dict(data,id=str(uuid.uuid4()))),409)
        for kind in ['team','receipt']:
            mail=db.atomic(lambda g,p:g('mail-'+ref+'-'+kind))
            assert mail['state']=='held'
        if role=='affiliate':
            state=decide(db,ref,'approved')
            assert state==decide(db,ref,'approved')
            code=state['code']
            rejection(lambda:attribute(db,key,code,'+60123456789'),409)
            r=attribute(db,key,code,'+60123456780')
            assert r['eligibleUntil']-r['verified']==2592000
            rejection(lambda:attribute(db,key,code,'60123456780'),409)
            decide(db,ref,'suspended')
            rejection(lambda:attribute(db,key,code,'60123456781'),409)
        else:
            entry=decide(db,ref,'shortlisted')
            assert 'Synthetic test' in entry['resume']['text']
            assert db.atomic(lambda g,p:g('cv-'+ref+'-0'))['content']==data['pdf']
    assert len(db.applications())==5
    from mail import deliver_one
    messages=[]
    def transport(url,payload):
        assert url=='https://api.brevo.com/v3/smtp/email'
        messages.append(payload)
        return 201
    for allowed in [False,True,True]:
        try:
            result=deliver_one(db,ref,'receipt',approved=allowed,transport=transport)
            assert allowed and result=='accepted'
        except PermissionError:assert not allowed or len(messages)==1
    assert len(messages)==1 and messages[0]['to'][0]['email']=='affiliate@example.invalid'
    assert deliver_one(db,ref,'team',approved=True,transport=lambda *_:503)=='unverified'
    for case in ('consent','choice','url','placeholder','extra','corrupt','size','active','bademail'):
        data=example('general' if case in ('size','corrupt','active') else 'affiliate')
        if case=='consent':data['fields'][-1]=False
        if case=='choice':data['fields'][6:15]=[False]*9
        if case=='placeholder':data['fields'][3]='Select your location'
        if case=='url':data['fields'][15]='javascript:bad'
        if case=='extra':data['admin']=True
        if case=='bademail':data['fields'][1]='a@'
        if case=='corrupt':data['pdf']=base64.b64encode(b'%PDF-1.4\ninvalid\n%%EOF').decode()
        if case=='active':
            from pypdf import PdfWriter
            pdf=PdfWriter()
            pdf.add_blank_page(100,100)
            pdf.add_js('void(0)')
            mem=io.BytesIO();pdf.write(mem);data['pdf']=base64.b64encode(mem.getvalue()).decode()
        if case=='size':data['pdf']='a'*7000000
        rejection(lambda:intake(db,key,data),422)
    for bad in ('Tamil; Tamil','English; ; Tamil','Other:','A'*101,'A\u202eB'):
        data=example('field-sales')
        data['fields'][6]=bad
        rejection(lambda:intake(db,key,data),422)
    data=example('affiliate')
    data['fields'][1]='concurrent@example.invalid'
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        refs=list(pool.map(lambda _:intake(db,key,data),range(2)))
        assert refs[0]==refs[1]
    for extra,code in [({},403),({'HTTP_ORIGIN':STAGE},403),({'HTTP_ORIGIN':STAGE,'CONTENT_LENGTH':'7500000'},413),
                       ({'PATH_INFO':'/api/admin'},404),({'REQUEST_METHOD':'DELETE'},405)]:
        status=[]
        app=application(db,STAGE,key,'placeholder')
        app(dict({'PATH_INFO':'/api/applications','REQUEST_METHOD':'POST','CONTENT_LENGTH':'1','CONTENT_TYPE':'application/json'},**extra),lambda s,h:status.append(s))
        assert status[0].startswith(str(code)),status
    print('PASS',type(db).__name__,'five roles, private CV, deduplication, concurrent creation, review, suspension, first enquiry, held drafts, negative tests')
def browser(db):
    from playwright.sync_api import sync_playwright
    with make_server('127.0.0.1',0,lambda a,b:[],handler_class=Quiet) as http:
        url='http://127.0.0.1:'+str(http.server_port)
        http.set_app(handler(url,db,key))
        threading.Thread(target=http.serve_forever,daemon=True).start()
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'),args=['--no-sandbox'])
            p=b.new_page(reduced_motion='reduce')
            p.set_default_timeout(6000)
            p.add_init_script('window.open=u=>window.draft=decodeURIComponent(u)')
            p.route('**/*',lambda r:r.continue_() if r.request.url.startswith(url+'/') else r.abort())
            errors=[]
            p.on('pageerror',lambda e:errors.append(str(e)))
            for role,width in zip(FORMS,[320,390,768,1024,1440]):
                p.set_viewport_size({'width':width,'height':850})
                p.goto(url+('/affiliate/apply.html' if role=='affiliate' else '/careers/'+role+'/'))
                p.wait_for_selector('form[data-role] button[type=submit]:enabled',state='attached')
                button=p.locator('form[data-role] button[type=submit]')
                button.click()
                assert not p.locator('form[data-role] [role=status]').inner_text().startswith('Application saved')
                fields=p.locator('form[data-role] input:not([type=file],[role=combobox]),form[data-role] select,form[data-role] textarea')
                def choice(name,text,manual=False):
                    box=p.get_by_role('combobox',name=name,exact=True)
                    box.click()
                    if manual:
                        box.fill('Missing')
                        p.get_by_role('option',name='Other — enter manually',exact=True).click()
                        box.fill(text)
                        box.press('Enter')
                    else:
                        box.fill(text)
                        box.press('ArrowDown')
                        box.press('Enter')
                if role=='general':
                    choice('Country','India')
                    choice('State or province (if applicable)','Tamil Nadu')
                    choice('City or area','Chennai')
                    choice('Country','Malaysia')
                    assert p.get_by_role('combobox',name='City or area').input_value()==''
                if role=='affiliate':
                    p.get_by_role('button',name='Clear form').click()
                    assert p.locator('#choice-0').input_value()==''
                choice('State or Federal Territory','Kuala Lumpur')
                choice('City or area','Setapak')
                if role=='field-sales':
                    choice('Languages spoken','Tamil')
                    choice('Languages spoken','English')
                    choice('Languages spoken','Japanese')
                    p.get_by_role('button',name='Remove Japanese').click()
                    choice('Preferred sales territory','Selangor')
                    choice('Preferred sales territory','My district',True)
                    choice('Availability for field visits','Weekdays')
                for i,value in enumerate(example(role)['fields']):
                    el=fields.nth(i)
                    if not el.is_visible():continue
                    if value is True:el.check()
                    elif FORMS[role][i]['type']=='select':el.select_option(label=value)
                    else:el.fill(value)
                if role!='affiliate':
                    p.locator('#cv').set_input_files(dict(name='test.pdf',mimeType='application/pdf',buffer=raw))
                    p.get_by_text('Replace PDF',exact=True).wait_for()
                def form_state():
                    return p.locator('form[data-role]').evaluate("""f=>Array.from(f.elements).filter(x=>!x.closest('.picker-source')).map(x=>[x.value,x.checked,x.files?.length])""")
                before=form_state()
                links=p.locator('form[data-role] a[href]')
                assert links.count()==(2 if role=='affiliate' else 1)
                for i,link in enumerate(links.all()):
                    link.click()
                    p.locator('dialog[open] h1').wait_for()
                    if i:
                        assert p.locator('.policy-body').evaluate('x=>x.scrollTop')>0
                        p.get_by_role('button',name='Close ×').click()
                    else:p.keyboard.press('Escape')
                    p.locator('dialog[open]').wait_for(state='hidden')
                    assert form_state()==before
                    assert link.evaluate('l=>document.activeElement===l')
                if role=='general':
                    p.route('**/api/applications',lambda r:r.fulfill(status=429,json={}),times=1)
                    button.click()
                    p.get_by_text('Too many requests.',exact=False).wait_for()
                    assert form_state()==before
                button.click()
                note=p.locator('form[data-role] [role=status]')
                try:p.get_by_text('Application saved on this computer.',exact=False).wait_for()
                except Exception:
                    print('FAILED',role,p.locator('body').inner_text()[:1500],p.locator('form :invalid').count(),errors);raise
                assert not p.locator('form[data-role]').count()
                p.locator('.receipt-summary summary').click()
                ref=p.locator('.receipt-code').inner_text()
                saved=db.atomic(lambda g,_:g('app-'+ref))
                assert saved['role']==role
                assert saved['fields'][3:5]==(['Kuala Lumpur','Setapak'] if role=='affiliate' else ['Setapak, Kuala Lumpur','Malaysia'])
                if role=='field-sales':assert saved['fields'][5:8]==['Selangor; My district','Tamil; English','Weekdays'],saved['fields'][5:8]
                assert 'Setapak' in p.locator('.receipt-summary').inner_text()
                if role!='affiliate':assert 'test.pdf' in p.locator('.receipt-summary').inner_text()
                assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
                print('PASS browser',role,width,flush=True)
            assert len(db.applications())==5
            ref=next(r['reference'] for r in db.applications() if r['role']=='affiliate')
            code=decide(db,ref,'approved')['code']
            for param,good in [(code,True),('MBD-A000000000000',False),(code+'&ref='+code,False)]:
                p.goto(url+'/?ref='+param+'#products')
                assert p.locator('.mbd-marquee-stars').count()==p.locator('.mbd-marquee-card').count()==90
                assert p.locator('.mbd-feedback-preview-note small').is_visible()
                if good:p.get_by_text('will be included',exact=False).wait_for(state='attached')
                for el in p.locator('[data-mbd-phase1-enquire]').all():
                    el.evaluate('e=>e.click()')
                    draft=p.evaluate('window.draft')
                    assert draft.startswith('https://wa.me/601128194900?text=') and ('Referral code: '+code in draft)==good
                assert p.locator('[data-mbd-phase1-enquire]').count()==5
            assert not errors,errors
            print('PASS 15 WhatsApp drafts, active, unknown and duplicate referral codes')
            b.close()
        http.shutdown()

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td:
        if '--firestore' in sys.argv:exercise(Firestore('demo-mbd-021a'))
        else:
            path=Path(td)/'cases.sqlite'
            exercise(Local(path))
            assert len(Local(path).applications())==6
            browser(Local(Path(td)/'browser.sqlite'))
