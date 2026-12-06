import React, { useEffect, useMemo, useRef, useState } from 'react'
import { useApp } from '../App.jsx'
import { CATEGORIES, packLabel } from '../i18n.js'
import { Badge, BottomBar, Icon, ProductThumb, useDragScroll } from '../ui.jsx'

export default function Catalog() {
  const { t, me, products, cartLines, addOne, go } = useApp()
  const [cat, setCat] = useState('all')
  const [query, setQuery] = useState('')

  const qtyById = useMemo(() => {
    const m = {}
    for (const l of cartLines) m[l.product.id] = (m[l.product.id] || 0) + l.qty
    return m
  }, [cartLines])

  const q = query.trim().toLowerCase()
  const list = products.filter((p) => (cat === 'all' || p.category === cat) && (!q || p.name.toLowerCase().includes(q)))
  const newItems = products.filter((p) => p.is_new)
  const saleItems = products.filter((p) => p.sale_percent)
  const usedCats = CATEGORIES.filter((c) => products.some((p) => p.category === c))
  const chipsRef = useDragScroll()

  return (
    <div className="page">
      <div className="top-row">
        <img className="top-logo" src="/yildiz-logo.webp" alt="Yildiz Chemicals" />
        <div className="top-actions">
          <img className="partner-logo" src="/raicon-logo.png" alt="Raicon Dyes | Chemicals" />
          <button className="menu-btn" onClick={() => go('menu')} aria-label={t.menu}>
            <Icon name="menu" size={22} />
          </button>
        </div>
      </div>

      <div className="hello-row">
        <div className="hello">
          <span className="muted small strong">{t.welcome}</span>
          <span className="hello-name">{me.client?.company}</span>
        </div>
      </div>

      <BannerCarousel />

      <label className="search">
        <Icon name="search" size={20} />
        <input type="search" placeholder={t.search} aria-label={t.search} value={query} onChange={(e) => setQuery(e.target.value)} />
      </label>

      {!q && (
        <>
          <Shelf title={t.newT} icon="★" kind="new" items={newItems} />
          <Shelf title={t.saleT} icon="%" kind="sale" items={saleItems} />
        </>
      )}

      <div className="chips hscroll" ref={chipsRef}>
        {['all', ...usedCats].map((c) => (
          <button key={c} className="chip" aria-pressed={cat === c} onClick={() => setCat(c)}>
            {c === 'all' ? t.all : t.cat[c]}
          </button>
        ))}
      </div>

      <div className="section-head">
        <span className="section-title">{t.products}</span>
        <span className="muted small strong">{t.priceNote}</span>
      </div>

      <div className="list">
        {list.length === 0 && <p className="muted center">{t.nothingFound}</p>}
        {list.map((p) => {
          const qty = qtyById[p.id] || 0
          return (
            <div key={p.id} className="row-card">
              <button className="row-main" onClick={() => go('product', { id: p.id })}>
                <ProductThumb product={p} />
                <span className="row-text">
                  <span className="row-name">{p.name}</span>
                  <span className="muted small">
                    {t.kind[p.category]} · {p.packages.map((k) => packLabel(t, k)).join(', ')}
                  </span>
                  <Badge product={p} />
                </span>
              </button>
              <button
                className={`add-btn ${qty ? 'add-btn-on' : ''}`}
                onClick={() => addOne(p)}
                aria-label={`${t.add}: ${p.name}`}
              >
                {qty ? qty : <Icon name="plus" size={20} stroke={2.4} />}
              </button>
            </div>
          )
        })}
      </div>

      <CartBar />
    </div>
  )
}

function Shelf({ title, icon, kind, items }) {
  const { go, t } = useApp()
  const rowRef = useDragScroll()
  if (!items.length) return null
  return (
    <div className="shelf">
      <div className="shelf-head">
        <span className={`shelf-icon shelf-icon-${kind}`}>{icon}</span>
        <span className="section-title">{title}</span>
      </div>
      <div className="hscroll shelf-row" ref={rowRef}>
        {items.map((p) => (
          <button key={p.id} className="tile" onClick={() => go('product', { id: p.id })}>
            <span className="tile-top" style={{ background: p.swatch && !p.photo_url ? p.swatch : '#E6EAFB' }}>
              {p.photo_url ? <img src={p.photo_url} alt="" /> : !p.swatch && <Icon name="flask" size={34} stroke={1.8} />}
              <span className="tile-badge"><Badge product={p} /></span>
            </span>
            <span className="tile-text">
              <span className="tile-name">{p.name}</span>
              <span className="muted small">{t.kind[p.category]}</span>
            </span>
          </button>
        ))}
      </div>
    </div>
  )
}

export function CartBar() {
  const { t, cartLines, go } = useApp()
  if (!cartLines.length) return null
  return (
    <BottomBar>
      <button className="btn btn-primary btn-cart" onClick={() => go('cart')}>
        <span className="btn-cart-left">
          <Icon name="clipboard" size={22} />
          {t.cart}
        </span>
        <span className="pill">{t.positions(cartLines.length)}</span>
      </button>
    </BottomBar>
  )
}

// Лента баннеров: листается сама по кругу всегда вправо (1 2 3 1 2 3 …), можно пролистать пальцем,
// нажатие открывает привязанный товар. Для бесконечной ленты баннеры идут дважды: дойдя до копии,
// лента незаметно перескакивает на тот же баннер в первой половине.
function BannerCarousel() {
  const { banners, products, go, lang } = useApp()
  const ref = useRef(null)
  const [idx, setIdx] = useState(0)
  const idxRef = useRef(0)
  const pausedUntil = useRef(0)
  const settle = useRef(null)
  const n = banners.length
  const loop = n > 1
  const items = loop ? [...banners, ...banners] : banners

  // позиция i-го баннера в ленте (по настоящему положению на экране, без округлений)
  const posOf = (i) => {
    const el = ref.current
    const c = el?.children
    return c && c[i] ? c[i].offsetLeft - c[0].offsetLeft : 0
  }
  const nearest = () => {
    const el = ref.current
    let best = 0
    for (let i = 1; i < el.children.length; i++) {
      if (Math.abs(posOf(i) - el.scrollLeft) < Math.abs(posOf(best) - el.scrollLeft)) best = i
    }
    return best
  }
  // стоим на копии — без анимации переносим на тот же баннер в первой половине
  const wrap = () => {
    const el = ref.current
    const j = nearest()
    if (loop && j >= n) {
      el.style.scrollSnapType = 'none'
      el.scrollLeft -= posOf(n)
      el.style.scrollSnapType = ''
      idxRef.current = j - n
    }
  }

  useEffect(() => {
    if (!loop) return undefined
    const id = setInterval(() => {
      if (Date.now() < pausedUntil.current || !ref.current) return
      wrap()
      ref.current.scrollTo({ left: posOf(idxRef.current + 1), behavior: 'smooth' })
    }, 3500)
    return () => clearInterval(id)
  }, [loop, n])

  useEffect(() => () => clearTimeout(settle.current), [])

  if (!n) return null

  const onScroll = () => {
    const i = nearest()
    idxRef.current = i
    setIdx(loop ? i % n : i)
    if (!loop) return
    clearTimeout(settle.current)
    settle.current = setTimeout(wrap, 200)
  }
  const pause = () => {
    pausedUntil.current = Date.now() + 6000
  }

  return (
    <div className="banners">
      <div className="banner-track hscroll" ref={ref} onScroll={onScroll} onTouchStart={pause} onMouseDown={pause}>
        {items.map((b, k) => {
          const linked = b.product_id && products.some((p) => p.id === b.product_id)
          return (
            <button
              key={`${b.id}-${k}`}
              className="banner"
              onClick={() => linked && go('product', { id: b.product_id })}
              style={{ cursor: linked ? 'pointer' : 'default' }}
              tabIndex={linked && k < n ? 0 : -1}
              aria-hidden={k >= n || undefined}
            >
              <img src={b.images?.[lang] || b.image_url} alt="" draggable="false" />
            </button>
          )
        })}
      </div>
      {n > 1 && (
        <div className="banner-dots" aria-hidden="true">
          {banners.map((b, i) => (
            <span key={b.id} className={i === idx ? 'on' : ''} />
          ))}
        </div>
      )}
    </div>
  )
}
