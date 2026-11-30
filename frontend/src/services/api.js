// Thin fetch wrapper. The current demo user is sent as headers on every call;
// the server enforces all role rules.
let actor = { name: 'Lakshmi', role: 'operator' }
export const setActor = (a) => { actor = a }

async function request(method, path, body, isForm = false) {
  const headers = { 'X-Actor-Name': actor.name, 'X-Actor-Role': actor.role }
  if (body && !isForm) headers['Content-Type'] = 'application/json'
  const res = await fetch(`/api${path}`, {
    method, headers, body: body ? (isForm ? body : JSON.stringify(body)) : undefined,
  })
  const text = await res.text()
  const data = text ? JSON.parse(text) : null
  if (!res.ok) {
    const d = data?.detail
    const msg = typeof d === 'string' ? d : d?.message
      ? `${d.message}: ${(d.problems || []).join('; ')}` : Array.isArray(d) ? d.map((x) => x.msg).join('; ') : res.statusText
    throw new Error(msg)
  }
  return data
}

export const api = {
  get: (p) => request('GET', p),
  post: (p, b) => request('POST', p, b || {}),
  patch: (p, b) => request('PATCH', p, b),
  form: (p, fd) => request('POST', p, fd, true),
}
