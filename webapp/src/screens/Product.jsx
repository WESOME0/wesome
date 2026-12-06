import React, { useEffect, useRef, useState } from 'react'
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
          <Gallery photos={photos} focus={pack?.photo} />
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

// Фото товара с разных сторон: листаются пальцем, мышью (перетаскивание),
// стрелками и точками внизу
function Gallery({ photos, focus }) {
  const ref = useRef(null)
  const [idx, setIdx] = useState(0)
  // выбран вариант с собственным фото (например, мешок Корея / Китай) — листаем к нему
  useEffect(() => {
    const i = focus ? photos.indexOf(focus) : -1
    const el = ref.current
    if (i >= 0 && el) el.scrollTo({ left: i * el.clientWidth, behavior: 'smooth' })
  }, [focus, photos])
  const onScroll = () => {
    const el = ref.current
    setIdx(Math.round(el.scrollLeft / el.clientWidth))
  }
  const go = (i) => {
    const el = ref.current
    const n = Math.max(0, Math.min(photos.length - 1, i))
    el.scrollTo({ left: n * el.clientWidth, behavior: 'smooth' })
  }
  // перетаскивание мышью на компьютере
  const drag = useRef(null)
  const onPointerDown = (e) => {
    if (e.pointerType !== 'mouse' || e.button !== 0 || photos.length < 2) return
    drag.current = { x: e.clientX, left: ref.current.scrollLeft, start: idx }
    ref.current.style.scrollSnapType = 'none'
    const move = (ev) => { ref.current.scrollLeft = drag.current.left - (ev.clientX - drag.current.x) }
    const up = (ev) => {
      window.removeEventListener('pointermove', move)
      window.removeEventListener('pointerup', up)
      const dx = ev.clientX - drag.current.x
      const target = Math.abs(dx) > 40 ? drag.current.start + (dx < 0 ? 1 : -1) : drag.current.start
      ref.current.style.scrollSnapType = ''
      go(target)
      drag.current = null
    }
    window.addEventListener('pointermove', move)
    window.addEventListener('pointerup', up)
  }
  return (
    <>
      <div className="gallery" ref={ref} onScroll={onScroll} onPointerDown={onPointerDown}>
        {photos.map((u) => (
          <img key={u} src={u} alt="" draggable="false" />
        ))}
      </div>
      {photos.length > 1 && (
        <>
          {idx > 0 && (
            <button className="gallery-arrow left" onClick={() => go(idx - 1)} aria-label="‹">‹</button>
          )}
          {idx < photos.length - 1 && (
            <button className="gallery-arrow right" onClick={() => go(idx + 1)} aria-label="›">›</button>
          )}
          <div className="gallery-dots">
            {photos.map((u, i) => (
              <button key={u} className={i === idx ? 'on' : ''} onClick={() => go(i)} aria-label={String(i + 1)} />
            ))}
          </div>
        </>
      )}
    </>
  )
}
