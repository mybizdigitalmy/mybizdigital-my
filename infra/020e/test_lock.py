"""Only run via the Firestore emulator in the demo project."""
import json, os, http.client, concurrent.futures
assert os.environ['FIRESTORE_EMULATOR_HOST']=='127.0.0.1:8086'
def create(_):
    c=http.client.HTTPConnection('127.0.0.1',8086,timeout=12)
    try:
        c.request('POST','/v1/projects/demo-mbd-020d/databases/(default)/documents/mbdOperatorTests?documentId=phase1-020e-v1',
                  json.dumps({'fields':{'state':{'stringValue':'reserved'}}}),
                  {'Authorization':'Bearer owner','Content-Type':'application/json'})
        return c.getresponse().status
    finally:c.close()
with concurrent.futures.ThreadPoolExecutor(2) as pool:
    statuses=sorted(pool.map(create,range(2)))
assert statuses==[200,409], statuses
print('PASS: single Firestore reservation',statuses)
