"""Trusted operator console only. No HTTP route for staff operations."""
import os,re,secrets,time,datetime
from store import local_store
from service import FORMS,require,Reject,keyed,digits,CODE
from mail import queue

def local():
    store=local_store()
    def init(get,put):
        value=get('private-key')
        if not value:
            value=secrets.token_hex(32)
            put('private-key',value)
        return bytes.fromhex(value)
    return store,store.atomic(init)

def decide(db,ref,decision):
    require(decision in ('approved','declined','shortlisted','suspended'))
    def apply(get,put):
        row=get('app-'+ref)
        require(row,404)
        affiliate=row['role']=='affiliate'
        if row['state']==decision:return row
        if decision=='suspended':
            require(affiliate and row['state']=='approved',409)
            put('code-'+row['code'],dict(active=False,reference=ref))
        else:
            require(row['state']=='pending' and (decision=='declined' or (decision=='approved' if affiliate else decision=='shortlisted')),409)
            if affiliate and decision=='approved':
                code='MBD-A'+secrets.token_hex(6).upper()
                require(not get('code-'+code),409)
                row['code']=code
                put('code-'+code,dict(active=True,reference=ref))
                queue(put,row,'approved')
        row.update(state=decision,reviewed=int(time.time()))
        put('app-'+ref,row)
        put('audit-'+ref+'-'+decision,dict(decision=decision,at=row['reviewed']))
        return row
    return db.atomic(apply)

def attribute(db,secret,code,phone):
    require(re.fullmatch(CODE,code) and re.fullmatch(r'\+?[0-9]{7,15}',phone))
    key='lead-'+keyed(secret,'mobile:'+digits(phone))
    def record(get,put):
        agent=get('code-'+code)
        require(agent and agent['active'],409)
        member=get('app-'+agent['reference'])
        require(member and member['state']=='approved' and digits(member['fields'][2])!=digits(phone),409)
        require(not get(key),409)
        now=int(time.time())
        result=dict(code=code,verified=now,eligibleUntil=now+30*86400)
        put(key,result)
        return result
    return db.atomic(record)

def safe(value):
    return ''.join(c for c in str(value) if c.isprintable() or c=='\n')
def menu(db,secret,origin):
    while True:
        rows=sorted(db.applications(),key=lambda r:r['created'],reverse=True)
        print('\nMYBIZDIGITAL   /   Applications')
        for i,r in enumerate(rows,1):
            print(i,r['reference'],r['role'],r['state'])
        print('No applications yet.' if not rows else 'Choose a number to review an application.')
        cmd=input('Enter refreshes | R record verified referral | Q quit > ').strip().upper()
        if cmd=='Q':break
        try:
            if cmd=='R':
                code=input('Active code from the first verified WhatsApp enquiry > ').strip().upper()
                number=input('New customer number with country code, digits only > ').strip()
                if input('Verified new customer, no self-referral? Type YES > ')=='YES':
                    result=attribute(db,secret,code,number)
                    print('Recorded. Eligible until',datetime.datetime.fromtimestamp(result['eligibleUntil']).isoformat())
                continue
            if not cmd.isdigit() or not 1<=int(cmd)<=len(rows):continue
            row=rows[int(cmd)-1]
            for field,value in zip(FORMS[row['role']],row['fields']):print(field['label'],safe(value))
            if 'resume' in row:
                print('Resume text',row['resume']['pages'],'pages')
                print(safe(row['resume']['text']) or 'Image-only PDF. Text unavailable. Original quarantined.')
            ref=row['reference']
            for kind in ('team','receipt','approval'):
                mail=db.atomic(lambda get,put:get('mail-'+ref+'-'+kind))
                if mail:print('Email',kind,mail['state'])
            if row['state']=='pending':
                yes='approved' if row['role']=='affiliate' else 'shortlisted'
                action=input('Type '+yes+' or declined, or press Enter to go back > ').strip()
                if action in (yes,'declined'):row=decide(db,ref,action)
            if row['state']=='approved':
                print('Share link for this environment only',origin+'/?ref='+row['code']+'#products')
                if input('Enter to return or type suspended to deactivate > ')=='suspended':
                    decide(db,ref,'suspended')
        except Reject:print('Not recorded. Check the details, existing attribution and application status.')

if __name__=='__main__':
    import sys
    if sys.argv[1:]==['--staging']:
        from store import Firestore
        from service import STAGE
        menu(Firestore('mybizdigital-staging'),os.environ['INTAKE_KEY'].encode(),STAGE)
    elif not sys.argv[1:]:menu(*local(),'http://127.0.0.1:8721')
