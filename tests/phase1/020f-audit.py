from pathlib import Path
from runpy import run_path
from unittest.mock import patch
import io, contextlib, json
audit = run_path('infra/020f/check-020f.py')
def mock(cmd,**kwargs):
    assert not set(cmd).intersection({'access','deploy','add','delete','remove','update','create','enable'})
    if cmd[1]=='config': return audit['PROJECT']
    assert '--project=mybizdigital-staging' in cmd and '--quiet' in cmd
    if cmd[1]=='projects':
        return json.dumps({'bindings':[{'members':[audit['MEMBER']],'role':'projects/mybizdigital-staging/roles/mbdNewsletterBackend',
          'condition':{'expression':'resource.name == "projects/mybizdigital-staging/databases/(default)"'}}]+extra})
    if cmd[1]=='iam': return json.dumps({'stage':'GA','includedPermissions':['datastore.'+k for k in
        ['databases.get','entities.get','entities.create','entities.update']]})
    if cmd[1]=='secrets':return json.dumps({'bindings':[{'role':'roles/secretmanager.secretAccessor','members':[audit['MEMBER']]}]})
    if cmd[3]=='get-iam-policy':return '{}'
    if cmd[3]=='list':return '[]'
    return json.dumps({'metadata':{},'spec':{'template':{'spec':{'serviceAccountName':audit['SA']}}},
        'status':{'latestReadyRevisionName':audit['SERVICE']+'-00001-p9b'}})
for extra in [[],[{'members':[audit['BUILDER']],'role':'roles/run.builder'}]]:
    with patch('subprocess.check_output',mock),contextlib.redirect_stdout(io.StringIO()) as out:
        audit['main']()
    assert out.getvalue().count('REVIEW')==len(extra)
    assert 'Done.' in out.getvalue()
print('PASS metadata audit with and without builder grant')
