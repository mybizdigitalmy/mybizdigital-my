"""PHASE1-020F.4. Python 3 in Cloud Shell. audit (default) or apply.
Only network preparation. Never attaches a service or sends a message.
Keep the terminal open. If interrupted, audit before resuming. A reserved
IP can incur charges even if NAT creation fails. No automatic deletion.
For later retirement, first check consumers and remove any Brevo approval,
then review NAT, address, router, subnet and network removal in that order.
Never remove shared resources or disable APIs as part of that cleanup.
"""
import json, subprocess, sys, time, re
P, N, R = 'mybizdigital-staging', '421680894014', 'asia-southeast1'
base = 'mbd-020f4'
net, sub, router, ip, nat = [base+'-'+x for x in ('vpc','subnet','router','ip','nat')]
region = '--region='+R
cidr = '10.204.4.0/26'
marker = 'mbd-phase1-020f4-staging-only'
api = 'compute.googleapis.com'

class Hold(Exception): pass

def check(ok, why):
    if not ok:
        raise Hold(why)

def call(*args, missing=False):
    name = ' '.join(a for a in args[:4] if not a.startswith('--'))
    try:
        r = subprocess.run(['gcloud',*args,'--project='+P,'--quiet','--format=json'],
                           stdin=subprocess.DEVNULL, capture_output=True,text=True,timeout=300)
    except subprocess.TimeoutExpired:
        raise Hold(name+' timed out. Outcome unknown.')
    if r.returncode:
        if missing and re.search(r"resource [^\n]+ was not found|NOT_FOUND: The resource",r.stderr,re.I):
            return None
        reason = re.search(r'PERMISSION_DENIED|SERVICE_DISABLED|QUOTA_EXCEEDED|ALREADY_EXISTS|RESOURCE_EXHAUSTED|INVALID_ARGUMENT|BILLING_DISABLED|not authorized|unrecognized arguments',r.stderr,re.I)
        raise Hold(name+' failed '+(reason[0] if reason else '(check permissions and API state)'))
    return json.loads(r.stdout or 'null')

def identity():
    bindings=call('projects','get-iam-policy',P)['bindings']
    default='serviceAccount:'+N+'-compute@developer.gserviceaccount.com'
    for b in bindings:
        members=b.get('members',[])
        check(not {'allUsers','allAuthenticatedUsers'}.intersection(members),'public project grant')
        check(default not in members or b['role'] not in ('roles/editor','roles/owner'),
              'default compute account has elevated project access')

def matches(link, path):
    return any(str(link).endswith('/projects/'+p+'/'+path) for p in (P,N))

def main(apply):
    print('020F.4',P,R,'apply' if apply else 'audit',flush=True)
    active=subprocess.check_output(['gcloud','config','get-value','project'],text=True,stderr=subprocess.DEVNULL,timeout=30).strip()
    check(active==P,'select the staging project in Cloud Shell')
    p=call('projects','describe',P)
    check(p['projectId']==P and str(p['projectNumber'])==N and p['lifecycleState']=='ACTIVE','project identity')
    b=call('billing','projects','describe',P)
    check(b.get('billingEnabled') is True and b.get('billingAccountName'),'billing inactive or unverified. No billing changes.')
    print('PASS staging project and active billing')
    identity()
    def enabled():
        return any(x.get('config',{}).get('name')==api or x.get('name','').endswith('/'+api)
                   for x in call('services','list','--enabled'))
    if not enabled():
        check(apply,'Compute Engine API is off. Audit made no changes.')
        print('Enabling Compute Engine API for staging networking only',flush=True)
        call('services','enable',api)
        for _ in range(18):
            if enabled(): break
            time.sleep(5)
        else: raise Hold('API activation pending')
        time.sleep(10)
        identity()
    print('PASS direct IAM screen and Compute API',flush=True)
    def ensure(kind, name, *flags):
        group=('compute',*kind.split())
        loc=() if name==net else (region,)
        item=call(*group,'describe',name,*loc,missing=True)
        if item is None:
            check(apply,'absent '+name)
            if name==ip: print('BILLABLE static IP reservation begins here',flush=True)
            print('Creating',name,flush=True)
            call(*group,'create',name,*loc,'--description='+marker,*flags)
            item=call(*group,'describe',name,*loc)
        check(item['name']==name and item.get('description')==marker,'unexpected resource '+name)
        if loc: check(matches(item.get('region'),'regions/'+R),'wrong region')
        print('Found marked',name,flush=True)
        return item
    v=ensure('networks',net,'--subnet-mode=custom','--bgp-routing-mode=regional')
    prefix='regions/'+R+'/'
    subpath=prefix+'subnetworks/'+sub
    check(not v.get('autoCreateSubnetworks') and not v.get('peerings') and
          all(matches(s,subpath) for s in v.get('subnetworks',[])), 'unexpected network configuration')
    def same_network(obj):
        return matches(obj.get('network'),'global/networks/'+net)
    check(not any(same_network(x) for x in call('compute','firewall-rules','list')),'review firewall rules')
    s=ensure('networks subnets',sub,'--network='+net,'--range='+cidr)
    check(same_network(s) and s['ipCidrRange']==cidr and not s.get('secondaryIpRanges')
          and s.get('purpose','PRIVATE')=='PRIVATE','subnet drift')
    def validate_router(obj):
        check(same_network(obj) and not obj.get('interfaces') and not obj.get('bgpPeers'),'router drift')
        nats=obj.get('nats',[])
        if not nats: return False
        n=nats[0]
        check(len(nats)==1 and n['name']==nat and n['natIpAllocateOption']=='MANUAL_ONLY'
              and len(n['natIps'])==1 and matches(n['natIps'][0],prefix+'addresses/'+ip)
              and n['sourceSubnetworkIpRangesToNat']=='LIST_OF_SUBNETWORKS'
              and len(n['subnetworks'])==1 and matches(n['subnetworks'][0]['name'],subpath)
              and n['subnetworks'][0]['sourceIpRangesToNat']==['PRIMARY_IP_RANGE']
              and not n.get('rules') and not n.get('drainNatIps'),'NAT scope or address mismatch')
        return True
    present=validate_router(ensure('routers',router,'--network='+net))
    if present:
        # Never replace an address referenced by an existing NAT.
        apply=False
    def address():
        a=ensure('addresses',ip,'--network-tier=PREMIUM')
        check(a['addressType']=='EXTERNAL' and a.get('ipVersion','IPV4')=='IPV4'
              and a.get('networkTier')=='PREMIUM' and a.get('address'),'address mismatch')
        return a
    a=address()
    if not present:
        check(apply and a['status']=='RESERVED' and not a.get('users'),'NAT absent or IP already in use')
        print('Connecting only the newsletter subnet to Cloud NAT',flush=True)
        call('compute','routers','nats','create',nat,region,'--router='+router,
             '--nat-custom-subnet-ip-ranges='+sub,'--nat-external-ip-pool='+ip)
    check(validate_router(call('compute','routers','describe',router,region)),'NAT pending')
    for _ in range(12):
        a=call('compute','addresses','describe',ip,region)
        if a.get('status')=='IN_USE': break
        time.sleep(5)
    check(a.get('status')=='IN_USE' and a.get('description')==marker,'address attachment pending')
    identity()
    print('PASS staging network, isolated subnet and single static NAT address in use')
    print('DONE network configuration only. Cloud Run attachment and Brevo verification pending.')
    print('No email, website deployment or billing plan change.')

if __name__=='__main__':
    try:
        check(sys.argv[1:] in ([],['audit'],['apply']),'use audit or apply')
        main(sys.argv[1:]==['apply'])
    except (Exception,KeyboardInterrupt) as e:
        print('HOLD',str(e) if isinstance(e,Hold) else type(e).__name__)
        print('Check staging before retrying. Any reserved IP can continue to incur charges.')
        print('Read-only status: python3 ~/mbd-020f4.py audit')
        sys.exit(1)
