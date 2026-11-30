import React, { useEffect, useState } from 'react'
import { useApp } from '../App.jsx'
import { api } from '../api.js'
import { fmtKg, packKey, packLabel } from '../i18n.js'
import { Header } from '../ui.jsx'

export default function Orders() {
  const { t, lang, products, setQty, go } = useApp()
  const [orders, setOrders] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    api.orders().then(setOrders).catch((e) => setError(e.message))
  }, [])

  // «Повторить»: кладём позиции прошлой заявки в корзину (только то, что ещё есть в каталоге)
  const repeat = (order) => {
    for (const i of order.items) {
      const p = products.find((x) => x.id === i.product_id)
      const key = packKey({ type: i.package, kg: i.package_kg })
      if (p && p.packages.some((x) => packKey(x) === key)) setQty(p.id, key, i.qty)
    }
    go('cart')
  }

  const dateFmt = new Intl.DateTimeFormat(lang === 'uz' ? 'uz-Latn' : lang, { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })

  return (
    <div className="page">
      <Header title={t.myOrders} />
      {error && <p className="error-text">{error}</p>}
      {!orders && !error && <div className="spinner" />}
      {orders?.length === 0 && <p className="muted center pad-24">{t.noOrders}</p>}
      {orders?.map((o) => (
        <div key={o.id} className="card order-card">
          <div className="order-top">
            <span className="row-name">№{o.id}</span>
            <span className={`status status-${o.status}`}>{t.status[o.status]}</span>
          </div>
          <span className="muted small">{dateFmt.format(new Date(o.created_at))}</span>
          <ul className="order-items">
            {o.items.map((i, idx) => (
              <li key={idx}>
                {i.product_name} — {i.qty} × {packLabel(t, { type: i.package, kg: i.package_kg })} ({fmtKg(i.total_kg)} {t.kg})
              </li>
            ))}
          </ul>
          <button className="link-btn" onClick={() => repeat(o)}>{t.repeat}</button>
        </div>
      ))}
    </div>
  )
}
