// 外から開くときの固定の入口（Cloudflare Workers）。
//   /api/*          家のサーバーへ渡す。サーバーの場所（トンネルの URL）は KV に入っている
//   /__ops/tunnel   家のサーバーが、新しいトンネルの URL を知らせる所。署名を確かめる
//   そのほか        GitHub Pages に置いたゲームとエディタをそのまま返す
// 保存を守る合言葉は家のサーバーが確かめる。ここには置かない。
const PAGES = 'https://conei7.github.io/mouhitotsu'
const TUNNEL = /^https:\/\/[a-z0-9-]+\.trycloudflare\.com$/

function deny(message, status) {
  return new Response(JSON.stringify({ error: message }), { status, headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' } })
}

async function updateTunnel(request, env) {
  if (request.method !== 'POST') return deny('Method not allowed', 405)
  if (!env.TUNNEL_UPDATE_KEY || !env.ORIGIN_CONFIG) return deny('Unavailable', 503)
  const stamp = request.headers.get('x-gpp-timestamp') || ''
  const signature = request.headers.get('x-gpp-signature') || ''
  if (!/^\d{10}$/.test(stamp) || Math.abs(Date.now() / 1000 - Number(stamp)) > 60 || !/^[a-f0-9]{64}$/.test(signature)) return deny('Unauthorized', 401)
  const bytes = await request.arrayBuffer()
  if (bytes.byteLength > 256) return deny('Invalid request', 400)
  let origin
  try { origin = JSON.parse(new TextDecoder().decode(bytes)).origin } catch { return deny('Invalid request', 400) }
  if (typeof origin !== 'string' || !TUNNEL.test(origin)) return deny('Invalid origin', 400)
  const fromHex = value => Uint8Array.from(value.match(/../g), v => parseInt(v, 16))
  const key = await crypto.subtle.importKey('raw', fromHex(env.TUNNEL_UPDATE_KEY), { name: 'HMAC', hash: 'SHA-256' }, false, ['verify'])
  if (!await crypto.subtle.verify('HMAC', key, fromHex(signature), new TextEncoder().encode(stamp + '\n' + origin))) return deny('Unauthorized', 401)
  if (await env.ORIGIN_CONFIG.get('origin') !== origin) await env.ORIGIN_CONFIG.put('origin', origin)
  return new Response(null, { status: 204, headers: { 'cache-control': 'no-store' } })
}

async function api(request, env, url) {
  const origin = await env.ORIGIN_CONFIG.get('origin')
  if (!origin || !TUNNEL.test(origin)) return deny('家のサーバーにつなぎ直しています。少し待ってください', 503)
  const headers = new Headers(request.headers)
  headers.delete('host')
  const init = { method: request.method, headers, redirect: 'manual' }
  if (!['GET', 'HEAD'].includes(request.method)) init.body = request.body
  try {
    const result = await fetch(new URL(url.pathname + url.search, origin), init)
    const out = new Headers(result.headers)
    out.set('cache-control', 'no-store')
    return new Response(result.body, { status: result.status, headers: out })
  } catch { return deny('家のサーバーにつながりません。下書きは端末に残っています', 502) }
}

async function page(request, url) {
  if (!['GET', 'HEAD'].includes(request.method)) return deny('Method not allowed', 405)
  if (url.pathname === '/editor') return Response.redirect(url.origin + '/editor/', 301)
  const path = url.pathname.endsWith('/') ? url.pathname + 'index.html' : url.pathname
  const headers = new Headers()
  const tag = request.headers.get('if-none-match')
  if (tag) headers.set('if-none-match', tag)
  const result = await fetch(PAGES + path, { method: request.method, headers, redirect: 'manual' })
  const out = new Headers()
  for (const name of ['content-type', 'etag', 'last-modified']) if (result.headers.get(name)) out.set(name, result.headers.get(name))
  out.set('cache-control', 'no-cache')
  return new Response(result.body, { status: result.status, headers: out })
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url)
    if (url.pathname === '/__ops/tunnel') return updateTunnel(request, env)
    if (url.pathname.startsWith('/api/')) return api(request, env, url)
    return page(request, url)
  }
}
