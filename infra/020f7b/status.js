// Only a digest of a separate, high-entropy operator credential is deployed.
function operatorAllowed(env,req){
  const code=req.headers['x-mbd-operator']
  return req.method==='GET' && req.url==='/operator-020f7b' &&
    env.GCLOUD_PROJECT===project && env.K_SERVICE===service &&
    hex.test(code) && hex.test(env.OP_SHA) &&
    timingSafeEqual(createHash('sha256').update(code).digest(),Buffer.from(env.OP_SHA,'hex'))
}
async function statusCheck(env,db,send){
  const email=env.MBD_STAGING_RECIPIENT, key=env.MBD_STAGING_BREVO_KEY
  const id=env.RECIPIENT_VERSION
  if(!differentInbox(env))return 'same-inbox'
  const reserved=await db.collection('newsletterConsent').doc('website-020f7b-once').get()
  if(reserved.exists && reserved.data().version!==id)return 'previous'
  const list=await send(contacts+'lists/4',{method:'GET',redirect:'error',headers:{'api-key':key},signal:AbortSignal.timeout(5500)})
  if(list.status!==200)return 'list-unavailable'
  const data=await list.json()
  if(data.id!==4||data.folderId!==1||data.name!=='MyBizDigital Staging DOI')return 'wrong-list'
  const r=await send(contacts+encodeURIComponent(email)+'?identifierType=email_id',{
    method:'GET',redirect:'error',headers:{'api-key':key},signal:AbortSignal.timeout(5500)
  })
  if(r.status===404 && (await r.json()).code==='document_not_found')return reserved.exists?'pending':'absent'
  if(r.status!==200)return 'lookup-unavailable'
  const entry=await r.json()
  if(!reserved.exists)return 'existing'
  if(entry.email?.toLowerCase()!==email.toLowerCase()||entry.emailBlacklisted!==false||
     JSON.stringify(entry.listIds)!=='[4]')return 'review'
  return 'confirmed'
}
function inboxKey(address){
  const [local,host]=address.trim().toLowerCase().split('@')
  if(!local || !host)return ''
  const base=local.split('+')[0]
  return ['gmail.com','googlemail.com'].includes(host)
    ? base.replaceAll('.','')+'@gmail.com' : base+'@'+host
}
function differentInbox(env){
  const before=inboxKey(env.BOUNCED_RECIPIENT||'')
  const after=inboxKey(env.MBD_STAGING_RECIPIENT||'')
  return /^[0-9]+$/.test(env.RECIPIENT_VERSION) && Number(env.RECIPIENT_VERSION)>4 &&
    !!before && !!after && before!==after
}
