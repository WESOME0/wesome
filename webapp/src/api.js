import { authHeader } from './tg.js'

async function request(method, path, body) {
  const headers = { Authorization: authHeader() }
  let payload
  if (body instanceof FormData) payload = body
  else if (body !== undefined) {
    headers['Content-Type'] = 'application/json'
    payload = JSON.stringify(body)
  }
  const res = await fetch(path, { method, headers, body: payload })
  const data = await res.json().catch(() => null)
  if (!res.ok) {
    let msg = data?.detail
    if (Array.isArray(msg)) msg = msg.map((d) => d.msg).join('; ')
    throw new Error(msg || `Ошибка ${res.status}`)
  }
  return data
}

export const api = {
  me: () => request('GET', '/api/me'),
  register: (data) => request('POST', '/api/register', data),
  setLang: (lang) => request('POST', '/api/me/lang', { lang }),
  products: () => request('GET', '/api/products'),
  createOrder: (data) => request('POST', '/api/orders', data),
  orders: () => request('GET', '/api/orders'),
  adminProducts: () => request('GET', '/api/admin/products'),
  createProduct: (data) => request('POST', '/api/admin/products', data),
  updateProduct: (id, data) => request('PUT', `/api/admin/products/${id}`, data),
  setProductFlags: (id, data) => request('PATCH', `/api/admin/products/${id}`, data),
  deleteProduct: (id) => request('DELETE', `/api/admin/products/${id}`),
  banners: () => request('GET', '/api/banners'),
  adminBanners: () => request('GET', '/api/admin/banners'),
  createBanner: (data) => request('POST', '/api/admin/banners', data),
  updateBanner: (id, data) => request('PUT', `/api/admin/banners/${id}`, data),
  deleteBanner: (id) => request('DELETE', `/api/admin/banners/${id}`),
  moveBanner: (id, direction) => request('POST', `/api/admin/banners/${id}/move`, { direction }),
  contacts: () => request('GET', '/api/contacts'),
  saveContacts: (data) => request('PUT', '/api/admin/contacts', data),
  upload: (file) => {
    const fd = new FormData()
    fd.append('file', file)
    return request('POST', '/api/admin/upload', fd)
  },
}
