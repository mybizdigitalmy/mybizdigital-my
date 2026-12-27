"""Transactional drafts. A transport must be bound separately by an authorized operator."""
def queue(put,record,event):
    ref=record['reference']
    affiliate=record['role']=='affiliate'
    team='affiliates' if affiliate else 'careers'
    recipient=record['fields'][1]
    def add(kind,target,body):
        put('mail-'+ref+'-'+kind,dict(state='held',reference=ref,recipient=target,
            subject='MyBizDigital application '+ref,text=body))
    if event=='received':
        add('team',team+'@mybizdigital.my','New '+record['role']+' application '+ref+'. Review it in the private application register.')
        add('receipt',recipient,'We received your application. Your reference is '+ref+'. We will review it and contact you about the next steps.')
    elif event=='approved' and affiliate:
        add('approval',recipient,'Your affiliate application has been approved. Your code is '+record['code']+'. Contact our team for your shareable link.')

def payload(draft,sender):
    if sender not in ('careers@mybizdigital.my','affiliates@mybizdigital.my'):raise ValueError()
    return dict(sender={'email':sender,'name':'MyBizDigital'},to=[{'email':draft['recipient']}],
                subject=draft['subject'],textContent=draft['text'])

def deliver_one(db,ref,kind,*,approved=False,transport=None):
    """Explicitly authorized dispatcher only. Never called from intake or the operator menu."""
    if approved is not True or not callable(transport) or kind not in ('team','receipt','approval'):
        raise PermissionError('Delivery disabled')
    key='mail-'+ref+'-'+kind
    def claim(get,put):
        draft=get(key)
        app=get('app-'+ref)
        if not draft or not app or draft['state']!='held' or draft['reference']!=ref:
            raise PermissionError('Unavailable')
        if kind=='approval' and app['state']!='approved':raise PermissionError('Unavailable')
        sender=('affiliates' if app['role']=='affiliate' else 'careers')+'@mybizdigital.my'
        if draft['recipient']!=(sender if kind=='team' else app['fields'][1]):
            raise PermissionError('Destination changed')
        put(key,dict(draft,state='reserved'))
        return payload(draft,sender)
    request=db.atomic(claim)
    # No retries, including transport failures and ambiguous responses.
    state='unverified'
    try:
        if transport('https://api.brevo.com/v3/smtp/email',request)==201:state='accepted'
    except Exception:pass
    def finish(get,put):
        draft=get(key)
        if draft['state']!='reserved':raise PermissionError()
        put(key,dict(draft,state=state))
    db.atomic(finish)
    return state
