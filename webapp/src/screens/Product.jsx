import React, { useRef, useState } from 'react'
import { useApp } from '../App.jsx'
import { fmtKg, packKey, packLabel } from '../i18n.js'
import { Badge, BottomBar, Icon } from '../ui.jsx'
import { haptic } from '../tg.js'

export default function Product({ id }) {
  const { t, lang, products, cartLines, setQty, back } = useApp()
  const p = products.find((x) => x.id === id)
  const [pk, setPk] = useState(p?.packages[0] ? packKey(p.packages[0]) : null)
  const pack = p?.packages.find((x) => packKey(x) === pk) || p?.packages[0]
  const inCart = cartLines.find((l) => l.product.id === id && l.packKey === pk)
  const [qty, setLocalQty] = useState(inCart?.qty || 1)

  if (!p) return null
  const photos = p.photos?.length ? p.photos : p.photo_url ? [p.photo_url] : []
  const description = p.description[lang] || p.description.ru || ''

  const pick = (k) => {
    setPk(k)
    const line = cartLines.find((l) => l.product.id === id && l.packKey === k)
    setLocalQty(line?.qty || 1)
  }

  const save = () => {
    haptic('medium')
    setQty(p.id, packKey(pack), qty)
    back()
  }

  return (
    <div className="page page-flush">
      <div className="hero" style={{ background: photos.length ? '#E6EAFB' : p.swatch || '#E6EAFB' }}>
        {photos.length > 1 ? (
          <Gallery photos={photos} />
        ) : photos.length ? (
          <img src={photos[0]} alt="" />
        ) : (
          !p.swatch && <Icon name="flask" size={72} stroke={1.4} className="hero-icon" />
        )}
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
            {p.packages.map((x) => (
              <button key={packKey(x)} className="option-chip" aria-pressed={packKey(pack) === packKey(x)} onClick={() => pick(packKey(x))}>
                {packLabel(t, x)}
              </button>
            ))}
          </div>
        </div>

        <div className="card qty-card">
          <span className="stack-2">
            <span className="section-title-sm">{t.quantity}</span>
            <span className="muted small strong">
              {t.total}: {fmtKg(+(qty * pack.kg).toFixed(3))} {t.kg}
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
          {t.addToCart(qty, packLabel(t, pack))}
        </button>
      </BottomBar>
    </div>
  )
}

// Фото товара с разных сторон: листаются пальцем, точки внизу
function Gallery({ photos }) {
  const ref = useRef(null)
  const [idx, setIdx] = useState(0)
  const onScroll = () => {
    const el = ref.current
    setIdx(Math.round(el.scrollLeft / el.clientWidth))
  }
  return (
    <>
      <div className="gallery" ref={ref} onScroll={onScroll}>
        {photos.map((u) => (
          <img key={u} src={u} alt="" draggable="false" />
        ))}
      </div>
      <div className="gallery-dots" aria-hidden="true">
        {photos.map((u, i) => (
          <span key={u} className={i === idx ? 'on' : ''} />
        ))}
      </div>
    </>
  )
}
