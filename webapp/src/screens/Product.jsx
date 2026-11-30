import React, { useState } from 'react'
import { useApp } from '../App.jsx'
import { PACKAGES } from '../i18n.js'
import { Badge, BottomBar, Icon } from '../ui.jsx'
import { haptic } from '../tg.js'

export default function Product({ id }) {
  const { t, lang, products, cartLines, setQty, back } = useApp()
  const p = products.find((x) => x.id === id)
  const [pack, setPack] = useState(p?.packages[0])
  const inCart = cartLines.find((l) => l.product.id === id && l.pack === pack)
  const [qty, setLocalQty] = useState(inCart?.qty || 1)

  if (!p) return null
  const description = p.description[lang] || p.description.ru || ''

  const pick = (k) => {
    setPack(k)
    const line = cartLines.find((l) => l.product.id === id && l.pack === k)
    setLocalQty(line?.qty || 1)
  }

  const save = () => {
    haptic('medium')
    setQty(p.id, pack, qty)
    back()
  }

  return (
    <div className="page page-flush">
      <div className="hero" style={{ background: p.photo_url ? '#E6EAFB' : p.swatch || '#E6EAFB' }}>
        {p.photo_url ? <img src={p.photo_url} alt="" /> : !p.swatch && <Icon name="flask" size={72} stroke={1.4} className="hero-icon" />}
        <button className="icon-btn hero-back" onClick={back} aria-label="Назад">
          <Icon name="back" size={20} stroke={2.2} />
        </button>
      </div>

      <div className="page-body">
        <div className="stack-6">
          <span className="muted strong">{t.kind[p.category]}</span>
          <h1 className="title-lg">{p.name}</h1>
          <Badge product={p} />
          {description && <p className="body-text">{description}</p>}
        </div>

        {(p.tds_url || p.msds_url) && (
          <div className="grid-2">
            {p.tds_url && (
              <a className="doc-btn" href={p.tds_url} target="_blank" rel="noreferrer">
                <Icon name="doc" size={18} /> TDS (PDF)
              </a>
            )}
            {p.msds_url && (
              <a className="doc-btn" href={p.msds_url} target="_blank" rel="noreferrer">
                <Icon name="doc" size={18} /> MSDS (PDF)
              </a>
            )}
          </div>
        )}

        <div className="stack-10">
          <span className="section-title-sm">{t.packaging}</span>
          <div className="wrap-8" role="group" aria-label={t.packaging}>
            {p.packages.map((k) => (
              <button key={k} className="option-chip" aria-pressed={pack === k} onClick={() => pick(k)}>
                {t.pack[k]}
              </button>
            ))}
          </div>
        </div>

        <div className="card qty-card">
          <span className="stack-2">
            <span className="section-title-sm">{t.quantity}</span>
            <span className="muted small strong">
              {t.total}: {qty * PACKAGES[pack]} {t.kg}
            </span>
          </span>
          <span className="stepper">
            <button className="step-btn" onClick={() => setLocalQty(Math.max(1, qty - 1))} aria-label="−">
              <Icon name="minus" size={18} stroke={2.4} />
            </button>
            <input
              className="step-input"
              inputMode="numeric"
              value={qty}
              aria-label={t.quantity}
              onChange={(e) => setLocalQty(Math.max(1, Math.min(100000, parseInt(e.target.value.replace(/\D/g, '') || '1', 10))))}
            />
            <button className="step-btn step-btn-on" onClick={() => setLocalQty(qty + 1)} aria-label="+">
              <Icon name="plus" size={18} stroke={2.4} />
            </button>
          </span>
        </div>

        <div className="note">
          <Icon name="info" size={20} />
          <span>{t.priceHint}</span>
        </div>
      </div>

      <BottomBar>
        <button className="btn btn-primary" onClick={save}>
          {t.addToCart(qty, t.pack[pack])}
        </button>
      </BottomBar>
    </div>
  )
}
