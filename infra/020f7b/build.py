import sys,zipfile,hashlib
from pathlib import Path
def read(p):return Path(p).read_text()
def compile_assets(project):
    def src(path):return read(Path(project)/path)
    # Resolve only first-party modules pinned to the verified staging source.
    common=src('functions/newsletter-guards.mjs')+src('functions/newsletter.mjs')+src('functions/staging-newsletter.mjs')
    common='\n'.join(l for l in common.splitlines() if not l.startswith(('import ','export {'))).replace('export ','')
    app=src('functions/website-020f.mjs').split('if(process.argv[1]')[0]
    app='\n'.join(l for l in app.splitlines() if not l.startswith('import ')).replace('export function','function')
    app=app.replace("reservedAt:new Date(),","version:env.RECIPIENT_VERSION, reservedAt:new Date(),")
    app=app.replace("if(req.url!=='/api/newsletter')", """if(operatorAllowed(env,req)) return reply(200,await statusCheck(env,db,send))
      if(req.url!=='/api/newsletter')""")
    app=app.replace("if (Date.now() >= Number(env.MBD_TEST_UNTIL_MS))", "if (env.MBD_020F!=='one-confirmation' || !(Date.now()<Number(env.MBD_TEST_UNTIL_MS)))")
    assert app.count("website-020f-once")==1
    app=app.replace("website-020f-once","website-020f7b-once")
    app=app.replace("const data = JSON.parse(options.body);","if (!differentInbox(env)) throw Error('Invalid replacement'); const data = JSON.parse(options.body);")
    assert "if (!differentInbox(env))" in app
    server="""'use strict'
const {createHash,createHmac,timingSafeEqual}=require('node:crypto')
const {isIP}=require('node:net')
const {createServer}=require('node:http')
"""+common+'\n'+app+'\n'+read('status.js')+"""
if(process.env.K_SERVICE){
  const {initializeApp}=require('firebase-admin/app')
  const {getFirestore}=require('firebase-admin/firestore')
  const db=getFirestore(initializeApp({projectId:project}))
  const http=website(process.env,db)
  http.requestTimeout=10000
  http.headersTimeout=8000
  http.listen(Number(process.env.PORT),'0.0.0.0')
}else module.exports={website,statusCheck}
"""
    helper=src('scripts/phase1-newsletter.mjs').split('// Only attach')[0]
    helper=helper[helper.index('export function prepareNewsletter'):].replace('export function','function')
    helper=helper.replace('Confirmation request unverified. Check the test logs before retrying.','Request unverified. Return to Cloud Shell. Do not resubmit.')
    client=src('scripts/website-020f.mjs')
    client=client[client.index('// An ephemeral'):].replace('#test-020f=','#test-020f7b=')
    client=client.replace("start(document.querySelector('#mbd-site-footer'), invite[1]);","""const footer=document.querySelector('#mbd-site-footer');
  start(footer, invite[1]);
  footer.querySelector('.mbd-f-subscribe-box').scrollIntoView({block:'center'});""")
    client=src('functions/preview-config.mjs').replace('export const','const')+'\n'+helper+'\n'+client
    Path('server.cjs').write_text(server)
    Path('client7.js').write_text(client)
if __name__=='__main__':
    compile_assets(sys.argv[1])
    if len(sys.argv)>2:
        with zipfile.ZipFile(sys.argv[2]) as z,zipfile.ZipFile(sys.argv[3],'w',zipfile.ZIP_DEFLATED) as out:
            for k in ('network.py','prior.py','checks.py','qa.cjs','client.js'):out.writestr(k,z.read(k))
            base=z.read('__main__.py').decode().split('def main(mode):')[0]
            base=base.replace('for _ in range(15):','for _ in range(75):')
            out.writestr('base.py',base)
            for p in ('server.cjs','client7.js','control.py','README.md'):
                out.write(p,'__main__.py' if p=='control.py' else p)
