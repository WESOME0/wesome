import React, { useState } from 'react'
import { useApp } from '../App.jsx'
import { api } from '../api.js'
import { fmtKg, packLabel } from '../i18n.js'
import { BottomBar, Header, Icon, ProductThumb } from '../ui.jsx'
import { haptic } from '../tg.js'

function loadDraft() {
  try {
    return JSON.parse(localStorage.getItem('orderDraft') || '{}')
  } catch {
    return {}
  }
}

export default function Cart() {
  const { t, me, cartLines, setQty, clearCart, go, reset } = useApp()
  const draft = loadDraft()
  const [delivery, setDelivery] = useState(draft.delivery || 'yandex')
  const [address, setAddress] = useState(draft.address || '')
  const [vehicle, setVehicle] = useState('')
  const [comment, setComment] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  if (!cartLines.length) {
    return (
      <div className="page">
        <Header title={t.yourOrder} />
        <p className="muted center pad-24">{t.empty}</p>
        <button className="btn btn-primary" onClick={() => reset('catalog')}>{t.toCatalog}</button>
      </div>
    )
  }

  const submit = async () => {
    if (delivery === 'yandex' && !address.trim()) {
      setError(t.addressRequired)
      return
    }
    setBusy(true)
    setError('')
    try {
      const order = await api.createOrder({
        items: cartLines.map((l) => ({ product_id: l.product.id, package: l.packKey, qty: l.qty })),
        delivery,
        address,
        vehicle,
        comment,
      })
      localStorage.setItem('orderDraft', JSON.stringify({ delivery, address }))
      haptic('heavy')
      clearCart()
      reset('done', { orderId: order.id })
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  const c = me.client

  return (
    <div className="page">
      <Header title={t.yourOrder} />

      <div className="card">
        {cartLines.map((l) => (
          <div key={l.key} className="cart-row">
            <ProductThumb product={l.product} size={44} radius={12} />
            <span className="row-text">
              <span className="row-name">{l.product.name}</span>
              <span className="muted small strong">
                {packLabel(t, l.pack)} · {fmtKg(+(l.qty * l.pack.kg).toFixed(3))} {t.kg}
              </span>
            </span>
            <span className="mini-stepper">
              <button onClick={() => setQty(l.product.id, l.packKey, l.qty - 1)} aria-label={l.qty === 1 ? t.remove : '−'}>
                <Icon name={l.qty === 1 ? 'trash' : 'minus'} size={16} stroke={2.2} />
              </button>
              <span>{l.qty}</span>
              <button onClick={() => setQty(l.product.id, l.packKey, l.qty + 1)} aria-label="+">
                <Icon name="plus" size={16} stroke={2.2} />
              </button>
            </span>
          </div>
        ))}
      </div>

      <div className="stack-8">
        <span className="section-title-sm">{t.howReceive}</span>
        <div className="stack-8" role="radiogroup" aria-label={t.howReceive}>
          <DeliveryOption id="yandex" icon="truck" title={t.yandexTitle} sub={t.yandexSub} value={delivery} onChange={setDelivery} />
          <DeliveryOption id="own" icon="car" title={t.ownTitle} sub={t.ownSub} value={delivery} onChange={setDelivery} />
        </div>
        {delivery === 'yandex' ? (
          <label className="field">
            {t.address}
            <input className="input" value={address} onChange={(e) => setAddress(e.target.value)} placeholder={t.addressPh} />
          </label>
        ) : (
          <label className="field">
            <span>
              {t.vehicle} <span className="muted normal">· {t.vehicleHint}</span>
            </span>
            <input className="input" value={vehicle} onChange={(e) => setVehicle(e.target.value)} placeholder="01 A 123 BC, +998 …" />
          </label>
        )}
      </div>

      <label className="field field-lg">
        {t.comment}
        <textarea className="input textarea" rows={3} value={comment} onChange={(e) => setComment(e.target.value)} placeholder={t.commentPh} />
      </label>

      <div className="card contact-card">
        <span className="stack-2">
          <span className="muted small strong">{t.contactWith}</span>
          <span className="row-name">{c.company} · {c.contact_name}</span>
          <span className="small strong">{c.phone}</span>
        </span>
        <button className="link-btn" onClick={() => go('register')}>{t.edit}</button>
      </div>

      {error && <p className="error-text">{error}</p>}

      <BottomBar>
        <button className="btn btn-primary" onClick={submit} disabled={busy}>
          <Icon name="send" size={20} stroke={2.2} />
          {busy ? t.sending : t.send(cartLines.length)}
        </button>
      </BottomBar>
    </div>
  )
}

function DeliveryOption({ id, icon, title, sub, value, onChange }) {
  const on = value === id
  return (
    <button type="button" role="radio" aria-checked={on} className={`option-card ${on ? 'option-card-on' : ''}`} onClick={() => onChange(id)}>
      <span className="option-icon"><Icon name={icon} size={24} stroke={1.9} /></span>
      <span className="option-text">
        <span className="row-name">{title}</span>
        <span className="muted small">{sub}</span>
      </span>
      <span className={`radio ${on ? 'radio-on' : ''}`} />
    </button>
  )
}
