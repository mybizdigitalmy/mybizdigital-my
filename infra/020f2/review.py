"""020F.2 final review. Read-only. No provider credentials or Cloud Build submissions."""
import gzip, hashlib, io, json, re, subprocess, sys, tarfile, zipfile
from pathlib import Path
import checks as c

P,N,R=c.PROJECT,c.NUMBER,c.REGION
ID='19f69e2b-a684-43a4-9280-88a4b73ef9b0'
TAG='mbd-020f2-v2-8c6aa045'
ORIGINAL='run-sources-'+P+'-'+R
BUCKETS={ORIGINAL,P+'_cloudbuild',P+'_'+R+'_cloudbuild'}
MARK=Path.home()/('.'+TAG+'.submitted')
IMAGE='mbd-validation:020f2'
require=c.require
issues=[]

def review(name,fn):
    try:
        fn()
        print('PASS',name)
    except Exception as e:
        issues.append(name)
        print('REVIEW',name,'-',str(e) if isinstance(e,c.Stop) else type(e).__name__)

def match_archive(raw,manifest):
    require(0<len(raw)<524288,'Archive unavailable or oversized')
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as g:
        data=g.read(1048577)
    require(len(data)<=1048576,'Unexpected decompressed size')
    seen=set()
    with tarfile.open(fileobj=io.BytesIO(data),mode='r:') as t:
        for f in t:
            require(f.isfile() and f.name in manifest and f.name not in seen and f.mode==0o644,
                    'Unexpected file, duplicate or mode')
            require(hashlib.sha256(t.extractfile(f).read()).hexdigest()==manifest[f.name],
                    'Source digest mismatch')
            seen.add(f.name)
    require(len(seen)==7 and seen==set(manifest),'Incomplete source')

def read_archive(bucket,obj,generation=''):
    require(bucket in BUCKETS and re.fullmatch(r'[a-zA-Z0-9_./+-]{1,250}',obj)
            and '..' not in obj and obj.endswith(('.tgz','.tar.gz'))
            and (not generation or re.fullmatch('[1-9][0-9]{0,24}',generation)),
            'Unexpected source location. No object read.')
    meta=c.cloud('storage','buckets','describe','gs://'+bucket,'--raw')
    require(str(meta['projectNumber'])==N and meta['name']==bucket,'Bucket ownership uncertain')
    uri='gs://'+bucket+'/'+obj+('#'+generation if generation else '')
    info=c.cloud('storage','objects','describe',uri)
    version=str(info['generation'])
    require(re.fullmatch('[1-9][0-9]{0,24}',version) and (not generation or version==generation),
            'Unexpected object generation')
    size=int(info['size'])
    require(0<size<524288,'Unexpected archive size')
    if not generation:
        uri+='#'+version
    r=subprocess.run(['gcloud','storage','cat',uri,'--project='+P,'--quiet'],
                     capture_output=True,timeout=90)
    require(r.returncode==0,'Source read unavailable. Check retention and read access.')
    require(len(r.stdout)==size,'Downloaded size differs from metadata')
    return r.stdout

def source(b,manifest):
    sent=b.get('source',{}).get('storageSource',{})
    actual=b.get('sourceProvenance',{}).get('resolvedStorageSource',{})
    where=actual or sent
    bucket=where.get('bucket','')
    obj=where.get('object','')
    generation=str(where.get('generation') or '')
    print('Location',bucket if bucket in BUCKETS else 'unrecognized',
          '| resolved record',bool(actual),'| generation present',bool(generation))
    if actual and sent:
        require(all(actual.get(k)==v for k,v in sent.items() if k in ('bucket','object'))
                and (str(sent.get('generation') or '0')=='0' or str(sent['generation'])==generation),
                'Submitted and resolved sources disagree')
    require(generation,'No generation-pinned source. Current object alone is insufficient.')
    require(obj.startswith(('source/', 'services/mbd-newsletter-020f/'+TAG+'-')),
            'Unrecognized storage prefix')
    raw=read_archive(bucket,obj,generation)
    match_archive(raw,manifest)
    print('PASS exact build generation, 7 source digests and file modes')
    require(MARK.is_file(),'Local submission marker absent')
    marker=MARK.read_text().strip()
    prefix='gs://'+ORIGINAL+'/services/mbd-newsletter-020f/'+TAG+'-'
    require(re.fullmatch(re.escape(prefix)+r'[0-9a-f]{32}\.tgz',marker),'Unexpected marker format')
    if marker!='gs://'+bucket+'/'+obj:
        print('INFO checking staged copy against original upload')
        original=read_archive(ORIGINAL,marker[len('gs://'+ORIGINAL+'/'):])
        require(raw==original,'Archive bytes differ from original upload')
        print('PASS staged archive byte-identical to original upload')
    else:
        print('PASS direct source matches original upload path')

def build_checks(b,smoke):
    require(b['id']==ID and b['projectId']==P and b['status']=='SUCCESS' and
            b['tags']==[TAG] and b['serviceAccount'] in
            ['projects/'+x+'/serviceAccounts/'+c.SA for x in (P,N)],'Build identity or status')
    require(b['options']['logging']=='CLOUD_LOGGING_ONLY' and not any(b.get(k) for k in
            ['images','artifacts','secrets','availableSecrets']) and not b.get('results',{}).get('images'),
            'Unexpected logging, secret or image configuration')
    cmds=[['build','-t',IMAGE,'.'],['run','--rm','--network=none',IMAGE,'node','--input-type=module','-e',smoke]]
    require(len(b['steps'])==2 and all(s['name']=='gcr.io/cloud-builders/docker'
            and s['args']==args and s['status']=='SUCCESS' and not s.get('entrypoint')
            and not s.get('secretEnv') for s,args in zip(b['steps'],cmds)),'Docker step mismatch')

def dependencies():
    services=c.cloud('run','services','list','--platform=managed')
    jobs=c.cloud('run','jobs','list','--region='+R)
    counts=[x for x in services if x['spec']['template']['spec'].get('serviceAccountName',c.DEFAULT)
            in (c.DEFAULT,c.SA) or x['metadata']['name']=='mbd-newsletter-020f']
    print('Run services returned',len(services),'| flagged',len(counts),'| regional jobs',len(jobs))
    require(not counts and not jobs,'Review workloads before changing IAM')

def triggers(region):
    ts=c.cloud('builds','triggers','list','--region='+region)
    n=sum(not t.get('serviceAccount') or t['serviceAccount'].split('/')[-1]==c.DEFAULT for t in ts)
    print('Default or implicit triggers',region,n)
    require(n==0,'Review trigger identities')

def main():
    print('020F.2 read-only |',P,R,ID,flush=True)
    p,_=c.guard()
    print('Default compute direct Editor',any(x['role']=='roles/editor' for x in c.grants(p,c.OLD)))
    with zipfile.ZipFile(sys.argv[0]) as z:
        smoke=z.read('smoke.mjs').decode()
        manifest=json.loads(z.read('sha256.json'))
    try:
        b=c.cloud('builds','describe',ID,c.REGION_ARG)
        require(b['projectId']==P and b['id']==ID,'Unexpected build')
    except Exception:
        issues.append('build unavailable')
        print('REVIEW build unavailable')
    else:
        review('build and both Docker steps',lambda:build_checks(b,smoke))
        review('source verification',lambda:source(b,manifest))
    print('Checking IAM and workload dependencies. Please wait.',flush=True)
    review('builder binding',lambda:require(c.grants(p,c.MEMBER) and
           all(x['role']=='roles/editor' for x in c.grants(p,c.OLD)),'Review direct roles'))
    review('builder identity',lambda:c.validate_sa(c.find_sa() or {}))
    review('private runtime and direct access',c.preflight)
    review('Run workload screen',dependencies)
    for region in ('global',R):
        review('trigger screen '+region,lambda:triggers(region))
    try:
        c.inventory()
    except Exception:
        issues.append('inventory')
    print('SUMMARY | build, source and direct checks:',', '.join(issues) if issues else 'passed')
    print('HOLD Editor removal. Samples, skipped APIs, inherited roles and other regions need separate review.')
    print('Read only. No retry, IAM change, deployment or email.')
    return int(bool(issues))

if __name__=='__main__':
    try:
        sys.exit(main())
    except Exception as e:
        sys.exit('STOP '+(str(e) if isinstance(e,c.Stop) else type(e).__name__)+' | No changes.')
