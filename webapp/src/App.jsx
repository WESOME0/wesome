import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { api } from './api.js'
import { TEXTS, packKey } from './i18n.js'
import { authHeader, haptic, setBackButton, telegramLang } from './tg.js'
import Register from './screens/Register.jsx'
import Catalog from './screens/Catalog.jsx'
import Product from './screens/Product.jsx'
import Cart from './screens/Cart.jsx'
import Done from './screens/Done.jsx'
import Orders from './screens/Orders.jsx'
import Admin from './screens/Admin.jsx'
import AdminEdit from './screens/AdminEdit.jsx'
import AdminBanners from './screens/AdminBanners.jsx'
import AdminContacts from './screens/AdminContacts.jsx'
import Menu from './screens/Menu.jsx'
import Splash from './Splash.jsx'

const Ctx = createContext(null)
export const useApp = () => useContext(Ctx)

const SCREENS = { catalog: Catalog, product: Product, cart: Cart, done: Done, orders: Orders, register: Register, admin: Admin, adminEdit: AdminEdit, adminBanners: AdminBanners, adminContacts: AdminContacts, menu: Menu }

function loadCart() {
  try {
    return JSON.parse(localStorage.getItem('cart') || '{}')
  } catch {
    return {}
  }
}

export default function App() {
  const [me, setMe] = useState(null)
  const [lang, setLangState] = useState(() => localStorage.getItem('lang') || telegramLang())
  const [products, setProducts] = useState([])
  const [banners, setBanners] = useState([])
  const [contacts, setContacts] = useState(null)
  const [error, setError] = useState(null)
  const [stack, setStack] = useState([{ name: 'catalog' }])
  const [cart, setCart] = useState(loadCart)
  // Заставка: один раз за открытие приложения, не меньше 2,2 с и пока грузятся данные
  const [splash, setSplash] = useState(() => (sessionStorage.getItem('splashShown') ? 'off' : 'on'))
  const [minTimePassed, setMinTimePassed] = useState(false)

  const t = TEXTS[lang] || TEXTS.ru

  const load = useCallback(async () => {
    setError(null)
    try {
      const [meData, list, bannerList, contactsData] = await Promise.all([
        api.me(),
        api.products(),
        api.banners().catch(() => []),
        api.contacts().catch(() => null),
      ])
      setMe(meData)
      setProducts(list)
      setBanners(bannerList)
      setContacts(contactsData)
      if (meData.client?.lang) setLangState(meData.client.lang)
      if (!meData.registered) setStack([{ name: 'register', params: { first: true } }])
    } catch (e) {
      setError(e.message)
    }
  }, [])

  useEffect(() => {
    if (!authHeader()) setError('no-telegram')
    else load()
  }, [load])

  useEffect(() => {
    try {
      localStorage.setItem('cart', JSON.stringify(cart))
    } catch {
      /* приватный режим */
    }
  }, [cart])

  const setLang = useCallback(
    (l) => {
      setLangState(l)
      localStorage.setItem('lang', l)
      if (me?.registered) api.setLang(l).catch(() => {})
    },
    [me],
  )

  const go = useCallback((name, params) => setStack((s) => [...s, { name, params }]), [])
  const back = useCallback(() => setStack((s) => (s.length > 1 ? s.slice(0, -1) : s)), [])
  const reset = useCallback((name, params) => setStack([{ name, params }]), [])

  const productsById = useMemo(() => Object.fromEntries(products.map((p) => [p.id, p])), [products])

  // Корзина: ключ "id|тип:вес" -> количество. Убираем позиции, которых больше нет в каталоге.
  const cartLines = useMemo(
    () =>
      Object.entries(cart)
        .map(([key, qty]) => {
          const [id, pk] = key.split('|')
          const product = productsById[id]
          const pack = product?.packages.find((p) => packKey(p) === pk)
          return pack && qty > 0 ? { key, product, pack, packKey: pk, qty } : null
        })
        .filter(Boolean),
    [cart, productsById],
  )

  const setQty = useCallback((productId, pk, qty) => {
    setCart((c) => {
      const next = { ...c }
      const key = `${productId}|${pk}`
      if (qty > 0) next[key] = qty
      else delete next[key]
      return next
    })
  }, [])

  const addOne = useCallback((product, pack = product.packages[0]) => {
    haptic()
    const key = `${product.id}|${packKey(pack)}`
    setCart((c) => ({ ...c, [key]: (c[key] || 0) + 1 }))
  }, [])

  const clearCart = useCallback(() => setCart({}), [])

  useEffect(() => {
    const id = setTimeout(() => setMinTimePassed(true), 2200)
    return () => clearTimeout(id)
  }, [])
  useEffect(() => {
    if (splash === 'on' && minTimePassed && (me || error)) {
      setSplash('leaving')
      sessionStorage.setItem('splashShown', '1')
    }
  }, [splash, minTimePassed, me, error])
  useEffect(() => {
    if (splash !== 'leaving') return undefined
    const id = setTimeout(() => setSplash('off'), 400)
    return () => clearTimeout(id)
  }, [splash])

  const current = stack[stack.length - 1]
  useEffect(() => setBackButton(stack.length > 1 ? back : null), [stack, back])
  useEffect(() => {
    window.scrollTo(0, 0)
  }, [current])

  const value = {
    t, lang, setLang, me, setMe, products, setProducts, banners, contacts, setContacts, reload: load,
    cartLines, setQty, addOne, clearCart, go, back, reset, canGoBack: stack.length > 1,
  }

  const splashEl = splash !== 'off' ? <Splash leaving={splash === 'leaving'} /> : null

  if (error) {
    return (
      <>
      {splashEl}
      <div className="center-screen">
        <img src="/yildiz-logo.webp" alt="Yildiz Chemicals" className="error-logo" />
        <p>{error === 'no-telegram' ? t.openInTelegram : `${t.error}: ${error}`}</p>
        {error !== 'no-telegram' && (
          <button className="btn btn-primary" onClick={load}>
            {t.retry}
          </button>
        )}
      </div>
      </>
    )
  }
  if (!me) return splashEl || <div className="center-screen"><div className="spinner" /></div>

  const Screen = SCREENS[current.name] || Catalog
  return (
    <Ctx.Provider value={value}>
      {splashEl}
      <Screen {...(current.params || {})} />
    </Ctx.Provider>
  )
}
