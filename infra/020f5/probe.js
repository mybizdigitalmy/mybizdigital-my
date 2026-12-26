// Cloud Run only. No inbound values are forwarded and no payload is logged.
const env = process.env
const digest = text => require('node:crypto').createHash('sha256').update(text).digest('hex')
const get = (url, headers) => fetch(url, {
  method: 'GET', redirect: 'error', signal: AbortSignal.timeout(5500), headers
})
async function probe() {
  if (env.K_SERVICE !== 'mbd-newsletter-020d' || env.GCLOUD_PROJECT !== 'mybizdigital-staging' ||
      !env.MBD_STAGING_BREVO_KEY || env.MBD_STAGING_RECIPIENT || env.MBD_PRIVATE_DOI ||
      !(Date.now() < Number(env.CHECK_UNTIL))) return 'closed'
  try {
    const response = await get('https://api.ipify.org', {})
    if (response.status !== 200) return 'ip_wait'
    if (digest((await response.text()).trim()) !== env.EXPECTED_SHA) return 'wrong_ip'
  } catch { return 'ip_wait' }
  try {
    const response = await get('https://api.brevo.com/v3/contacts/lists/4', {'api-key':env.MBD_STAGING_BREVO_KEY})
    if (response.status !== 200) return 'brevo_' + response.status
    const data = await response.json()
    return data.id === 4 && data.name === 'MyBizDigital Staging DOI' && data.folderId === 1 ? 'verified' : 'wrong_list'
  } catch { return 'brevo_unavailable' }
}
require('node:http').createServer(async (req,res) => {
  res.setHeader('cache-control','no-store')
  if (req.url !== '/check-020f5' || req.method !== 'GET') return res.writeHead(404).end()
  const result = await probe()
  res.writeHead(200,{'content-type':'application/json'}).end(JSON.stringify({result,revision:env.K_REVISION}))
}).listen(Number(env.PORT),'0.0.0.0')
